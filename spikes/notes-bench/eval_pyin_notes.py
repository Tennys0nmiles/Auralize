import json, sys, numpy as np
sys.path.insert(0, '/mnt/data/Auralize/ext/notes-bench')
import evalnotes as ev
D = '/mnt/data/Auralize/datasets/humtrans/test_subset'
raw = json.load(open('pyin_notes_raw.json'))
rows = []; tp = 0
for k, v in raw.items():
    ref = ev.midi_notes(f'{D}/midi_ref/{k}.mid')
    est3 = [tuple(n[:3]) for n in v['notes']]
    r = ev.evaluate_clip(ref, est3); r['key'] = k; rows.append(r); tp += v['sec']
s = ev.summarize(rows); s['clips'] = len(rows)
for g in 'FM':
    sub = [r for r in rows if r['key'].startswith(g)]
    s[f'COnP_F_{g}'] = round(float(np.mean([r['COnP'][2] for r in sub])), 3)
    s[f'COnP_oi_F_{g}'] = round(float(np.mean([r['COnP_oi'][2] for r in sub])), 3)
print(json.dumps(s))
json.dump({'summary': s, 'rows': rows}, open('results_pyin_notes.json', 'w'), default=float)
