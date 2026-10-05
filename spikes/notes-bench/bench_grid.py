"""Melody transcription benchmark for the Lab, in both modes, on the 50 HumTrans clips (CC BY-NC, evaluation only).
HumTrans references are MIDI on a 16th grid at a known tempo and the hums follow them, so tempo mode is tested as the
Lab uses it: given the tempo and where bar 1 starts (the Lab knows this from the count-in; here it comes from a
per-clip alignment cached in grid_offsets.json, computed once with the baseline so all variants share it).
Metrics
  free  : COn F, COnP_oi F (shifted protocol, 50 ms, as eval_lines_seg.py)
  grid  : exact-step F (onset on the right 16th), exact-step+pitch F (octave-invariant), +-1-step+pitch F,
          and pitch-sequence accuracy (1 - edit distance / n_ref)
Variants are env settings read by replicate_lines.line_events (PITCH=pyin|swift, ...).
Usage: [ENV=..] python bench_grid.py <name>"""
import json, math, os, sys, time, warnings
warnings.filterwarnings('ignore')
import numpy as np, soundfile as sf, pretty_midi
from scipy.signal import resample_poly
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, '/mnt/data/Auralize/ext/render-poc')
import evalnotes as ev

SET = os.environ.get('BENCH_SET', 'test_subset')   # test_subset (50 clips, used for tuning) | heldout (150 other test clips)
D = f'/mnt/data/Auralize/datasets/humtrans/{SET}'
OFF = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'grid_offsets.json' if SET == 'test_subset' else f'grid_offsets_{SET}.json')


def neutral_offset(k):
    """Where bar 1 starts, independent of any transcriber: the shift that best lines up the audio's onset-strength
    envelope with the reference onsets (est_time + d = ref_time convention, as evalnotes.best_shift)."""
    import librosa
    y, sr = sf.read(f'{D}/wav/{k}.wav', always_2d=True); y = resample_poly(y.mean(1), 16000, sr)
    env = librosa.onset.onset_strength(y=y, sr=16000, hop_length=160); env = env / (env.max() + 1e-9)
    ref = ev.midi_notes(f'{D}/midi_ref/{k}.mid'); on = np.array([a for a, b, p in ref])
    best = (-1, 0.0)
    for d in np.arange(-1.5, 1.5001, 0.01):
        idx = np.round((on - d) * 100).astype(int); ok = (idx >= 3) & (idx < len(env) - 3)
        if ok.sum() < len(on) * 0.6: continue
        sc = np.mean([env[i - 3:i + 4].max() for i in idx[ok]]) * ok.mean()
        if sc > best[0]: best = (sc, float(d))
    return best[1]
OUTD = '/mnt/data/Auralize/ext/notes-bench'


def grid_scores(ref, step, est):
    rs = [(int(round(s / step)), p) for s, e, p in ref]
    best = None
    for o in (-24, -12, 0, 12, 24):
        es = [(e['s0'], int(round(e['midi'])) + o) for e in est]
        R = {}
        for s, p in rs: R.setdefault(s, p)
        on = sum(1 for s, _ in es if s in R)
        exact = sum(1 for s, p in es if R.get(s) == p)
        used, near = set(), 0
        for s, p in es:
            for d in (0, -1, 1):
                if (s + d) in R and (s + d) not in used and R[s + d] == p:
                    used.add(s + d); near += 1; break
        seq = 1 - ev.lev([p for _, p in rs], [p for _, p in es]) / max(1, len(rs))
        f = lambda m: 2 * m / max(1, len(rs) + len(es))
        r = dict(step_F=f(on), stepP_F=f(exact), near_F=f(near), seq=seq, oct=o)
        if best is None or r['stepP_F'] > best['stepP_F']: best = r
    return best


def one(k):
    import replicate_lines as R
    y, sr = sf.read(f'{D}/wav/{k}.wav', always_2d=True); y = y.mean(1)
    x = resample_poly(y, 48000, sr) if sr != 48000 else y
    ref = ev.midi_notes(f'{D}/midi_ref/{k}.mid')
    pm = pretty_midi.PrettyMIDI(f'{D}/midi_ref/{k}.mid'); bpm = float(pm.get_tempo_changes()[1][0])
    xo = None
    if os.environ.get('SOME_JSON'):  # hybrid: the SOME model's onsets as confirmed re-articulations
        xo = [a_ for a_, b_, m_ in json.load(open(os.environ['SOME_JSON']))[f'{D}/wav/{k}.wav']]
    t0 = time.perf_counter()
    segs = json.load(open(os.environ['SEG_JSON']))[f'{D}/wav/{k}.wav'] if os.environ.get('SEG_JSON') else False
    kind, evs, vf = R.line_events(x, 48000, None, None, 0.0, extra_onsets=xo, segments=segs)
    tf = time.perf_counter() - t0
    est = [(e['t0'], e['t1'], int(round(e['midi']))) for e in evs if e.get('midi') is not None]
    fr = ev.evaluate_clip(ref, est)
    out = dict(key=k, bpm=bpm, COn=fr['COn'][2], COnP_oi=fr['COnP_oi'][2], shift=fr['shift'], n_ref=len(ref), n_est_free=len(est), t_free=tf)
    offs = json.load(open(OFF)) if os.path.exists(OFF) else {}
    d = offs.get(k, fr['shift'])
    step = 60 / bpm / 4; barlen = 16 * step; bars = int(math.ceil((ref[-1][1] + 1e-3) / barlen))
    a = int(round((-d - 0.03) * 48000))
    xw = np.concatenate([np.zeros(-a), x])[:] if a < 0 else x[a:]
    xw = xw[:int((bars * barlen + 0.38) * 48000)]
    t0 = time.perf_counter()
    kind, evg, vf = R.line_events(xw, 48000, bpm, bars, 0.03, extra_onsets=[o - a / 48000 for o in xo] if xo else None,
                                  segments=[[a_ - a / 48000, b_ - a / 48000, m_] for a_, b_, m_ in segs] if segs else False)
    out['t_grid'] = time.perf_counter() - t0
    out.update(grid_scores(ref, step, [e for e in evg if e.get('midi') is not None]))
    out['n_est_grid'] = len(evg)
    return out


if __name__ == '__main__':
    name = sys.argv[1]
    keys = [l.strip() for l in open(f'{D}/keys.txt')]
    if not os.path.exists(OFF) and SET == 'test_subset' and name != 'baseline':
        sys.exit('run the baseline first (it fixes grid_offsets.json)')
    with Pool(int(os.environ.get('PROCS', 6))) as P:
        if not os.path.exists(OFF) and SET != 'test_subset':
            json.dump(dict(zip(keys, P.map(neutral_offset, keys))), open(OFF, 'w'), indent=0)
        rows = P.map(one, keys)
    if not os.path.exists(OFF):
        json.dump({r['key']: r['shift'] for r in rows}, open(OFF, 'w'), indent=0)
    m = lambda f: round(float(np.mean([r[f] for r in rows])), 3)
    s = dict(variant=name, set=SET, env={k: v for k, v in os.environ.items() if k in ('SEG_JSON', 'SEG_PITCH', 'SEG_OCT', 'SOME_JSON', 'XO_MODE', 'XO_SNAP', 'PITCH', 'SWIFT_THR', 'ONSET_RISE', 'ONSET_GAP', 'MIN_NOTE', 'MERGE', 'MERGE_DIP', 'MIDPITCH', 'GRIDSEG')},
             COn=m('COn'), COnP_oi=m('COnP_oi'), step_F=m('step_F'), stepP_F=m('stepP_F'), near_F=m('near_F'), seq=m('seq'),
             t_free=m('t_free'), t_grid=m('t_grid'))
    print(json.dumps(s))
    os.makedirs(OUTD, exist_ok=True)
    json.dump(dict(summary=s, rows=rows), open(f'{OUTD}/grid_{SET}_{name}.json', 'w'), default=float)
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'grid_results.jsonl'), 'a') as fh: fh.write(json.dumps(s) + '\n')
