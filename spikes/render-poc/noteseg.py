"""D16: Auralize's own note segmenter, the licence-clean replacement for SOME's note boundaries (ONNX, CPU).

Trained on synthetic hums / sung lines and N20EMv2 isolated vocals (CC BY-SA 4.0); code in spikes/noteseg. The
features and the decoding below are copies of spikes/noteseg/features.py: the model was trained on exactly these, so
keep them identical. Returns note boundaries like some_segments: [[t0, t1, nan], ...] in s from the start of xw (the
pitch comes from our own f0 track in line_events).
"""
import os
import numpy as np

SR, HOP, BINS, BPO, FMIN = 16000, 160, 168, 24, 46.25
HOME = os.environ.get('AURALIZE_HOME') or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))   # this folder is <AURALIZE_HOME>/ext/render-poc
MODEL = os.environ.get('NOTESEG_ONNX', os.path.join(HOME, 'models/noteseg/noteseg.onnx'))
_SESS = {}


def cqt_feats(y):
    import librosa
    C = np.abs(librosa.cqt(np.asarray(y, np.float32), sr=SR, hop_length=HOP, fmin=FMIN, n_bins=BINS, bins_per_octave=BPO))
    L = np.log(C + 1e-6)
    return (np.clip(L - L.max(), -14, 0).astype(np.float32) / 7 + 1).T   # (frames, bins), ~[-1, 1], per-clip normalised


def decode(act, on, thr_on=0.5, thr_act=0.5, min_gap=5, min_len=6):
    """Frame probabilities -> note segments [(f0, f1)] in frames: onset peaks inside active regions start notes;
    a note ends where activity drops or the next onset starts."""
    n = len(act); peaks = []
    for i in range(1, n - 1):
        if on[i] >= thr_on and on[i] >= on[i - 1] and on[i] > on[i + 1] and (not peaks or i - peaks[-1] >= min_gap): peaks.append(i)
    active = act >= thr_act
    i = 0
    while i < n:   # an active region with no onset peak still makes a note (soft entries)
        if active[i]:
            j = i
            while j < n and active[j]: j += 1
            if not any(i - 2 <= p < j for p in peaks): peaks.append(i)
            i = j
        else: i += 1
    peaks.sort(); segs = []
    for k, p in enumerate(peaks):
        end = peaks[k + 1] if k + 1 < len(peaks) else n
        q = p
        while q < end and (active[q] or q < p + 3): q += 1
        if q - p >= min_len: segs.append((p, q))
    return segs


def available(path=None):
    return os.path.exists(path or MODEL)


def probs(y16, path=None):
    """Per-frame (active, onset, offset) probabilities for 16 kHz audio."""
    import onnxruntime as ort
    path = path or MODEL
    if path not in _SESS:
        so = ort.SessionOptions(); so.intra_op_num_threads = int(os.environ.get('NOTESEG_THREADS', 2))
        _SESS[path] = ort.InferenceSession(path, so, providers=['CPUExecutionProvider'])
    X = cqt_feats(y16)
    return 1 / (1 + np.exp(-_SESS[path].run(None, {'x': X[None]})[0][0]))


def segments(xw, sr=48000, path=None):
    """Note boundaries [[t0, t1, nan]] (s from the start of xw), or None without the model."""
    if not available(path): return None
    from scipy.signal import resample_poly
    pad = 0.3   # as for SOME: a little silence in front, so a note right at the start has an onset
    y = np.concatenate([np.zeros(int(pad * sr)), np.asarray(xw, float)])
    y16 = resample_poly(y, SR, sr) if sr != SR else y
    p = probs(y16, path)
    # thresholds tuned on the HumTrans tuning set (spikes/noteseg/sweep.py): onset 0.4, activity 0.5
    segs = decode(p[:, 0], p[:, 1], thr_on=float(os.environ.get('NOTESEG_ON', 0.4)), thr_act=float(os.environ.get('NOTESEG_ACT', 0.5)))
    fr = HOP / SR
    return [[max(0.0, a * fr - pad), b * fr - pad, float('nan')] for a, b in segs if b * fr - pad > 0.02]
