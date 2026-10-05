"""Synthetic check (v3) of rhythm quantization for sung onsets against a known tempo.
Model: t_n = pos_n*beat + delta_n + eps_n, eps ~ N(0, sigma^2). Click-locked: delta constant (grid-searched).
Drift: delta_n is a random walk (phase drift caused by tempo drift), tracked as a discrete HMM state.
Constraints: positions strictly increasing; a beat cannot mix duple (16th/8th) and triplet slots.
Results are SYNTHETIC."""
import numpy as np, time
rng = np.random.default_rng(1)
U = 12
PAT = {'q': [0], 'e8': [0, 6], 'dot': [0, 9], 's16': [0, 3, 6, 9], 'e16': [0, 6, 9],
       'trip': [0, 4, 8], 'off8': [6], 'hold': []}
P_STRAIGHT = {'q': .25, 'e8': .25, 'dot': .08, 's16': .05, 'e16': .07, 'off8': .07, 'hold': .23}
RES_MIX = np.array([0, 3, 4, 6, 8, 9]); RES_STR = np.array([0, 3, 6, 9]); RES_8 = np.array([0, 6])
# generic metrical prior (NOT fitted to the generator): beat > 8th > 16th > triplet
LOGP = {0: np.log(.30), 6: np.log(.25), 3: np.log(.15), 9: np.log(.15), 4: np.log(.075), 8: np.log(.075)}
TYPE = {0: 0, 3: 1, 6: 1, 9: 1, 4: 2, 8: 2}

def make_score(n_beats, p_trip):
    names = list(P_STRAIGHT); pr = np.array([P_STRAIGHT[k] for k in names]); pr /= pr.sum(); pos = []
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

def snap(t, beat_s, res, off=0.0):
    x = (t - off) / beat_s * U
    grid = np.concatenate([b * U + res for b in range(int(x.max() // U) + 3)])
    return grid[np.abs(x[:, None] - grid[None, :]).argmin(1)]

def est_offset(t, beat_s):
    # circular mean of onset phase relative to the 8th-note grid (robust to which 8th is used)
    ph = 2 * np.pi * t / (beat_s / 2)
    return np.angle(np.mean(np.exp(1j * ph))) / (2 * np.pi) * (beat_s / 2)

def dp(t, beat_s, sigma, res=RES_MIX, offsets=np.arange(-0.15, 0.1501, 0.005), drift=False, dsd=0.02):
    dgrid = np.arange(-0.25, 0.2501, 0.01) if drift else np.array([0.0])
    best = (-np.inf, None)
    for off in (offsets if not drift else [0.0]):
        x = t - off
        cands = []
        for xi in x / beat_s * U:
            b0 = int(np.floor(xi / U))
            c = np.concatenate([b * U + res for b in range(max(b0 - 2, 0), b0 + 3)])
            cands.append(c[np.abs(c - xi) <= 1.5 * U])
        pri = [np.array([LOGP[int(r)] for r in c % U]) for c in cands]
        typ = [np.array([TYPE[int(r)] for r in c % U]) for c in cands]
        def emis(n):  # [cand, delta]
            return -0.5 * ((x[n] - cands[n][:, None] / U * beat_s - dgrid[None, :]) / sigma) ** 2
        V = pri[0][:, None] + emis(0) - (0.5 * (dgrid / 0.1) ** 2)[None, :]
        BPs = []
        for n in range(1, len(x)):
            ci, cj = cands[n], cands[n - 1]
            d = ci[:, None] - cj[None, :]
            valid = (d > 0) & (d <= 4 * U)
            same = (ci[:, None] // U) == (cj[None, :] // U)
            ti, tj = typ[n][:, None], typ[n - 1][None, :]
            valid &= ~(same & (ti > 0) & (tj > 0) & (ti != tj))
            if drift:
                # delta transition: N(delta_i; delta_j, (dsd*beat*sqrt(beats elapsed))^2)
                el = np.maximum(d / U, 1 / U)[:, None, :, None]
                tr = -0.5 * ((dgrid[None, :, None, None] - dgrid[None, None, None, :]) / (dsd * beat_s * np.sqrt(el))) ** 2
                tot = V[None, None, :, :] + tr
            else:
                tot = np.broadcast_to(V[None, None, :, :], (len(ci), 1, len(cj), 1))
            tot = np.where(valid[:, None, :, None], tot, -np.inf)
            flat = tot.reshape(len(ci), len(dgrid), -1); arg = flat.argmax(-1)
            V = np.take_along_axis(flat, arg[..., None], -1)[..., 0] + pri[n][:, None] + emis(n)
            BPs.append(arg)
        if V.max() > best[0]:
            i, k = np.unravel_index(V.argmax(), V.shape); path = [cands[-1][i]]
            for n in range(len(x) - 1, 0, -1):
                i, k = divmod(BPs[n - 1][i, k], len(dgrid)); path.append(cands[n - 1][i])
            best = (V.max(), np.array(path[::-1]))
    return best[1]

def run(trials, bpm, sigma, p_trip=0.0, drift_sd=0.0, drift_track=False):
    beat_s = 60 / bpm
    keys = ['snap8+off', 'snap16+off', 'snapMix+off', 'dpStraight', 'dpMix'] + (['dpMix+drift'] if drift_track else [])
    acc = {k: [] for k in keys}
    for _ in range(trials):
        s = make_score(8, p_trip)
        t = perform(s, beat_s, sigma, rng.uniform(-0.08, 0.08), drift_sd)
        eo = est_offset(t, beat_s)
        for k, res in (('snap8+off', RES_8), ('snap16+off', RES_STR), ('snapMix+off', RES_MIX)):
            acc[k].append(np.mean(snap(t, beat_s, res, eo) == s))
        acc['dpStraight'].append(np.mean(dp(t, beat_s, max(sigma, .03), RES_STR) == s))
        acc['dpMix'].append(np.mean(dp(t, beat_s, max(sigma, .03), RES_MIX) == s))
        if drift_track:
            acc['dpMix+drift'].append(np.mean(dp(t, beat_s, max(sigma, .03), RES_MIX, drift=True, dsd=0.03) == s))
    return {k: round(100 * float(np.mean(v)), 1) for k, v in acc.items()}

if __name__ == '__main__':
    t0 = time.time()
    print('Exact-slot onset accuracy (%), 8-beat phrases, global offset U(-80,80) ms, 50 trials/row')
    for bpm in (80, 110, 140):
        for sigma in (0.02, 0.035, 0.05):
            for p in (0.0, 0.2):
                print(f'locked bpm={bpm:3d} jitter={int(sigma*1e3)}ms tripBeats={p:.1f}:', run(50, bpm, sigma, p), flush=True)
    for d in (0.01, 0.025):
        print(f'drift sd={d}/beat bpm=100 jitter=35ms tripBeats=0.2:', run(25, 100, 0.035, 0.2, drift_sd=d, drift_track=True), flush=True)
    print('elapsed %.1fs' % (time.time() - t0))
