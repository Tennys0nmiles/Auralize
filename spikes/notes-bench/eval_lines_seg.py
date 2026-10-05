"""Evaluate the line pipeline's note segmentation (replicate_lines.line_events, no tempo grid) on the same 50 HumTrans
clips and protocol as the session-2 benchmark (evalnotes.evaluate_clip: shifted onset protocol, COn/COnP, octave-invariant).
HumTrans is CC BY-NC (evaluation only).  Usage: python eval_lines_seg.py [variant]"""
import json, os, sys, time, warnings
warnings.filterwarnings('ignore')
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, '/mnt/data/Auralize/ext/render-poc')
import evalnotes as ev
import replicate_lines as R
D = '/mnt/data/Auralize/datasets/humtrans/test_subset'
keys = [l.strip() for l in open(f'{D}/keys.txt')]
variant = sys.argv[1] if len(sys.argv) > 1 else 'onset_first'
rows, t_audio, t_proc = [], 0.0, 0.0
for k in keys:
    y, sr = sf.read(f'{D}/wav/{k}.wav', always_2d=True); y = y.mean(1)
    x = resample_poly(y, 48000, sr) if sr != 48000 else y
    t_audio += len(y) / sr; t0 = time.perf_counter()
    kind, ev_, vf = R.line_events(x, 48000, None, None, 0.0)
    t_proc += time.perf_counter() - t0
    est = [(e['t0'], e['t1'], int(round(e['midi']))) for e in ev_ if e.get('midi') is not None]
    r = ev.evaluate_clip(ev.midi_notes(f'{D}/midi_ref/{k}.mid'), est); r['key'] = k; rows.append(r)
s = ev.summarize(rows); s['RTF'] = round(t_proc / t_audio, 4); s['clips'] = len(rows)
print(variant, json.dumps({k: s[k] for k in ('COn', 'COnP', 'COnP_oi', 'COn_100', 'seq_acc', 'int_acc', 'n_est/n_ref', 'RTF')}))
json.dump({'summary': s, 'rows': rows}, open(f'/mnt/data/Auralize/ext/notes-bench/results_lines_{variant}.json', 'w'), default=float)
