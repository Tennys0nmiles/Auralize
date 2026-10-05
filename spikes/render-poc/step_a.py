"""Session 3, Step A: fast scoring benchmark on the 10 session-2 spike sounds.

Per target: fast DSP analysis -> cache target in all pages -> two searches with the same render budget:
  cma      : CMA-ES (pop 16, sigma0 0.15) from the DSP initialisation
  cma+lm   : CMA-ES for ~300 renders, then Levenberg-Marquardt polish (finite-difference Jacobian of a
             pooled log-band residual, 4 damping values tried in parallel, accepted on the true loss)
Records best loss vs renders and vs wall time (from 'recording finished' = before analysis), the
best-so-far at 1/2/5/10 s, and where a stall rule (<0.5 % gain over the last 400 renders) would stop.
Final check: the best patch re-rendered at 48 kHz on real superdough and scored with the session-2
loss (5 resolutions, 48 kHz), next to the session-2 1,500-render result.

Usage: OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python step_a.py [K=4] [BUDGET=3000] [SEEDS=2] [NICE=10]
"""
import glob, json, os, sys, time
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
import fastfit as F

K = int(os.environ.get('K', 4)); BUDGET = int(os.environ.get('BUDGET', 3000)); SEEDS = int(os.environ.get('SEEDS', 2))
NICE = int(os.environ.get('NICE', 10)); CMA_FIRST = int(os.environ.get('CMA_FIRST', 304))
SRC = os.environ.get('SRC', '/mnt/data/Auralize/renders/cmaes')
OUT = os.environ.get('OUT', '/mnt/data/Auralize/renders/step_a')
os.makedirs(OUT, exist_ok=True)
POP = 16


class Run:
    """Tracks best loss vs renders and wall time for one search."""
    def __init__(self, t0):
        self.t0 = t0; self.used = 0; self.best = (np.inf, None); self.trace = []

    def add(self, U, losses):
        self.used += len(U)
        i = int(np.argmin(losses))
        if losses[i] < self.best[0]:
            self.best = (float(losses[i]), np.array(U[i]))
        self.trace.append((self.used, round(time.time() - self.t0, 4), self.best[0]))

    def at_time(self, s):
        v = [b for (_, t, b) in self.trace if t <= s]
        return v[-1] if v else None

    def at_renders(self, n):
        v = [b for (r, _, b) in self.trace if r <= n]
        return v[-1] if v else None

    def stall(self, window=400, rel=0.005):
        for (r, t, b) in self.trace:
            prev = [bb for (rr, _, bb) in self.trace if rr <= r - window]
            if prev and (prev[-1] - b) < rel * prev[-1]:
                return dict(renders=r, wall=t, loss=b)
        return None


def search(S, tid, u0, info, cps, tail, budget, seed, lm, t0):
    run = Run(t0)
    codes = lambda U: [F.code(F.decode(u), info['midi']) for u in U]

    def evaluate(U, residual=False):
        r = S.score(tid, codes(U), cps, tail, residual=residual)
        f = np.array([x['loss'] + 0.1 * np.sum((u - np.clip(u, 0, 1)) ** 2) for x, u in zip(r['results'], U)])
        run.add(U, f)
        return f, r['results']

    evaluate(np.array([u0]))
    es = F.CMAES(u0, 0.15, popsize=POP, seed=seed)
    cma_budget = CMA_FIRST if lm else budget
    while run.used < cma_budget:
        U = es.ask(); f, _ = evaluate(U); es.tell(U, f)
    lm_iters = 0
    if lm:
        h = 0.02; lam = 1e-2; fails = 0
        u = np.clip(run.best[1], 0, 1)
        f_u, res = evaluate(np.array([u]), residual=True); f_u = f_u[0]; r_u = res[0]['residual'].astype(np.float64)
        n = len(u)
        while run.used + n + 4 <= budget:
            steps = np.where(u + h <= 1, h, -h)
            U = np.array([u + np.eye(n)[j] * steps[j] for j in range(n)])
            _, res = evaluate(U, residual=True)
            J = np.stack([(x['residual'].astype(np.float64) - r_u) / steps[j] for j, x in enumerate(res)], 1)
            A = J.T @ J; g = J.T @ r_u; D = np.diag(A) + 1e-9
            lams = lam * np.array([0.1, 1, 10, 100])
            T = np.array([np.clip(u - np.linalg.solve(A + l * np.diag(D), g), 0, 1) for l in lams])
            f, res = evaluate(T, residual=True)
            i = int(np.argmin(f)); lm_iters += 1
            if f[i] < f_u:
                u, f_u, r_u = T[i], f[i], res[i]['residual'].astype(np.float64); lam = lams[i] * 0.3; fails = 0
            else:
                lam *= 30; fails += 1
                if fails >= 2:  # LM stuck: hand back to CMA-ES around the current best for the rest
                    es = F.CMAES(u, 0.05, popsize=POP, seed=seed + 100)
                    while run.used < budget:
                        U = es.ask(); f, _ = evaluate(U); es.tell(U, f)
                    break
    return run, lm_iters


def main():
    S = F.ScoreServer(k=K, sr=24000, nice=NICE)
    S48 = F.ScoreServer(k=2, sr=48000, nice=NICE)
    prev = {r['target']: r for r in json.load(open(f'{SRC}/results.json'))} if os.path.exists(f'{SRC}/results.json') else {}
    rows = []
    for path in [p for p in sorted(glob.glob(f'{SRC}/*_target.wav')) if os.environ.get('ONLY', '') in p]:
        name = os.path.basename(path)[:-11]
        x48, sr = sf.read(path); assert sr == 48000
        t0 = time.time()
        u0, info = F.analyse(x48, fast=True)
        t_an = time.time() - t0
        x48a = x48[int(info['on'] * 48000):]
        x24 = resample_poly(x48a, 1, 2)
        cps = 1.0 / max(0.05, info['off'] - info['on'])
        tail = max(0.05, len(x24) / 24000 - 1 / cps + 0.01)
        S.set_target(name, x24)
        t_tg = time.time() - t0 - t_an
        row = dict(target=name, analysis_ms=round(t_an * 1000, 1), target_ms=round(t_tg * 1000, 1), info=info, runs=[])
        for lm in (False, True):
            for seed in range(SEEDS):
                t0 = time.time()  # each run timed from "recording finished": analysis + target caching included
                run, iters = search(S, name, u0, info, cps, tail, BUDGET, seed, lm, t0 - t_an - t_tg)
                bu = run.best[1]
                c = F.code(F.decode(bu), info['midi'])
                y48 = S48.render([c], cps, max(0.05, len(x48a) / 48000 - 1 / cps + 0.01))[0]
                loss48 = F.mss(y48, x48a)
                rr = dict(method='cma+lm' if lm else 'cma', seed=seed, final24=run.best[0], loss48=round(loss48, 4),
                          at_t={s: run.at_time(s) for s in (1, 2, 5, 10)},
                          at_n={n: run.at_renders(n) for n in (250, 500, 1000, 1500, 2000, 3000) if n <= BUDGET},
                          stall=run.stall(), lm_iters=iters, renders=run.used, wall=run.trace[-1][1],
                          trace=run.trace[::max(1, len(run.trace) // 60)])
                row['runs'].append(rr)
                if seed == 0:
                    sf.write(f'{OUT}/{name}_{rr["method"]}_fit.wav', y48.astype(np.float32), 48000)
                    open(f'{OUT}/{name}_{rr["method"]}_fit.strudel', 'w').write(c + '\n')
                print(json.dumps(dict(target=name, method=rr['method'], seed=seed, final24=round(rr['final24'], 4), loss48=rr['loss48'],
                                      at_t={k: v and round(v, 3) for k, v in rr['at_t'].items()}, stall=rr['stall'] and {k: round(v, 3) for k, v in rr['stall'].items()},
                                      wall=rr['wall'], lm_iters=iters)), flush=True)
        if name in prev:
            row['session2'] = {r['label']: dict(loss=r['loss'], at250=r['marks'].get('250')) for r in prev[name]['runs']}
        sf.write(f'{OUT}/{name}_target.wav', x48a.astype(np.float32), 48000)
        rows.append(row)
        json.dump(rows, open(f'{OUT}/results.json', 'w'), indent=1)
    S.close(); S48.close()


if __name__ == '__main__':
    main()
