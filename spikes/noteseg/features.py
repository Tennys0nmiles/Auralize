"""Features and frame targets for the note segmenter. 16 kHz audio, 10 ms frames (hop 160); a log-CQT, 24 bins per
octave over 7 octaves from F#1 (46 Hz) to ~5.9 kHz (168 bins), normalised per clip. Shared by training and the Lab."""
import numpy as np

SR, HOP, BINS, BPO, FMIN = 16000, 160, 168, 24, 46.25


def cqt_feats(y):
    import librosa
    C = np.abs(librosa.cqt(np.asarray(y, np.float32), sr=SR, hop_length=HOP, fmin=FMIN, n_bins=BINS, bins_per_octave=BPO))
    L = np.log(C + 1e-6)
    return (np.clip(L - L.max(), -14, 0).astype(np.float32) / 7 + 1).T   # (frames, bins), ~[-1, 1], per-clip normalised


def targets(notes, n_frames):
    """notes: [[on s, off s, midi]] -> (active, onset, offset) frame targets; onset/offset soft over +-1 frame."""
    act = np.zeros(n_frames, np.float32); on = np.zeros(n_frames, np.float32); off = np.zeros(n_frames, np.float32)
    for a, b, m in notes:
        ia, ib = int(round(a * SR / HOP)), int(round(b * SR / HOP))
        if ib <= 0 or ia >= n_frames: continue
        act[max(0, ia):min(n_frames, ib)] = 1
        for k, w in ((0, 1.0), (-1, 0.5), (1, 0.5)):
            if 0 <= ia + k < n_frames: on[ia + k] = max(on[ia + k], w)
            if 0 <= ib + k < n_frames: off[ib + k] = max(off[ib + k], w)
    return act, on, off


def decode(act, on, thr_on=0.5, thr_act=0.5, min_gap=5, min_len=6):
    """Frame probabilities -> note segments [(f0, f1)] in frames: onset peaks inside active regions start notes;
    a note ends where activity drops or the next onset starts."""
    n = len(act); peaks = []
    for i in range(1, n - 1):
        if on[i] >= thr_on and on[i] >= on[i - 1] and on[i] > on[i + 1] and (not peaks or i - peaks[-1] >= min_gap): peaks.append(i)
    active = act >= thr_act
    # an active region with no onset peak still makes a note (soft entries)
    i = 0
    while i < n:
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
