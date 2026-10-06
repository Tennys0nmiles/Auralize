"""Rhythm quantisation to a 16th grid with a metrical prior (beat > 8th > 16th), consistent inter-onset intervals and
a global phase search (Viterbi). Compact version of session 2's dp_quant (spikes/rhythm-quant/quant_sim.py), straight
grid only. quantise(onsets_s, step_s) -> list of 16th-step positions (strictly increasing; can be < 0 before bar 1)."""
import numpy as np

# -log prior by position within a beat (16th index 0..3): beat, 16th, 8th, 16th
PRIOR = -np.log(np.array([0.40, 0.08, 0.25, 0.10]))


def quantise(t, step, sigma=None, offsets=np.arange(-0.08, 0.0801, 0.01), prior_w=None, ioi_w=None, reach=3):
    import os
    # sigma 0.05 (was 0.035): rhythm_bench (AVP voices, 35 ms jitter) hit F 0.896 -> 0.911; HumTrans held-out step+pitch 0.702 -> 0.707
    sigma = float(os.environ.get('RQ_SIGMA', 0.05)) if sigma is None else sigma
    prior_w = float(os.environ.get('RQ_PRIOR', 1.0)) if prior_w is None else prior_w
    ioi_w = float(os.environ.get('RQ_IOI', 1.0)) if ioi_w is None else ioi_w
    t = np.asarray(t, float)
    if len(t) == 0:
        return []
    # wide phase search (owner's free takes sat ~one 16th late even after the measured latency: regular 8ths on the
    # odd 16ths): also try shifts up to RQ_WIDE steps, with a per-note penalty for shifting more than half a step
    wide = float(os.environ.get('RQ_WIDE', 1.2)); pen = float(os.environ.get('RQ_OFFPEN', 0.5))
    if wide > 0:
        offsets = np.unique(np.concatenate([offsets, np.arange(-wide, wide + 1e-9, 0.1) * step]))
    best = (np.inf, None)
    for off in offsets:
        x = (t - off) / step
        # candidates may be negative (sounds before bar 1, e.g. during the count-in); callers drop positions < 0
        cands = [np.arange(int(round(xi)) - reach, int(round(xi)) + reach + 1) for xi in x]
        V = [((x[0] - cands[0]) * step / sigma) ** 2 + prior_w * PRIOR[cands[0] % 4]]
        B = [None]
        for n in range(1, len(x)):
            c, pc = cands[n], cands[n - 1]
            absc = ((x[n] - c) * step / sigma) ** 2 * 0.5 + prior_w * PRIOR[c % 4]
            # transition: strictly increasing positions, IOI consistency
            dp = c[:, None] - pc[None, :]
            ioi = ((((x[n] - x[n - 1]) - dp) * step) / (sigma * 1.2)) ** 2 * ioi_w
            tot = V[-1][None, :] + ioi
            tot[dp <= 0] = np.inf
            j = np.argmin(tot, axis=1)
            V.append(tot[np.arange(len(c)), j] + absc); B.append(j)
        k = int(np.argmin(V[-1])); cost = V[-1][k] + pen * len(x) * max(0.0, abs(off) / step - 0.5)
        if cost < best[0]:
            path = [cands[-1][k]]
            for n in range(len(x) - 1, 0, -1):
                k = B[n][k]; path.append(cands[n - 1][k])
            best = (cost, path[::-1])
    return [int(p) for p in best[1]]
