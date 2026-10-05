"""Note-level evaluation helpers (mir_eval based) for the HumTrans subset.
Protocols:
  official : HumTrans script logic (onset 50 ms, no offsets, exact integer MIDI pitch, octave-invariant, est trimmed to ref span)
  shifted  : per-clip global time shift d in [-1.5,1.5] s (10 ms grid) chosen to maximise pitch-agnostic onset F1,
             then mir_eval defaults: COn (onset only), COnP (onset+pitch 50 cents), COnPOff (+offset 20%/50 ms),
             octave-aware and octave-invariant (best global octave shift) variants, plus 100 ms onset tolerance.
  seq      : timing-free note-sequence accuracy = 1 - Levenshtein(ref_pitch_seq, est_pitch_seq)/len(ref) (octave-aware),
             and interval-sequence accuracy (pitch-difference sequence, transposition-invariant).
"""
import numpy as np, mir_eval, pretty_midi

def midi_notes(path):
    pm = pretty_midi.PrettyMIDI(path)
    ns = sorted([(n.start, n.end, n.pitch) for i in pm.instruments if not i.is_drum for n in i.notes])
    return ns

def to_arrays(ns, shift=0.0, transpose=0, base=2.0):
    if not ns:
        return np.zeros((0, 2)), np.zeros(0)
    iv = np.array([[s + shift + base, max(e, s + 1e-3) + shift + base] for s, e, p in ns], dtype=float)
    hz = 440.0 * 2 ** ((np.array([p for _, _, p in ns], dtype=float) + transpose - 69) / 12)
    return iv, hz

def prf(ref, est, shift=0.0, transpose=0, onset_tol=0.05, offset_ratio=0.2, pitch_tol=50.0, pitch=True):
    ri, rp = to_arrays(ref)
    ei, ep = to_arrays(est, shift, transpose)
    if len(ei) == 0 or len(ri) == 0:
        return 0.0, 0.0, 0.0
    if not pitch:
        p, r, f = mir_eval.transcription.onset_precision_recall_f1(ri, ei, onset_tolerance=onset_tol)
        return p, r, f
    p, r, f, _ = mir_eval.transcription.precision_recall_f1_overlap(
        ri, rp, ei, ep, onset_tolerance=onset_tol, pitch_tolerance=pitch_tol, offset_ratio=offset_ratio)
    return p, r, f

def official(ref, est):
    if not ref:
        return 0.0, 0.0, 0.0
    s0, s1 = ref[0][0], ref[-1][1]
    est = [n for n in est if s0 <= n[0] <= s1]
    best = (0.0, 0.0, 0.0)
    for o in range(-16, 17):
        ri, rp = to_arrays(ref, 0.0, 12 * o)
        ei, ep = to_arrays(est)
        if len(ei) == 0:
            continue
        p, r, f, _ = mir_eval.transcription.precision_recall_f1_overlap(
            ri, rp, ei, ep, onset_tolerance=0.05, pitch_tolerance=1.0, offset_ratio=None)
        if f > best[2]:
            best = (p, r, f)
    return best

def best_shift(ref, est, lo=-1.5, hi=1.5, step=0.01):
    best, bs = -1, 0.0
    for d in np.arange(lo, hi + 1e-9, step):
        f = prf(ref, est, shift=d, pitch=False)[2]
        if f > best + 1e-9:
            best, bs = f, float(d)
    return bs

def best_octave(ref, est, shift):
    best, bo = -1, 0
    for o in (-24, -12, 0, 12, 24):
        f = prf(ref, est, shift=shift, transpose=o, offset_ratio=None)[2]
        if f > best + 1e-9:
            best, bo = f, o
    return bo

def lev(a, b):
    n, m = len(a), len(b)
    d = np.zeros((n + 1, m + 1), dtype=int); d[:, 0] = np.arange(n + 1); d[0, :] = np.arange(m + 1)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i, j] = min(d[i - 1, j] + 1, d[i, j - 1] + 1, d[i - 1, j - 1] + (a[i - 1] != b[j - 1]))
    return d[n, m]

def seq_scores(ref, est):
    rp = [p for _, _, p in ref]; ep = [int(round(p)) for _, _, p in est]
    acc = 1 - lev(rp, ep) / max(1, len(rp))
    ri = list(np.diff(rp)); ei = list(np.diff(ep)) if len(ep) > 1 else []
    iacc = 1 - lev(ri, ei) / max(1, len(ri))
    return acc, iacc

def evaluate_clip(ref, est):
    out = {}
    out['official'] = official(ref, est)
    d = best_shift(ref, est)
    out['shift'] = d
    out['COn'] = prf(ref, est, d, pitch=False)
    out['COnP'] = prf(ref, est, d, offset_ratio=None)
    out['COnPOff'] = prf(ref, est, d)
    o = best_octave(ref, est, d)
    out['oct'] = o
    out['COnP_oi'] = prf(ref, est, d, transpose=o, offset_ratio=None)
    out['COn_100'] = prf(ref, est, d, onset_tol=0.1, pitch=False)
    out['COnP_100'] = prf(ref, est, d, onset_tol=0.1, offset_ratio=None)
    out['seq_acc'], out['int_acc'] = seq_scores(ref, est)
    out['n_ref'], out['n_est'] = len(ref), len(est)
    return out

def summarize(rows):
    keys = ['official', 'COn', 'COnP', 'COnPOff', 'COnP_oi', 'COn_100', 'COnP_100']
    s = {}
    for k in keys:
        arr = np.array([r[k] for r in rows])
        s[k] = tuple(np.round(arr.mean(axis=0), 3))  # mean P, R, F over clips
    s['seq_acc'] = round(float(np.mean([r['seq_acc'] for r in rows])), 3)
    s['int_acc'] = round(float(np.mean([r['int_acc'] for r in rows])), 3)
    s['median_|shift|_ms'] = round(1000 * float(np.median([abs(r['shift']) for r in rows])), 0)
    s['octave_fix_needed_clips'] = int(sum(1 for r in rows if r['oct'] != 0))
    s['n_est/n_ref'] = round(sum(r['n_est'] for r in rows) / max(1, sum(r['n_ref'] for r in rows)), 2)
    return s
