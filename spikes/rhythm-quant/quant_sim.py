"""Synthetic check of rhythm-quantization strategies for sung onsets against a known tempo.
Fork D, Auralize research. Pure numpy. Results are SYNTHETIC (not real singing)."""
import numpy as np
from fractions import Fraction as F

rng = np.random.default_rng(0)
# rhythm vocabulary per beat (onset offsets within one beat, in beats); None = rest beat / held
BEAT_PATTERNS = {
    'q':     [F(0)],                       # quarter
    'e8':    [F(0), F(1, 2)],              # two eighths
    'dot':   [F(0), F(3, 4)],              # dotted 8th + 16th
    's16':   [F(0), F(1, 4), F(1, 2), F(3, 4)],
    'e16':   [F(0), F(1, 2), F(3, 4)],     # 8th + two 16ths
    'trip':  [F(0), F(1, 3), F(2, 3)],     # triplet 8ths
    'off8':  [F(1, 2)],                    # rest + off-beat 8th (syncopation)
    'hold':  [],                           # held / rest beat
}
P_STRAIGHT = {'q': .25, 'e8': .25, 'dot': .08, 's16': .05, 'e16': .07, 'off8': .07, 'hold': .23}

def make_score(n_beats, p_trip):
    pos = []
    for b in range(n_beats):
        if b == 0:
            pat = 'q'
        elif rng.random() < p_trip:
            pat = 'trip'
        else:
            names = list(P_STRAIGHT); pr = np.array([P_STRAIGHT[k] for k in names]); pr /= pr.sum()
            pat = names[rng.choice(len(names), p=pr)]
        pos += [F(b) + o for o in BEAT_PATTERNS[pat]]
    return pos

def perform(score, beat_s, sigma, offset, drift_sd):
    # log-tempo random walk per beat (drift_sd=0 -> locked to click)
    n_beats = int(max(score)) + 2
    lt = np.cumsum(rng.normal(0, drift_sd, n_beats)); lt -= lt[0]
    beat_len = beat_s * np.exp(lt)
    beat_t = np.concatenate([[0], np.cumsum(beat_len)])
    t = []
    for p in score:
        b = int(p); fr = float(p - b)
        t.append(beat_t[b] + fr * beat_len[b] + offset + rng.normal(0, sigma))
    return np.array(t)

GRID16 = [F(0), F(1, 4), F(1, 2), F(3, 4)]
GRIDMIX = [F(0), F(1, 4), F(1, 3), F(1, 2), F(2, 3), F(3, 4)]
LOGPRIOR = {F(0): np.log(.40), F(1, 2): np.log(.25), F(1, 4): np.log(.08), F(3, 4): np.log(.10),
            F(1, 3): np.log(.06), F(2, 3): np.log(.06)}

def naive(t, beat_s, grid, offset=0.0):
    out = []
    for x in t - offset:
        b = np.floor(x / beat_s); fr = x / beat_s - b
        cands = [(abs(fr - float(g)), F(int(b)) + g) for g in grid] + [(abs(fr - 1), F(int(b) + 1))]
        out.append(min(cands)[1])
    return out

def dp_quant(t, beat_s, sigma=0.04, offsets=np.arange(-0.15, 0.1501, 0.005), trip_pen=np.log(0.15),
             tempo_ratios=(1.0,), tempo_sd=0.0):
    """Viterbi over (grid position, tempo) per note; positions strictly increasing;
    a beat cannot mix duple (1/4,3/4) and triple (1/3,2/3) subdivisions; global offset by grid search."""
    best = (-np.inf, None)
    lr = np.log(np.array(tempo_ratios))
    for off in offsets:
        x = t - off
        # candidates: score positions within +-0.75 beat of nominal position x/beat_s
        cand = []
        for xi in x:
            c = []
            b0 = int(np.floor(xi / beat_s)) - 2
            for b in range(max(b0, 0), b0 + 5):
                for g in GRIDMIX:
                    c.append(F(b) + g)
            cand.append(c)
        # state: (cand index, tempo idx); we model performed time via cumulative warping: time(p) = anchor + (p - p_anchor)*beat_s*ratio
        # Simplification: track tempo ratio as a slowly varying latent; predicted time of note n given previous note (p', t'):
        # t_n ~ N(t'_hat + (p - p')*beat_s*r, sigma^2) mixed with absolute-grid term to stop accumulation.
        NT = len(tempo_ratios)
        V = []; BP = []
        for n in range(len(x)):
            cs = cand[n]
            v = np.full((len(cs), NT), -np.inf); bp = np.zeros((len(cs), NT, 2), int)
            for i, p in enumerate(cs):
                g = p - int(p)
                pri = LOGPRIOR[g] + (trip_pen if g in (F(1, 3), F(2, 3)) else 0)
                for k in range(NT):
                    if n == 0:
                        # first note: absolute alignment to click grid
                        v[i, k] = pri - 0.5 * ((x[n] - float(p) * beat_s) / sigma) ** 2 - (0 if NT == 1 else 0.5 * (lr[k] / 0.02) ** 2)
                        continue
                    bestv = -np.inf; arg = (0, 0)
                    for j, q in enumerate(cand[n - 1]):
                        if q >= p: continue
                        # forbid mixing subdivision types inside one beat
                        if int(q) == int(p):
                            gq, gp = q - int(q), p - int(p)
                            tq = 3 if gq in (F(1, 3), F(2, 3)) else (4 if gq in (F(1, 4), F(3, 4)) else 0)
                            tp = 3 if gp in (F(1, 3), F(2, 3)) else (4 if gp in (F(1, 4), F(3, 4)) else 0)
                            if tq and tp and tq != tp: continue
                        if float(p - q) > 4: continue
                        for kk in range(NT):
                            if V[n - 1][j, kk] == -np.inf: continue
                            ioi_pred = float(p - q) * beat_s * tempo_ratios[k]
                            ll = -0.5 * (((x[n] - x[n - 1]) - ioi_pred) / (sigma * 1.2)) ** 2
                            # weak absolute anchor (click grid) when tempo locked
                            if NT == 1:
                                ll += -0.5 * ((x[n] - float(p) * beat_s) / (sigma * 2.0)) ** 2
                            tr = 0 if NT == 1 else -0.5 * ((lr[k] - lr[kk]) / max(tempo_sd, 1e-6)) ** 2
                            val = V[n - 1][j, kk] + ll + tr
                            if val > bestv: bestv, arg = val, (j, kk)
                    v[i, k] = bestv + pri; bp[i, k] = arg
            V.append(v); BP.append(bp)
        tot = V[-1].max()
        if tot > best[0]:
            i, k = np.unravel_index(np.argmax(V[-1]), V[-1].shape)
            path = []
            for n in range(len(x) - 1, -1, -1):
                path.append(cand[n][i]); i, k = BP[n][i, k] if n > 0 else (i, k)
            best = (tot, path[::-1], off)
    return best[1], best[2]

def acc(est, ref):
    # relative correctness: allow a whole-beat shift of the entire phrase? no: absolute position must match
    return np.mean([e == r for e, r in zip(est, ref)])

def run(trials=60, bpm=100, sigma=0.035, offset_range=0.08, drift_sd=0.0, p_trip=0.0, tempo_track=False):
    beat_s = 60 / bpm
    res = {'naive16': [], 'naive16+off': [], 'naiveMix+off': [], 'dp': []}
    for _ in range(trials):
        score = make_score(8, p_trip)
        off = rng.uniform(-offset_range, offset_range)
        t = perform(score, beat_s, sigma, off, drift_sd)
        res['naive16'].append(acc(naive(t, beat_s, GRID16), score))
        # oracle-free offset estimate for naive: median residual to nearest 8th
        r = ((t / (beat_s / 2) + 0.5) % 1 - 0.5) * (beat_s / 2); est_off = np.median(r)
        res['naive16+off'].append(acc(naive(t, beat_s, GRID16, est_off), score))
        res['naiveMix+off'].append(acc(naive(t, beat_s, GRIDMIX, est_off), score))
        if tempo_track:
            q, _ = dp_quant(t, beat_s, sigma=max(sigma, 0.03), offsets=np.arange(-0.1, 0.1001, 0.01),
                            tempo_ratios=tuple(np.exp(np.linspace(-0.12, 0.12, 13))), tempo_sd=0.03)
        else:
            q, _ = dp_quant(t, beat_s, sigma=max(sigma, 0.03))
        res['dp'].append(acc(q, score))
    return {k: round(float(np.mean(v)) * 100, 1) for k, v in res.items()}

if __name__ == '__main__':
    import sys, time
    t0 = time.time()
    for bpm in (90, 120):
        for sigma in (0.02, 0.035, 0.05):
            for p_trip in (0.0, 0.15):
                print(f'locked bpm={bpm} sigma={int(sigma*1000)}ms p_trip={p_trip}:', run(trials=40, bpm=bpm, sigma=sigma, p_trip=p_trip), flush=True)
    for drift in (0.01, 0.02):
        print(f'drift bpm=100 sigma=35ms drift_sd={drift}/beat no-tempo-track:', run(trials=30, bpm=100, sigma=0.035, drift_sd=drift), flush=True)
        print(f'drift bpm=100 sigma=35ms drift_sd={drift}/beat tempo-track:', run(trials=15, bpm=100, sigma=0.035, drift_sd=drift, tempo_track=True), flush=True)
    print('elapsed', round(time.time() - t0, 1), 's')
