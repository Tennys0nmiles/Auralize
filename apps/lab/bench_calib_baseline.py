#!/usr/bin/env python3
"""The owner's Calibrate imitations as every other profile's instrument-matching baseline (instruments.calibrated_boosts,
base=...). There are no other voices' recordings yet, so "other voices" are the owner's 49 calibration recordings
pitch-shifted with a phase vocoder (pitch and formants move together, like a smaller / larger vocal tract), re-cut into
notes exactly like /api/calib_record. Owner, 2026-10-07: "my impression recordings ... should be the baseline across all
accounts so that there isnt no impression of the instruments. the individualization still overrides that".

  A  the owner calibrated the instrument the user means: is the right one ranked higher with the baseline?
  B  the owner did not (baseline without it): how often does the baseline put a wrong instrument first?
  C  the user already taught the right instrument by picks (2 notes of the recording, the 3rd is the take): does the
     baseline get in the way of what they taught?

  MEM=2G scripts/capped.sh /mnt/data/Auralize/venv/bin/python apps/lab/bench_calib_baseline.py [UNITS.json]
UNITS.json caches the shifted notes (made on the first run: needs the scorer pages).
"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, '/mnt/data/Auralize/ext/render-poc')
import instruments as I, match as M   # noqa: E402

LAB = os.environ.get('AURALIZE_LAB_READ', '/mnt/data/Auralize/lab')
PROFILE = '/mnt/data/Auralize/recordings/owner-20261005-0608/profile.json'
SHIFTS = [-4, -2, 0, 2, 4]


def shifted_units(me, path):
    if os.path.exists(path): return json.load(open(path))
    import soundfile as sf, librosa, fastfit as F
    S = F.ScoreServer(k=1, sr=24000, nice=5); res = {}
    try:
        for n, c in sorted(me.items()):
            x, _ = sf.read(f"{LAB}/calib/{c['file']}", always_2d=True); x = x.mean(1)
            lead = I.LEAD_CLICKS * I.CLICK_S + c['latency_ms'] / 1000
            for s in SHIFTS:
                y = librosa.effects.pitch_shift(x.astype(np.float32), sr=48000, n_steps=s) if s else x
                res.setdefault(str(s), {})[n] = I.imitation_units(np.asarray(y, float), c['notes'], lead, S)
            print(n, flush=True)
    finally:
        S.close()
    json.dump(res, open(path, 'w'), default=float)
    return res


def main(path):
    prof = json.load(open(PROFILE))
    cands = [p['name'] for p in I.presets()]
    me = {n: dict(c, units=[u for u in c['units'] if u and not u.get('from_pick')]) for n, c in I.load_calibrations(LAB).items()}
    X = {int(float(k)): v for k, v in shifted_units(me, path).items()}
    ru_cache = {}

    def order(q, own, base, sound_u):   # server.run_instrument's scoring
        k = id(sound_u)
        if k not in ru_cache: ru_cache[k] = [n for _, n, *_ in M.rank_unit(sound_u, prof, melodic=False) if n in cands]
        s = {n: 1.0 / (10 + i) for i, n in enumerate(ru_cache[k])}
        for n, (b, *_) in I.calibrated_boosts(q, own, cands, base).items(): s[n] = s.get(n, 0) + 0.1 * b
        return sorted(s, key=lambda n: -s[n])

    def rk(o, n): return o.index(n) if n in o else 999
    W = I.BASE_WEIGHT
    print(f'baseline weight {W}, pick weight {I.PICK_WEIGHT}; "other voices" = the owner\'s calibrations pitch-shifted\n')
    for sh in SHIFTS:
        units = {n: [u for u in us if u and I._feat(u) is not None] for n, us in X[sh].items()}
        units = {n: q for n, q in units.items() if len(q) == 3}
        print(f'shift {sh:+d} semitones ({len(units)} recordings)')
        if sh:
            r0 = [rk(order(q, {}, None, q[1]), n) for n, q in units.items()]
            r1 = [rk(order(q, {}, me, q[1]), n) for n, q in units.items()]
            print('  A owner calibrated it      ' + '   '.join(f'{k}: top1 {np.mean(np.array(r) == 0):.2f} top3 {np.mean(np.array(r) < 3):.2f} top10 {np.mean(np.array(r) < 10):.2f}' for k, r in (('sound match only', r0), ('with baseline', r1))))
        b0, b1, wrong = [], [], []
        for n, q in units.items():
            bm = {k: v for k, v in me.items() if k != n}
            o0, o1 = order(q, {}, None, q[1]), order(q, {}, bm, q[1])
            b0.append(rk(o0, n) < 3); b1.append(rk(o1, n) < 3); wrong.append(o1[0] != o0[0] and o1[0] != n)
        print(f'  B owner did not calibrate  top3 {np.mean(b0):.2f} -> {np.mean(b1):.2f} with baseline; baseline put a wrong instrument first in {np.mean(wrong):.2f}')
        c0, c1 = [], []
        for n, q in units.items():
            for i in range(3):
                own = {n: dict(name=n, units=[dict(u, from_pick='t') for j, u in enumerate(q) if j != i])}
                c0.append(rk(order([q[i]], own, None, q[i]), n)); c1.append(rk(order([q[i]], own, me, q[i]), n))
        print('  C user taught it by picks  ' + '   '.join(f'{k}: top1 {np.mean(np.array(r) == 0):.2f} top3 {np.mean(np.array(r) < 3):.2f}' for k, r in (('own examples only', c0), ('with baseline', c1))))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '/tmp/calib_baseline_units.json')
