"""Tune the segmenter's decoding thresholds on the HumTrans tuning set (test_subset): the model's frame probabilities
are computed once per clip, then each (onset, activity) threshold pair is decoded to a SEG_JSON and scored with
bench_grid.py (the same protocol as SOME's numbers). The held-out set is only run with the chosen pair.

  python sweep.py MODEL.onnx OUTDIR [test_subset|heldout] [on,act on,act ...]
"""
import json, os, subprocess, sys
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
sys.path.insert(0, '/mnt/data/Auralize/ext/render-poc')
import noteseg as NS

model, outd = sys.argv[1], sys.argv[2]; setname = sys.argv[3] if len(sys.argv) > 3 else 'test_subset'
pairs = [tuple(map(float, a.split(','))) for a in sys.argv[4:]] or [(o, a) for o in (0.3, 0.4, 0.5, 0.6) for a in (0.4, 0.5)]
os.makedirs(outd, exist_ok=True)
D = f'/mnt/data/Auralize/datasets/humtrans/{setname}'
files = [f'{D}/wav/{l.strip()}.wav' for l in open(f'{D}/keys.txt')]
cache = f'{outd}/probs_{setname}.npz'
if os.path.exists(cache):
    P = dict(np.load(cache))
else:
    P = {}
    for p in files:
        y, sr = sf.read(p, always_2d=True); y = y.mean(1)
        P[p] = NS.probs(resample_poly(np.concatenate([np.zeros(int(0.3 * sr)), y]), NS.SR, sr), model).astype(np.float32)
    np.savez(cache, **P)
fr = NS.HOP / NS.SR
bench = os.path.expanduser('~/projects/Auralize/spikes/notes-bench/bench_grid.py')
for on, act in pairs:
    segs = {p: [[max(0.0, a * fr - 0.3), b * fr - 0.3, float('nan')] for a, b in NS.decode(P[p][:, 0], P[p][:, 1], on, act) if b * fr - 0.3 > 0.02]
            for p in files}
    sj = f'{outd}/seg_{setname}_{on}_{act}.json'; json.dump(segs, open(sj, 'w'))
    env = dict(os.environ, SEG_JSON=sj, BENCH_SET=setname, PROCS=os.environ.get('PROCS', '4'))
    r = subprocess.run([sys.executable, bench, f'nn_on{on}_act{act}'], env=env, capture_output=True, text=True)
    line = [l for l in r.stdout.splitlines() if l.startswith('{')]
    s = json.loads(line[-1]) if line else dict(error=r.stderr[-400:])
    print(f'on {on} act {act}:', {k: s.get(k) for k in ('COnP_oi', 'step_F', 'stepP_F', 'near_F', 'seq', 'error')}, flush=True)
