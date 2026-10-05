"""Synthetic check of rhythm-quantization strategies for sung onsets against a known tempo (vectorised).
Fork D, Auralize research. Results are SYNTHETIC: Gaussian onset jitter + global offset (+ optional tempo drift)."""
import numpy as np, time
rng = np.random.default_rng(1)
U = 12  # grid unit = 1/12 beat (LCM of 16ths and 8th-triplets)
PAT = {'q': [0], 'e8': [0, 6], 'dot': [0, 9], 's16': [0, 3, 6, 9], 'e16': [0, 6, 9],
       'trip': [0, 4, 8], 'off8': [6], 'hold': []}
P_STRAIGHT = {'q': .25, 'e8': .25, 'dot': .08, 's16': .05, 'e16': .07, 'off8': .07, 'hold': .23}
RES_MIX = np.array([0, 3, 4, 6, 8, 9]); RES_STR = np.array([0, 3, 6, 9])
LOGP = {0: np.log(.40), 6: np.log(.25), 3: np.log(.08), 9: np.log(.10), 4: np.log(.05), 8: np.log(.05)}
TYPE = {0: 0, 3: 1, 6: 1, 9: 1, 4: 2, 8: 2}

def make_score(n_beats, p_trip):
    pos = []
    names = list(P_STRAIGHT); pr = np.array([P_STRAIGHT[k] for k in names]); pr /= pr.sum()
    for b in range(n_beats):
        pat = 'q' if b == 0 else ('trip' if rng.random() < p_trip else names[rng.choice(len(names), p=pr)])
        pos += [b * U + o for o in PAT[pat]]
    return np.array(pos)

def perform(score, beat_s, sigma, offset, drift_sd):
    nb = score.max() // U + 2
    lt = np.cumsum(rng.normal(0, drift_sd, nb)); lt -= lt[0]
    bl = beat_s * np.exp(lt); bt = np.concatenate([[0], np.cumsum(bl)])
    b = score // U; fr = (score % U) / U
    return bt[b] + fr * bl[b] + offset + rng.normal(0, sigma, len(score))

def naive(t, beat_s, res, off=0.0):
    x = (t - off) / beat_s * U
    grid = np.concatenate([b * U + res for b in range(int(x.max() // U) + 3)])
    return grid[np.abs(x[:, None] - grid[None, :]).argmin(1)]

def dp(t, beat_s, sigma, res=RES_MIX, offsets=np.arange(-0.15, 0.1501, 0.005), tempo=None, tempo_sd=0.02):
    tr = np.array([1.0]) if tempo is None else np.asarray(tempo); lr = np.log(tr); NT = len(tr)
    best = (-np.inf, None, None)
    for off in offsets:
        x = t - off; xu = x / beat_s * U
        cands = []
        for xi in xu:
            b0 = int(np.floor(xi / U))
            c = np.concatenate([b * U + res for b in range(max(b0 - 1, 0), b0 + 2)])
            cands.append(c[np.abs(c - xi) <= U])           # within +-1 beat
        pri = [np.array([LOGP[int(r)] for r in c % U]) for c in cands]
        typ = [np.array([TYPE[int(r)] for r in c % U]) for c in cands]
        # first note: absolute anchor
        c0 = cands[0]
        V = (pri[0] - 0.5 * ((x[0] - c0 / U * beat_s) / sigma) ** 2)[:, None] - 0.5 * (lr[None, :] / 0.03) ** 2
        BPs = []
        for n in range(1, len(x)):
            ci, cj = cands[n], cands[n - 1]
            d = ci[:, None] - cj[None, :]                   # score IOI in units
            valid = (d > 0) & (d <= 4 * U)
            same_beat = (ci[:, None] // U) == (cj[None, :] // U)
            ti, tj = typ[n][:, None], typ[n - 1][None, :]
            valid &= ~(same_beat & (ti > 0) & (tj > 0) & (ti != tj))
            ioi = x[n] - x[n - 1]
            # ll[i,k,j,kk]
            pred = d[:, None, :, None] / U * beat_s * tr[None, :, None, None]
            ll = -0.5 * ((ioi - pred) / (1.2 * sigma)) ** 2
            if NT == 1:
                ll = ll - 0.5 * ((x[n] - ci / U * beat_s) / (2 * sigma))[:, None, None, None] ** 2
            trans = -0.5 * ((lr[None, :, None, None] - lr[None, None, None, :]) / tempo_sd) ** 2 if NT > 1 else 0
            tot = V[None, None, :, :] + ll + trans
            tot = np.where(valid[:, None, :, None], tot, -np.inf)
            flat = tot.reshape(len(ci), NT, -1)
            arg = flat.argmax(-1)
            V = np.take_along_axis(flat, arg[..., None], -1)[..., 0] + pri[n][:, None]
            BPs.append(arg)
        if V.max() > best[0]:
            i, k = np.unravel_index(V.argmax(), V.shape); path = [cands[-1][i]]
            for n in range(len(x) - 1, 0, -1):
                a = BPs[n - 1][i, k]; i, k = divmod(a, NT); path.append(cands[n - 1][i])
            best = (V.max(), np.array(path[::-1]), off)
    return best[1], best[2]

def run(trials, bpm, sigma, p_trip=0.0, drift_sd=0.0, offset_range=0.08, tempo_track=False):
    beat_s = 60 / bpm
    acc = {k: [] for k in ['snap16', 'snap16+off', 'snapMix+off', 'dpStraight', 'dpMix'] + (['dpMix+tempo'] if tempo_track else [])}
    for _ in range(trials):
        s = make_score(8, p_trip)
        t = perform(s, beat_s, sigma, rng.uniform(-offset_range, offset_range), drift_sd)
        r = ((t / (beat_s / 2) + 0.5) % 1 - 0.5) * (beat_s / 2); eo = np.median(r)  # crude offset estimate
        acc['snap16'].append(np.mean(naive(t, beat_s, RES_STR) == s))
        acc['snap16+off'].append(np.mean(naive(t, beat_s, RES_STR, eo) == s))
        acc['snapMix+off'].append(np.mean(naive(t, beat_s, RES_MIX, eo) == s))
        acc['dpStraight'].append(np.mean(dp(t, beat_s, max(sigma, .03), RES_STR)[0] == s))
        acc['dpMix'].append(np.mean(dp(t, beat_s, max(sigma, .03), RES_MIX)[0] == s))
        if tempo_track:
            q, _ = dp(t, beat_s, max(sigma, .03), RES_MIX, offsets=np.arange(-0.1, 0.1001, 0.01),
                      tempo=np.exp(np.linspace(-0.15, 0.15, 15)), tempo_sd=0.02)
            acc['dpMix+tempo'].append(np.mean(q == s))
    return {k: round(100 * float(np.mean(v)), 1) for k, v in acc.items()}

if __name__ == '__main__':
    t0 = time.time()
    print('onset-position accuracy (% of notes on the exact correct 1/12-beat grid slot); 8-beat phrases; offset U(-80,80) ms')
    for bpm in (90, 140):
        for sigma in (0.02, 0.035, 0.05):
            for p in (0.0, 0.2):
                print(f'click-locked bpm={bpm:3d} jitter={int(sigma*1e3)}ms triplet-beats={p:.1f}:', run(60, bpm, sigma, p), flush=True)
    for d in (0.01, 0.025):
        print(f'tempo drift sd={d}/beat (no click after count-in) bpm=100 jitter=35ms trip=0.2:', run(25, 100, 0.035, 0.2, drift_sd=d, tempo_track=True), flush=True)
    print('elapsed %.1fs' % (time.time() - t0))
