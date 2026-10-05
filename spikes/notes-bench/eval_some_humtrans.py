"""SOME (openvpi) notes on the 50 HumTrans clips, scored like bench_grid.py: free-timing protocol and tempo mode
(SOME notes shifted to the clip's bar-1 offset from grid_offsets.json, then the same rquant grid + spelling)."""
import json, math, os, sys, numpy as np, pretty_midi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, '/mnt/data/Auralize/ext/render-poc')
import evalnotes as ev, replicate_lines as R
from bench_grid import grid_scores, D, OFF
S = json.load(open(sys.argv[1])); offs = json.load(open(OFF))
rows = []
for k in [l.strip() for l in open(f'{D}/keys.txt')]:
    notes = S[f'{D}/wav/{k}.wav']
    ref = ev.midi_notes(f'{D}/midi_ref/{k}.mid'); bpm = float(pretty_midi.PrettyMIDI(f'{D}/midi_ref/{k}.mid').get_tempo_changes()[1][0])
    evs = [dict(t0=a, t1=b, midi=m) for a, b, m in notes]; R.spell(evs)
    fr = ev.evaluate_clip(ref, [(e['t0'], e['t1'], e['midi']) for e in evs])
    step = 60 / bpm / 4; bars = int(math.ceil((ref[-1][1] + 1e-3) / (16 * step))); d = offs[k]
    g = R.grid_events([dict(e, t0=e['t0'] + d, t1=e['t1'] + d) for e in evs], bpm, bars)
    rows.append(dict(COn=fr['COn'][2], COnP_oi=fr['COnP_oi'][2], **grid_scores(ref, step, g)))
m = lambda f: round(float(np.mean([r[f] for r in rows])), 3)
print(json.dumps(dict(variant='SOME', set=os.environ.get('BENCH_SET', 'test_subset'), COn=m('COn'), COnP_oi=m('COnP_oi'), step_F=m('step_F'), stepP_F=m('stepP_F'), near_F=m('near_F'), seq=m('seq'))))
