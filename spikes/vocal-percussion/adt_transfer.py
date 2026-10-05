"""Does a real-drum ADT model (ADTOF Frame_RNN, PyTorch port; weights CC BY-NC-SA 4.0 -> evaluation only)
transfer to amateur vocal percussion? Evaluated on AVP improvisations (Personal + Fixed).
Per-class onset F-measure at +-50 ms: kick<-BD(35), snare<-SD(38), hihat(hhc+hho)<-HH(42).
"""
import sys, json, itertools
import numpy as np, torch, mir_eval
sys.path.insert(0, '/mnt/data/Auralize/ext/ADTOF-pytorch/src')
sys.path.insert(0, '/tmp/claude-1000/-home-xesun/d2758244-e0ff-456e-ba41-7a66612c89cc/scratchpad/exp')
from adtof_pytorch import create_frame_rnn_model, calculate_n_bins, load_audio_for_model, load_pytorch_weights
from adtof_pytorch.post_processing import NotePeakPickingProcessor, FRAME_RNN_THRESHOLDS, LABELS_5
from avp_common import participants, ROOT, load_file

torch.set_num_threads(4)
model = create_frame_rnn_model(n_bins=calculate_n_bins())
model = load_pytorch_weights(model, '/mnt/data/Auralize/ext/ADTOF-pytorch/data/adtof_frame_rnn_pytorch_weights.pth')
model.eval()

GT = {'kick': ['kd'], 'snare': ['sd'], 'hihat': ['hhc', 'hho']}
ADT_IDX = {35: 0, 38: 1, 47: 2, 42: 3, 49: 4}
MAP = {'kick': 35, 'snare': 38, 'hihat': 42}


def peaks(act, thr):
    pp = NotePeakPickingProcessor(threshold=thr, pre_avg=0.1, post_avg=0.01, pre_max=0.02, post_max=0.01, combine=0.02, fps=100)
    return np.array([t for t, _ in pp.process(act)])


acts = []
for sub in ['Personal', 'Fixed']:
    for p in participants(sub):
        path = f'{ROOT}/{sub}/Participant_{p}/P{p}_Improvisation_{sub}.wav'
        x = load_audio_for_model(path)
        with torch.no_grad():
            a = model(x)[0].numpy()  # (T, 5)
        _, _, on, lab = load_file(sub, p, 'Improvisation')
        acts.append((sub, p, a, on, np.array(lab)))
        print(sub, p, a.shape, float(a.max(0).mean()), flush=True)

res = {}
# 1) default thresholds, fixed mapping
for scale_name, scales in [('default', [1.0]), ('sweep', [0.05, 0.1, 0.2, 0.35, 0.5, 0.75, 1.0])]:
    for cls, gl in GT.items():
        best = None
        for s in scales:
            Fs = []; Ps = []; Rs = []
            for sub, p, a, on, lab in acts:
                ref = on[np.isin(lab, gl)]
                thr = FRAME_RNN_THRESHOLDS[ADT_IDX[MAP[cls]]] * s
                est = peaks(a[:, ADT_IDX[MAP[cls]]], thr)
                if len(ref) == 0:
                    continue
                F, P, R = mir_eval.onset.f_measure(ref, est, window=0.05)
                Fs.append(F); Ps.append(P); Rs.append(R)
            cand = (float(np.mean(Fs)), float(np.mean(Ps)), float(np.mean(Rs)), s)
            if best is None or cand[0] > best[0]:
                best = cand
        res[f'{scale_name}_{cls}'] = dict(F=best[0], P=best[1], R=best[2], thr_scale=best[3])
# 2) any-class onset detection (union of all 5 ADT outputs) vs all GT onsets
for s in [0.1, 0.2, 0.35, 0.5, 1.0]:
    Fs = []
    for sub, p, a, on, lab in acts:
        est = np.sort(np.concatenate([peaks(a[:, i], FRAME_RNN_THRESHOLDS[i] * s) for i in range(5)]))
        # merge near-duplicates within 30 ms
        if len(est):
            keep = [est[0]]
            for t in est[1:]:
                if t - keep[-1] > 0.03: keep.append(t)
            est = np.array(keep)
        Fs.append(mir_eval.onset.f_measure(on, est, window=0.05)[0])
    res[f'any_onset_scale{s}'] = float(np.mean(Fs))
# 3) per-file oracle: best ADT channel for each vocal class (upper bound of a consistent re-mapping)
orc = {c: [] for c in GT}
for sub, p, a, on, lab in acts:
    for cls, gl in GT.items():
        ref = on[np.isin(lab, gl)]
        if len(ref) == 0: continue
        best = 0
        for i in range(5):
            for s in [0.1, 0.2, 0.35, 0.5, 1.0]:
                best = max(best, mir_eval.onset.f_measure(ref, peaks(a[:, i], FRAME_RNN_THRESHOLDS[i] * s), window=0.05)[0])
        orc[cls].append(best)
res['oracle_channel_per_file'] = {c: float(np.mean(v)) for c, v in orc.items()}
print(json.dumps(res, indent=1))
json.dump(res, open('/tmp/claude-1000/-home-xesun/d2758244-e0ff-456e-ba41-7a66612c89cc/scratchpad/exp/adt_results.json', 'w'), indent=1)
