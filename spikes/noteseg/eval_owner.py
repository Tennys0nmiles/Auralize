"""The owner's own sing-backs (Lab takes with an answer key): transcriber A with SOME's boundaries (run live on the
same window) vs the trained note model vs onset-first, all with our pitch and spelling, scored like the Lab
(A.score_melody). LAT_MS sets the latency for every take (default: today's calibrated 318 ms).

  python eval_owner.py [MODEL.onnx]
"""
import json, os, sys
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
sys.path.insert(0, '/home/xesun/projects/Auralize/apps/lab'); sys.path.insert(0, '/mnt/data/Auralize/ext/render-poc')
import analysis as A, replicate_lines as R, noteseg

LAB = '/mnt/data/Auralize/lab'; model = sys.argv[1] if len(sys.argv) > 1 else None
rows = []
for f in sorted(os.listdir(f'{LAB}/takes')):
    if not f.endswith('-melody.json'): continue
    t = json.load(open(f'{LAB}/takes/{f}'))
    if not t.get('test'): continue
    y, sr = sf.read(f'{LAB}/takes/{f[:-5]}.wav', always_2d=True); x = y.mean(1)
    x = resample_poly(x, 48000, sr) if sr != 48000 else x
    op = t['opts']; bpm, bars = float(t['bpm']), int(t['bars'])
    lat = float(os.environ.get('LAT_MS', 318))   # today's calibrated latency for every take (some were recorded with 230)
    xw, offset, _ = A.window(x, bpm, bars, bool(op.get('countin', True)), lat / 1000)
    tgt = t['test']['target']; out = dict(id=t['id'])
    some = R.some_segments(xw, 48000)   # SOME live (its worker), on exactly this window
    for name, segs in (('SOME', some), ('model', noteseg.segments(xw, 48000, model) or False), ('onset-first', False)):
        _, ev, _ = R.line_events(xw, 48000, bpm, bars, offset, segments=segs)
        sc = A.score_melody([e for e in ev if e.get('midi') is not None], tgt)
        out[name] = (sc['stepP_F'], sc['step_F'], sc['seq'])
    rows.append(out); print(out, flush=True)
for name in ('SOME', 'model', 'onset-first'):
    v = np.array([r[name] for r in rows])
    print(f'{name:12s} step+pitch F {v[:, 0].mean():.3f}  step F {v[:, 1].mean():.3f}  seq {v[:, 2].mean():.3f}  ({len(rows)} sing-backs)')
