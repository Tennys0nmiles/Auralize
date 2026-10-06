"""Held-out check of the line transcription (free timing) on Molina et al. 2014 (ATIC singing DB: 38 recordings of
children and adults singing, ground truth = the notes as sung, float pitch). Protocol: mir_eval with 50 ms onsets,
50 cents pitch, offsets 20 % / 50 ms (COnPOff), no time shift (the annotations are aligned to the audio). Our pitch is
the spelled integer note plus the singer's estimated tuning offset (what we would say was sung). Also scores the
three published systems' transcriptions shipped with the dataset. Usage: [ENV=..] python eval_molina.py <name>"""
import glob, json, os, sys, warnings
warnings.filterwarnings('ignore')
import numpy as np, soundfile as sf, mir_eval
from scipy.signal import resample_poly
from multiprocessing import Pool
sys.path.insert(0, '/mnt/data/Auralize/ext/render-poc')
D = '/mnt/data/Auralize/datasets/molina2014/ATIC_DataBase_Singing'


def load(f):
    a = np.loadtxt(f, ndmin=2)
    return a[:, :2], 440 * 2 ** ((a[:, 2] - 69) / 12)


def scores(ref, est):
    ri, rp = ref; ei, ep = est
    if len(ei) == 0: return dict(COn=0, COnP=0, COnPOff=0)
    on = mir_eval.transcription.onset_precision_recall_f1(ri, ei, onset_tolerance=0.05)[2]
    p = mir_eval.transcription.precision_recall_f1_overlap(ri, rp, ei, ep, onset_tolerance=0.05, pitch_tolerance=50, offset_ratio=None)[2]
    po = mir_eval.transcription.precision_recall_f1_overlap(ri, rp, ei, ep, onset_tolerance=0.05, pitch_tolerance=50, offset_ratio=0.2)[2]
    return dict(COn=on, COnP=p, COnPOff=po)


def one(name):
    import replicate_lines as R
    y, sr = sf.read(f'{D}/Audios/{name}.wav', always_2d=True); x = resample_poly(y.mean(1), 48000, sr)
    xo = [a for a, b, m in json.load(open(os.environ['SOME_JSON']))[f'{D}/Audios/{name}.wav']] if os.environ.get('SOME_JSON') else None
    segs = json.load(open(os.environ['SEG_JSON']))[f'{D}/Audios/{name}.wav'] if os.environ.get('SEG_JSON') else False
    _, evs, _ = R.line_events(x, 48000, None, None, 0.0, extra_onsets=xo, segments=segs)
    evs = [e for e in evs if e.get('midi') is not None]
    est = (np.array([[e['t0'], max(e['t1'], e['t0'] + 0.01)] for e in evs]).reshape(-1, 2),
           np.array([440 * 2 ** ((e['midi'] + e.get('tune', 0.0) - 69) / 12) for e in evs]))
    ref = load(f'{D}/Groundtruth_And_SotaTranscriptions/{name}.GroundTruth.txt')
    out = dict(name=name, ours=scores(ref, est), n_ref=len(ref[0]), n_est=len(evs))
    for sysn in ('ryynanen', 'melotranscript', 'smstools'):
        out[sysn] = scores(ref, load(f'{D}/Groundtruth_And_SotaTranscriptions/{name}.{sysn}.not'))
    return out


if __name__ == '__main__':
    names = sorted(os.path.basename(f)[:-4] for f in glob.glob(f'{D}/Audios/*.wav'))
    with Pool(int(os.environ.get("PROCS", 6))) as P: rows = P.map(one, names)
    summ = {'variant': sys.argv[1]}
    for k in ('ours', 'ryynanen', 'melotranscript', 'smstools'):
        summ[k] = {m: round(float(np.mean([r[k][m] for r in rows])), 3) for m in ('COn', 'COnP', 'COnPOff')}
    summ['n_est/n_ref'] = round(sum(r['n_est'] for r in rows) / sum(r['n_ref'] for r in rows), 2)
    print(json.dumps(summ))
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'molina_results.jsonl'), 'a') as fh: fh.write(json.dumps(summ) + '\n')
