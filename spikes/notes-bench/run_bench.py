import os, sys, time, json, glob, warnings
warnings.filterwarnings('ignore')
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import evalnotes as ev

D = '/mnt/data/Auralize/datasets/humtrans/test_subset'
keys = [l.strip() for l in open(f'{D}/keys.txt')]

def mono_filter(notes):
    """Keep a monophonic line: sort by onset; when notes overlap, keep the one with larger amplitude*duration."""
    notes = sorted(notes, key=lambda n: n[0])
    out = []
    for n in notes:
        if out and n[0] < out[-1][1] - 0.02:
            prev = out[-1]
            if n[3] * (n[1] - n[0]) > prev[3] * (prev[1] - prev[0]):
                out[-1] = n
            continue
        out.append(n)
    return out

def run_basic_pitch(path, model):
    from basic_pitch.inference import predict
    _, _, note_events = predict(path, model)  # defaults: onset .5, frame .3, min 127.7 ms, melodia_trick True
    # note_events: (start, end, pitch, amplitude, pitch_bends)
    return [(float(s), float(e), int(p), float(a)) for s, e, p, a, *_ in note_events]

def run_essentia(path):
    import essentia.standard as es
    sr, hop, frame = 44100, 256, 2048
    audio = es.MonoLoader(filename=path, sampleRate=sr)()
    pyin = es.PitchYinProbabilistic(frameSize=frame, hopSize=hop, sampleRate=sr, outputUnvoiced='zero')
    f0, vprob = pyin(audio)
    f0 = np.where(f0 > 0, f0, 0).astype(np.float32)
    seg = es.PitchContourSegmentation(hopSize=hop, sampleRate=sr)  # defaults minDuration .1, pitchDistanceThreshold 60, rmsThreshold -2
    onset, dur, mp = seg(f0, audio)
    return [(float(o), float(o + d), int(round(m)), 1.0) for o, d, m in zip(onset, dur, mp)]

def main(which):
    rows = []; t_audio = 0.0; t_proc = 0.0
    model = None
    if which.startswith('bp'):
        from basic_pitch.inference import Model
        from basic_pitch import ICASSP_2022_MODEL_PATH
        model = Model(ICASSP_2022_MODEL_PATH)
    per = {}
    for k in keys:
        wav = f'{D}/wav/{k}.wav'; ref = ev.midi_notes(f'{D}/midi_ref/{k}.mid')
        import soundfile as sf
        t_audio += sf.info(wav).duration
        t0 = time.perf_counter()
        if which == 'bp_raw':
            est = run_basic_pitch(wav, model)
        elif which == 'bp_mono':
            est = mono_filter(run_basic_pitch(wav, model))
        elif which == 'essentia':
            est = run_essentia(wav)
        t_proc += time.perf_counter() - t0
        est3 = [(s, e, p) for s, e, p, *_ in est]
        r = ev.evaluate_clip(ref, est3); r['key'] = k
        rows.append(r)
    s = ev.summarize(rows)
    s['RTF(proc/audio)'] = round(t_proc / t_audio, 4)
    s['clips'] = len(rows)
    # gender split for COnP (octave aware) and COnP_oi
    for g in 'FM':
        sub = [r for r in rows if r['key'].startswith(g)]
        s[f'COnP_F_{g}'] = round(float(np.mean([r['COnP'][2] for r in sub])), 3)
        s[f'COnP_oi_F_{g}'] = round(float(np.mean([r['COnP_oi'][2] for r in sub])), 3)
    print(which, json.dumps(s))
    json.dump({'summary': s, 'rows': rows}, open(f'/mnt/data/Auralize/ext/notes-bench/results_{which}.json', 'w'), default=float)

if __name__ == '__main__':
    main(sys.argv[1])
