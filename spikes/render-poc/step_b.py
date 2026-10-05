"""Session 3, Step B: synth-target Replicate (DECISIONS L8) with richer synth-only templates.

Per target:
  analysis (fast YIN, loudness, centroid, flatness) -> 4 candidate structures (synthtpl.plan)
  round 1: CMA-ES R1 renders per structure            (feature loss, in-page, 24 kHz)
  round 2: best 2 continue + an '+fx' variant of the best, R2 renders each
  round 3: Levenberg-Marquardt polish of the winner on the feature residual, R3 renders
  final : re-render at 48 kHz on real superdough, re-score (feature loss at 48 kHz), write WAV + .strudel
Usage: OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 K=4 python step_b.py
Env: K pages, R1/R2/R3 budgets, SRC (targets *_target.wav at 48 kHz), OUT, ONLY (substring), NICE, SEED.
"""
import glob, json, os, time
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
import fastfit as F
import synthtpl as T

K = int(os.environ.get('K', 4)); NICE = int(os.environ.get('NICE', 10)); SEED = int(os.environ.get('SEED', 0))
R1 = int(os.environ.get('R1', 160)); R2 = int(os.environ.get('R2', 640)); R3 = int(os.environ.get('R3', 480))
SRC = os.environ.get('SRC', '/mnt/data/Auralize/renders/cmaes')
OUT = os.environ.get('OUT', '/mnt/data/Auralize/renders/step_b')
POP = 16
os.makedirs(OUT, exist_ok=True)


class Search:
    def __init__(self, S, tid, st, u0, midi, cps, tail, sigma, seed, clock):
        self.S, self.tid, self.st, self.midi, self.cps, self.tail, self.clock = S, tid, st, midi, cps, tail, clock
        self.es = F.CMAES(np.clip(u0, 0, 1), sigma, popsize=POP, seed=seed)
        self.best = (np.inf, np.clip(u0, 0, 1), None); self.used = 0

    def evaluate(self, U, residual=False):
        r = self.S.score(self.tid, [self.st.code(u, self.midi) for u in U], self.cps, self.tail, residual=residual)
        f = np.array([x['loss'] + 0.1 * np.sum((u - np.clip(u, 0, 1)) ** 2) for x, u in zip(r['results'], U)])
        self.used += len(U)
        i = int(np.argmin(f))
        if f[i] < self.best[0]:
            self.best = (float(f[i]), np.clip(U[i], 0, 1), r['results'][i].get('parts'))
        self.clock.tick(len(U), self.best[0])
        return f, r['results']

    def cma(self, budget):
        end = self.used + budget
        while self.used < end:
            U = self.es.ask(); f, _ = self.evaluate(U); self.es.tell(U, f)

    def lm(self, budget, h=0.02):
        u = self.best[1]; end = self.used + budget
        f_u, res = self.evaluate(np.array([u]), residual=True); f_u = f_u[0]; r_u = res[0]['residual'].astype(float)
        n = len(u); lam = 1e-2; fails = 0; iters = 0
        while self.used + n + 4 <= end:
            steps = np.where(u + h <= 1, h, -h)
            _, res = self.evaluate(np.array([u + np.eye(n)[j] * steps[j] for j in range(n)]), residual=True)
            J = np.stack([(x['residual'].astype(float) - r_u) / steps[j] for j, x in enumerate(res)], 1)
            A = J.T @ J; g = J.T @ r_u; D = np.diag(A) + 1e-9
            lams = lam * np.array([0.1, 1, 10, 100])
            Tr = np.array([np.clip(u - np.linalg.solve(A + l * np.diag(D), g), 0, 1) for l in lams])
            f, res = self.evaluate(Tr, residual=True); i = int(np.argmin(f)); iters += 1
            if f[i] < f_u:
                u, f_u, r_u = Tr[i], f[i], res[i]['residual'].astype(float); lam = lams[i] * 0.3; fails = 0
            else:
                lam *= 30; fails += 1
                if fails >= 2:
                    break
        return iters


class Clock:
    def __init__(self, t0):
        self.t0 = t0; self.n = 0; self.trace = []; self.best = np.inf

    def tick(self, k, b):
        self.n += k; self.best = min(self.best, b); self.trace.append((self.n, round(time.time() - self.t0, 3), self.best))

    def at(self, s):
        v = [b for (_, t, b) in self.trace if t <= s]
        return round(v[-1], 4) if v else None


def main():
    S = F.ScoreServer(k=K, sr=24000, nice=NICE)
    S48 = F.ScoreServer(k=2, sr=48000, nice=NICE)
    rows = []
    for path in [p for p in sorted(glob.glob(f'{SRC}/*_target.wav')) if os.environ.get('ONLY', '') in p]:
        name = os.path.basename(path)[:-11]
        x48, sr = sf.read(path)
        t0 = time.time(); clock = Clock(t0)
        _, info = F.analyse(x48, fast=True)
        x48a = x48[int(info['on'] * 48000):]
        pl = T.plan(x48a, 48000, info, F.yin_f0)
        x24 = resample_poly(x48a, 1, 2)
        cps = 1.0 / max(0.05, pl['dur']); tail = max(0.05, len(x24) / 24000 - 1 / cps + 0.01)
        tinfo = S.set_target(name, x24, dict(mode='feat'))
        t_prep = time.time() - t0
        midi = pl['midi']
        # round 1
        searches = []
        for i, st in enumerate(pl['structs']):
            s = Search(S, name, st, st.encode(pl['vals']), midi, cps, tail, 0.2, SEED + i, clock)
            s.cma(R1); searches.append(s)
        r1 = {s.st.name: round(s.best[0], 4) for s in searches}
        searches.sort(key=lambda s: s.best[0])
        keep = searches[:2]
        b = keep[0]; fxst = T.Structure(wave=b.st.wave, noise=b.st.noise, click=b.st.click, fx=True, noise_type=b.st.noise_type, tone=b.st.tone)
        fxu = fxst.encode(dict(pl['vals'], **b.st.decode(b.best[1])))
        keep.append(Search(S, name, fxst, fxu, midi, cps, tail, 0.12, SEED + 50, clock))
        t_r1 = time.time() - t0
        # round 2
        for s in keep:
            s.cma(R2)
        r2 = {s.st.name: round(s.best[0], 4) for s in keep}
        win = min(keep, key=lambda s: s.best[0])
        before_lm = win.best[0]
        iters = win.lm(R3)
        best_u = win.best[1]; c = win.st.code(best_u, midi)
        # final check on real superdough at 48 kHz
        y48 = S48.render([c], cps, max(0.05, len(x48a) / 48000 - 1 / cps + 0.01))[0]
        f48 = S.score_audio(name, resample_poly(y48, 1, 2))  # 48 kHz superdough render, scored with the 24 kHz features
        wall = time.time() - t0
        row = dict(target=name, pitched=pl['pitched'], vfrac=round(pl['vfrac'], 2), sharp=pl['sharp'], midi=round(midi, 2),
                   prep_s=round(t_prep, 3), round1=r1, round2=r2, winner=win.st.name, loss_before_lm=round(before_lm, 4),
                   loss24=round(win.best[0], 4), lm_iters=iters, parts24=win.best[2], loss48=round(f48['loss'], 4), parts48=f48.get('parts'),
                   renders=clock.n, wall_s=round(wall, 2), best_at={s: clock.at(s) for s in (1, 2, 5, 10)}, code=c,
                   trace=clock.trace[::max(1, len(clock.trace) // 50)])
        sf.write(f'{OUT}/{name}_target.wav', x48a.astype(np.float32), 48000)
        sf.write(f'{OUT}/{name}_fit.wav', (y48 / (np.max(np.abs(y48)) + 1e-9) * 0.5).astype(np.float32), 48000)
        open(f'{OUT}/{name}_fit.strudel', 'w').write(f'// {name}: {win.st.name}, feature loss {f48["loss"]:.3f}\n' + c + '\n')
        rows.append(row)
        print(json.dumps({k: row[k] for k in ('target', 'winner', 'round1', 'loss_before_lm', 'loss24', 'loss48', 'lm_iters', 'renders', 'wall_s', 'best_at')}), flush=True)
        json.dump(rows, open(f'{OUT}/results.json', 'w'), indent=1)
    S.close(); S48.close()


if __name__ == '__main__':
    main()
