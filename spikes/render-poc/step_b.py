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
RESTARTS = int(os.environ.get('RESTARTS', 1)); NOPT = int(os.environ.get('NOPT', 3)); POOR = float(os.environ.get('POOR', 1.0)); R1 = int(os.environ.get('R1', 160)); R2 = int(os.environ.get('R2', 640)); R3 = int(os.environ.get('R3', 480))
SRC = os.environ.get('SRC', '/mnt/data/Auralize/renders/cmaes')
OUT = os.environ.get('OUT', '/mnt/data/Auralize/renders/step_b')
POP = 16
os.makedirs(OUT, exist_ok=True)


def cma_lockstep(searches, budget):
    """Advance several CMA-ES searches together: one score call carries every search's population,
    so all pages stay busy (a single population of 16 would leave most of 24+ pages idle)."""
    ends = {id(x): x.used + budget for x in searches}
    while True:
        active = [x for x in searches if x.used < ends[id(x)]]
        if not active:
            break
        asks = [(x, x.es.ask()) for x in active]
        S = active[0].S
        codes = [x.st.code(u, x.midi) for x, U in asks for u in U]
        r = S.score(active[0].tid, codes, active[0].cps, active[0].tail)['results']
        k = 0
        for x, U in asks:
            res = r[k:k + len(U)]; k += len(U)
            f = np.array([q['loss'] + 0.1 * np.sum((u - np.clip(u, 0, 1)) ** 2) for q, u in zip(res, U)])
            x.used += len(U)
            i = int(np.argmin(f))
            if f[i] < x.best[0]:
                x.best = (float(f[i]), np.clip(U[i], 0, 1), res[i].get('parts'))
            x.clock.tick(len(U), x.best[0])
            x.es.tell(U, f)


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
        """Levenberg-Marquardt polish on the residual. Jacobian columns of parameters whose step does not change the
        generated code are exactly zero, so they are not rendered (but still count against the budget, so the iteration
        schedule is unchanged); columns that change only at float-noise level are zeroed too. Before (2026-10-06) such
        columns held Chromium's 1-ulp mixing noise divided by the step, which sent those parameters on random jumps and
        made fits differ between identical runs."""
        u = self.best[1]; end = self.used + budget
        f_u, res = self.evaluate(np.array([u]), residual=True); f_u = f_u[0]; r_u = res[0]['residual'].astype(float)
        n = len(u); lam = 1e-2; fails = 0; iters = 0
        while self.used + n + 4 <= end:
            steps = np.where(u + h <= 1, h, -h)
            base = self.st.code(u, self.midi)
            Us = [u + np.eye(n)[j] * steps[j] for j in range(n)]
            moved = [j for j in range(n) if self.st.code(Us[j], self.midi) != base]
            J = np.zeros((len(r_u), n))
            if moved:
                _, res = self.evaluate(np.array([Us[j] for j in moved]), residual=True)
                noise = 1e-7 * max(1.0, float(np.max(np.abs(r_u))))
                for j, x in zip(moved, res):
                    d = x['residual'].astype(float) - r_u
                    if np.max(np.abs(d)) > noise: J[:, j] = d / steps[j]
            self.used += n - len(moved)   # skipped columns count as spent: same iterations as rendering them
            A = J.T @ J; g = J.T @ r_u
            # Marquardt scaling with a floor: a parameter with a tiny (but real) effect would otherwise get a step of
            # ~1/its effect, i.e. a jump to a bound that only float noise decides
            dA = np.diag(A); D = np.maximum(dA, 1e-3 * float(np.mean(dA[dA > 0])) if np.any(dA > 0) else 1.0) + 1e-9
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


# Optional parts that can be switched off, and leftovers reset to neutral values, if the loss allows.
TOGGLES = [('no distort', {'dist': 0.0}), ('no crush', {'crush': 16}), ('no room', {'room': 0.0}), ('no delay', {'delay': 0.0}),
           ('no noise layer', {'ng': 0.0}), ('no click', {'kg': 0.0}), ('no vibrato', {'vibmod': 0.0}), ('no FM', {'fm': 0.0}),
           ('no osc noise', {'nz': 0.0}), ('no filter env', {'lpenv': 0.0}), ('no noise filter env', {'nenv': 0.0}),
           ('no pitch env', {'pa': 0.0, 'pb': 0.0}), ('no resonance', {'lpq': 0.0}), ('short release', {'rel': 0.08}),
           ('open noise filters', {'nhp': 20, 'nlp': 18000})]


TOGGLE_EPS = {'no noise layer': 0.06, 'no osc noise': 0.06}  # prefer clean patches (owner: too much static)


def simplify(search, eps=0.03, protect=()):
    """Greedy: apply the cheapest toggle while the loss stays within (1+eps) x the best loss
    (noise toggles get a larger tolerance, TOGGLE_EPS)."""
    st = search.st; f0 = search.best[0]; u = search.best[1].copy(); applied = []
    cands = [(n, ch) for n, ch in TOGGLES if all(k in st.index for k in ch) and n not in protect]
    for _ in range(len(cands)):
        trial = []
        for n, ch in cands:
            if n in applied: continue
            v = st.decode(u); v.update(ch); trial.append((n, st.encode(v, base=u)))
        if not trial: break
        f, _ = search.evaluate(np.array([t[1] for t in trial]))
        # noise toggles are tried first if they fit their (larger) tolerance
        noise_ok = [j for j, t in enumerate(trial) if t[0] in TOGGLE_EPS and f[j] <= f0 * (1 + TOGGLE_EPS[t[0]])]
        i = noise_ok[0] if noise_ok else int(np.argmin(f))
        if f[i] > f0 * (1 + TOGGLE_EPS.get(trial[i][0], eps)): break
        applied.append(trial[i][0]); u = trial[i][1]; f_u = f[i]
    if applied:
        search.simple = (float(f_u), u, applied)
    else:
        search.simple = (f0, search.best[1], [])
    return search.simple


WAVE_ID = {'sine': 0.0, 'triangle': 0.33, 'sawtooth': 0.8, 'square': 1.0, None: 0.5}


def describe(search):
    """Coarse sound-character descriptor of a search's best patch, for picking *different* options."""
    v = search.st.decode(search.best[1]); st = search.st
    d = dict(wave=WAVE_ID.get(st.wave if st.tone else None, 0.5),
             bright=(np.log2(v['cut']) - 6) / 8 if st.tone else (np.log2(v.get('nlp', 2000)) - 6) / 8,
             grit=min(1.0, v.get('dist', 0) / 2 + (16 - v.get('crush', 16)) / 14 + min(1, v.get('fm', 0) / 3)) if st.tone else 0.0,
             noise=min(1.0, v.get('ng', 0)) if st.noise else 0.0,
             attack=(np.log10(v.get('att', v.get('natt', 0.01))) + 3) / 3,
             tone=1.0 if st.tone else 0.0)
    return d


def ddist(a, b):
    w = dict(wave=2.0, bright=1.5, grit=1.5, noise=0.7, attack=0.7, tone=2.0)
    return float(np.sqrt(sum(w[k] * (a[k] - b[k]) ** 2 for k in w)))


def pick_options(pool, n=3, delta=0.25):
    """Best patch first, then greedily the most different patches within (1+delta) x the best loss
    (falling back to the next best by loss when too few qualify)."""
    pool = sorted(pool, key=lambda x: x.best[0])
    opts = [pool[0]]
    good = [x for x in pool[1:] if x.best[0] <= pool[0].best[0] * (1 + delta)]
    D = {id(x): describe(x) for x in pool}
    while len(opts) < n and good:
        nxt = max(good, key=lambda x: min(ddist(D[id(x)], D[id(o)]) for o in opts))
        opts.append(nxt); good.remove(nxt)
    for x in pool[1:]:
        if len(opts) >= n: break
        if x not in opts: opts.append(x)
    return opts, D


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
    S48 = F.ScoreServer(k=int(os.environ.get('K48', K)), sr=48000, nice=NICE)
    rows = []
    for path in [p for p in sorted(glob.glob(f'{SRC}/*_target.wav')) if os.environ.get('ONLY', '') in p]:
        name = os.path.basename(path)[:-11]
        x48, sr = sf.read(path)
        t0 = time.time(); clock = Clock(t0)
        _, info = F.analyse(x48, fast=True)
        x48a = x48[int(info['on'] * 48000):]
        pl = T.plan(x48a, 48000, info, F.yin_f0)
        end_db = 20 * np.log10(np.sqrt(np.mean(x48a[-2400:] ** 2)) / (np.max(np.abs(x48a)) + 1e-9) + 1e-9)
        if end_db < -35:  # the take ends in silence: pad 150 ms so release tails are scored
            x48a = np.concatenate([x48a, np.zeros(7200)])
        else:  # cut off mid-sound (test clips): 20 ms fade-out so the cut is not a click to imitate
            x48a = x48a.copy(); x48a[-960:] *= np.linspace(1, 0, 960)
        x24 = resample_poly(x48a, 1, 2)
        cps = 1.0 / max(0.05, pl['dur']); tail = max(0.05, len(x24) / 24000 - 1 / cps + 0.01)
        tinfo = S.set_target(name, x24, dict(mode='feat'))
        t_prep = time.time() - t0
        midi = pl['midi']
        # round 1
        searches = []
        for i, st in enumerate(pl['structs']):
            for rr in range(RESTARTS):
                searches.append(Search(S, name, st, st.encode(pl['vals']), midi, cps, tail, 0.2, SEED + i + 1000 * rr, clock))
        cma_lockstep(searches, R1)
        r1 = {}
        for s in searches:
            r1[s.st.name] = round(min(r1.get(s.st.name, 9e9), s.best[0]), 4)
        searches.sort(key=lambda s: s.best[0])
        keep = []
        for s in searches:  # best 2 distinct structures
            if all(k.st.name != s.st.name for k in keep): keep.append(s)
            if len(keep) == 2: break
        b = keep[0]; fxst = T.Structure(wave=b.st.wave, noise=b.st.noise, click=b.st.click, fx=True, noise_type=b.st.noise_type, tone=b.st.tone)
        fxu = fxst.encode(dict(pl['vals'], **b.st.decode(b.best[1])))
        keep.append(Search(S, name, fxst, fxu, midi, cps, tail, 0.12, SEED + 50, clock))
        t_r1 = time.time() - t0
        # round 2
        cma_lockstep(keep, R2)
        r2 = {s.st.name: round(s.best[0], 4) for s in keep}
        best_now = min(x.best[0] for x in keep)
        extra = 0
        if best_now > POOR:  # poor fit: more restarts around the two best structures before choosing options
            more = [Search(S, name, k.st, k.best[1], midi, cps, tail, 0.15, SEED + 500 + j, clock) for j, k in enumerate(keep[:2]) for _ in range(2)]
            cma_lockstep(more, R2); keep += more; extra = len(more)
        pool = {id(x): x for x in searches + keep}.values()
        options, D = pick_options(list(pool), n=NOPT)
        S48.set_target(name, x24, dict(mode='feat', sr=24000))
        protect = (['no pitch env'] if pl['bend'] >= 0.7 else []) + (['no vibrato'] if pl['vib_depth'] > 0 else [])
        opt_rows, outs = [], []
        for oi, o in enumerate(options):
            loss24_search = o.best[0]
            # final stage on 48 kHz renders (the playback rate), decimated in the page to the 24 kHz features
            o.S = S48; o.best = (np.inf, o.best[1], None)
            iters = o.lm(R3 if oi == 0 else R3 // 2)
            loss_full = o.best[0]; code_full = o.st.code(o.best[1], midi)
            f_s, u_s, applied = simplify(o, protect=protect)
            c = o.st.code(u_s, midi)
            y48 = S48.render([c], cps, max(0.05, len(x48a) / 48000 - 1 / cps + 0.01))[0]
            f48 = S.score_audio(name, resample_poly(y48, 1, 2))
            tag = None
            outs.append((y48, c, f48))
            opt_rows.append(dict(tag=tag, structure=o.st.name, loss24_search=round(loss24_search, 4), loss24_full=round(loss_full, 4),
                                 loss24=round(f_s, 4), loss48=round(f48['loss'], 4), parts48=f48.get('parts'), lm_iters=iters,
                                 simplified=applied, code=c, code_full=code_full, descriptor={k: round(v, 3) for k, v in D[id(o)].items()}))
        # re-rank after polishing: option 1 (the default) is the best final patch
        order = sorted(range(len(opt_rows)), key=lambda i: opt_rows[i]['loss48'])
        opt_rows = [opt_rows[i] for i in order]; outs = [outs[i] for i in order]
        for oi, (r, (y48, c, f48)) in enumerate(zip(opt_rows, outs)):
            r['tag'] = tag = f'opt{oi + 1}'
            yn = (y48 / (np.max(np.abs(y48)) + 1e-9) * 0.5).astype(np.float32)
            sf.write(f'{OUT}/{name}_{tag}_fit.wav', yn, 48000)
            open(f'{OUT}/{name}_{tag}_fit.strudel', 'w').write(f'// {name} {tag}: {r["structure"]}, feature loss {f48["loss"]:.3f}\n' + c + '\n')
            if oi == 0:
                sf.write(f'{OUT}/{name}_fit.wav', yn, 48000)
                open(f'{OUT}/{name}_fit.strudel', 'w').write(f'// {name}: {r["structure"]}, feature loss {f48["loss"]:.3f}\n' + c + '\n')
        wall = time.time() - t0
        o1 = opt_rows[0]
        row = dict(target=name, pitched=pl['pitched'], vfrac=round(pl['vfrac'], 2), sharp=pl['sharp'], midi=round(midi, 2),
                   notes=pl['notes'], bend=round(pl['bend'], 2), vib_depth=round(pl['vib_depth'], 2), protect=protect,
                   prep_s=round(t_prep, 3), round1=r1, round2=r2, extra_restarts=extra, padded=bool(end_db < -35),
                   winner=o1['structure'], loss24=o1['loss24'], loss48=o1['loss48'], parts48=o1['parts48'], simplified=o1['simplified'],
                   renders=clock.n, wall_s=round(wall, 2), best_at={s: clock.at(s) for s in (1, 2, 5, 10)}, code=o1['code'],
                   options=opt_rows, trace=clock.trace[::max(1, len(clock.trace) // 50)])
        sf.write(f'{OUT}/{name}_target.wav', x48a.astype(np.float32), 48000)
        rows.append(row)
        print(json.dumps(dict(target=name, options=[(o['tag'], o['structure'], o['loss48']) for o in opt_rows], extra=extra, renders=clock.n, wall_s=row['wall_s'])), flush=True)
        json.dump(rows, open(f'{OUT}/results.json', 'w'), indent=1)
    S.close(); S48.close()


if __name__ == '__main__':
    main()
