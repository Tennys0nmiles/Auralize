"""Replicate for real takes: single sounds AND 1-8 bar lines from the recorder (DECISIONS L8, L16).

Per take (recorder session dir + meta.json):
  1. window: drop the 1-bar count-in using the click times, shifted by the device latency (from the session's
     ta/ma calibration; latency is a device property, applied in both conditions); free takes: from first onset.
  2. analysis over the whole line: notes (pitched; plateau segmentation, re-articulation dips) or hits (unpitched),
     quantised to a 16th grid at the take's BPM.
  3. fit the synth patch on a short EXCERPT around a typical note (1-3 notes, <= 2.5 s), with the excerpt's notes,
     using step_b's search (lockstep CMA-ES + restarts, LM, simplification) and 3 diverse options.
  4. write bar-based Strudel (1 cycle = 1 bar, setcps(bpm/60/4)) for the whole line with each option's patch,
     render it once at 48 kHz and score it against the whole line.
  Conditions: profile=None (default) and profile=<user profile.json> (person-relative brightness/noisiness).
Usage: OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python replicate_lines.py <session dir> <out dir> [--profile profile.json] [--only imit_01]
"""
import argparse, json, os, re, time
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
import fastfit as F
import synthtpl as T
import step_b as B
import hints as H

NAMES = ['c', 'c#', 'd', 'd#', 'e', 'f', 'f#', 'g', 'g#', 'a', 'a#', 'b']


def note_name(m):
    m = int(round(m)); return f'{NAMES[m % 12]}{m // 12 - 1}'


def load48(path):
    y, sr = sf.read(path, always_2d=True); y = y.mean(1)
    return resample_poly(y, 48000, sr) if sr != 48000 else y


def take_window(x, meta_p, latency_s):
    """Return (audio window, bpm, bars, t0) with the count-in removed; free takes start at the first onset."""
    sr = 48000
    clicks = meta_p.get('clickTimes'); bpm = meta_p.get('bpm'); bars = meta_p.get('bars')
    if clicks and bars:
        beat = 60 / bpm
        t0 = clicks[4] + latency_s
        t1 = t0 + bars * 4 * beat
        a, b = int(max(0, t0 - 0.03) * sr), int(min(len(x) / sr, t1 + 0.35) * sr)
        return x[a:b], bpm, bars, max(0, t0 - 0.03)
    # free take: from the first frame above -30 dB re peak
    e = np.array([np.mean(x[i:i + 960] ** 2) for i in range(0, len(x) - 960, 240)]) + 1e-12
    db = 10 * np.log10(e / e.max()); i0 = int(np.argmax(db > -30))
    a = max(0, i0 * 240 - 480)
    return x[a:], None, None, a / sr


_SWIFT = None
# pitch ceiling for voice analysis: whistles go above 1 kHz (owner's whistle take was pinned at the old 1000 Hz cap)
PITCH_FMAX = float(os.environ.get('PITCH_FMAX', 2100))
_SOME = None


def some_segments(xw, sr=48000):
    """Note boundaries from SOME (openvpi, MIT code; a pretrained singing-transcription model), run as a persistent
    worker in its own venv (some_worker.py; set up with apps/lab/setup_some.sh). Returns [[t0, t1, midi], ...] in s from
    the start of xw, or None if SOME is not installed / disabled (USE_SOME=0).
    Benchmarks (session 4, notes-bench): with our pitch + spelling, Molina sung melodies COnP 0.46 -> 0.757, HumTrans
    held-out tempo-mode step+pitch F 0.699 -> 0.702 (tuning set 0.757 -> 0.775)."""
    global _SOME
    import subprocess, tempfile, json as _json, soundfile as _sf
    py = os.environ.get('SOME_PY', os.path.join(F.HOME, 'venv-some/bin/python'))
    if os.environ.get('USE_SOME', '1') != '1' or not os.path.exists(py):
        return None
    if _SOME is None or _SOME.poll() is not None:
        _SOME = subprocess.Popen([py, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'some_worker.py')], stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
        if 'ready' not in _SOME.stdout.readline():
            _SOME = None; return None
    fd, path = tempfile.mkstemp(suffix='.wav'); os.close(fd)
    try:
        pad = 0.3   # silence in front: a note starting right at the beginning was missed (owner's sing-back 022743)
        _sf.write(path, np.concatenate([np.zeros(int(pad * sr)), np.asarray(xw)]).astype(np.float32), sr)
        _SOME.stdin.write(_json.dumps({'wav': path}) + '\n'); _SOME.stdin.flush()
        notes = _json.loads(_SOME.stdout.readline()).get('notes')
        return [[max(0.0, a - pad), b - pad, m] for a, b, m in notes if b - pad > 0] if notes is not None else None
    except Exception:
        return None
    finally:
        os.unlink(path)


def note_segments(xw, sr=48000):
    """The default note boundaries for pitched lines: SOME, or Auralize's own model with SEG_MODEL=nn (D16, noteseg.py)."""
    if os.environ.get('SEG_MODEL', 'some') == 'nn':
        import noteseg
        return noteseg.segments(xw, sr)
    return some_segments(xw, sr)


_PYIN_MEMO = {}


def pyin_adaptive(y16, hop=256):
    """Memoised by the audio's bytes (a take's pitch is tracked several times: line, contour, sound units)."""
    import hashlib
    key = (hashlib.sha1(np.ascontiguousarray(y16, dtype=np.float64).tobytes()).hexdigest(), hop, PITCH_FMAX)
    if key not in _PYIN_MEMO:
        if len(_PYIN_MEMO) > 8: _PYIN_MEMO.pop(next(iter(_PYIN_MEMO)))
        _PYIN_MEMO[key] = _pyin_adaptive(y16, hop)
    f0, v = _PYIN_MEMO[key]
    return f0.copy(), v.copy()


def _pyin_adaptive(y16, hop=256):
    """pYIN up to ~1050 Hz; if a quarter of the voiced frames sit near that ceiling (a whistle), again up to
    PITCH_FMAX (2.1 kHz). A fixed 2.1 kHz ceiling made breath noise ("krrr") read as a high pitched note."""
    import librosa
    f0, v, _ = librosa.pyin(y16, fmin=60, fmax=1050, sr=16000, frame_length=1024, hop_length=hop)
    if np.any(v) and np.mean(f0[v] > 880) >= 0.25 and PITCH_FMAX > 1050:
        f0, v, _ = librosa.pyin(y16, fmin=60, fmax=PITCH_FMAX, sr=16000, frame_length=1024, hop_length=hop)
    return np.where(v, f0, np.nan), v


def swift_f0(y16, thr=0.5, fmin=60, fmax=None):
    """SwiftF0 on 16 kHz audio -> (f0 Hz with NaN where unvoiced, voiced mask) on a 256-sample (16 ms) hop."""
    global _SWIFT
    if _SWIFT is None:
        from swift_f0 import SwiftF0
        _SWIFT = SwiftF0()
    r = _SWIFT.detect(np.asarray(y16, np.float32), 16000, fmin, min(2093, fmax or PITCH_FMAX))
    f0 = np.asarray(r.pitch_hz, float); c = np.asarray(r.confidence, float)
    v = (c >= thr) & (f0 > 0)
    return np.where(v, f0, np.nan), v


def line_events(xw, sr, bpm, bars, offset, extra_onsets=None, segments=None):
    """Notes (pitched) or hits (unpitched) over the whole window, times in s from the grid start.
    Pitched takes: note boundaries from SOME when installed (segments=None), from the given segments, or from our own
    onset-first segmentation (segments=False, or SOME unavailable); pitch always from our f0 track, then spell().
    extra_onsets: note onsets from another detector (s from the start of xw; e.g. the SOME model), used as confirmed
    re-articulations: they always start a note and are never merged away."""
    from scipy.signal import resample_poly as rp
    y16 = rp(xw, 1, 3)
    pt = os.environ.get('PITCH', 'pyin')
    if pt == 'swift':  # SwiftF0 (MIT, ~400 kB ONNX): best voicing/pitch accuracy in the session-2 f0 benchmark, ~100x faster than pYIN
        f0, voiced = swift_f0(y16, float(os.environ.get('SWIFT_THR', 0.5)))
    elif pt == 'pyin':  # probabilistic YIN: fewer octave/pitch errors on hums
        f0, voiced = pyin_adaptive(y16)
    else:
        f0, voiced = F.yin_f0(y16, 16000, thresh=0.25)  # lenient: low breathy 'dum's still get a pitch
    st = T.octave_fix(12 * np.log2(np.where(voiced, f0, np.nan) / 440) + 69)
    t = np.arange(len(f0)) * 256 / 16000
    fl, lh = int(0.02 * sr), int(0.005 * sr)
    e = np.array([np.mean(xw[i:i + fl] ** 2) for i in range(0, max(1, len(xw) - fl), lh)]) + 1e-12
    ldb = 10 * np.log10(e / e.max()); env_t = np.arange(len(ldb)) * lh / sr + fl / (2 * sr)
    vfrac = float(np.mean(voiced[(ldb[np.minimum(len(ldb) - 1, (t * sr / lh).astype(int))] > -30)])) if len(voiced) else 0
    events = []
    if segments is None and vfrac > 0.35:  # default: SOME's note boundaries when available (segments=False forces onset-first)
        segments = note_segments(xw, sr)
    if segments and (vfrac > 0.35 or os.environ.get('SEG_ALWAYS') == '1'):
        # note boundaries from another transcriber (e.g. SOME, [[t0, t1, midi], ...] in s from the start of xw);
        # pitch from our own f0 track (median of the middle of each note), or the model's own pitch where unvoiced
        segments = sorted([list(q) for q in segments], key=lambda q: q[0])
        if os.environ.get('SEG_RESCUE', '1') == '1':
            # the model sometimes reports a soft held note as silence (owner's sing-back 022743: the first 1.3 s note was
            # missing): any stretch it leaves uncovered where we hear >= 0.15 s of loud pitched sound becomes a note
            lt = np.interp(t, env_t, ldb) if len(ldb) else np.full(len(t), -99.0)
            snd = voiced & (lt > -30)
            cov = np.zeros(len(t), bool)
            for a, b, _ in segments: cov |= (t >= a) & (t < b)
            free = snd & ~cov; added = []; i = 0
            while i < len(t):
                if free[i]:
                    j = i
                    while j + 1 < len(t) and (free[j + 1] or (j + 2 < len(t) and free[j + 2])): j += 1
                    if t[j] - t[i] >= 0.15: added.append([float(t[i]), float(t[j] + (t[1] - t[0])), float('nan')])
                    i = j + 1
                else: i += 1
            segments = sorted(segments + added, key=lambda q: q[0])
        if os.environ.get('SEG_SNAP', '0') == '1':   # off: HumTrans held-out step F 0.877 -> 0.849 (singers put the vowel on the beat)
            # the model marks where the pitch settles, ~50 ms after the sound starts (owner's sing-backs: A's onsets
            # +50 ms later than the loudness onsets, often rounding to the next 16th): move each start back to a
            # loudness onset up to SEG_SNAP_MS earlier (or 30 ms later); legato changes without an onset stay put
            lo_ = loud_onsets(ldb, lh / sr, rise=float(os.environ.get('SEG_SNAP_RISE', 6)), gap=0.05)
            win = float(os.environ.get('SEG_SNAP_MS', 120)) / 1000
            for k, q in enumerate(segments):
                cand = [o for o in lo_ if q[0] - win <= o <= q[0] + 0.03 and (k == 0 or o > segments[k - 1][0] + 0.05)]
                if cand:
                    q[0] = min(cand, key=lambda o: abs(o - q[0]))
                    if k and segments[k - 1][1] > q[0]: segments[k - 1][1] = q[0]
        for a, b, mm in segments:
            sel = (t >= a) & (t < b) & ~np.isnan(st)
            idx = np.where(sel)[0]
            if len(idx) >= 5: idx = idx[len(idx) // 5: len(idx) - len(idx) // 5]
            midi = float(np.median(st[idx])) if len(idx) >= 2 and (os.environ.get('SEG_PITCH', 'ours') == 'ours' or np.isnan(mm)) else float(mm)
            if np.isnan(midi): continue
            if os.environ.get('SEG_PITCH', 'ours') == 'ours' and len(idx) >= 2 and abs(midi - mm) > 6:  # our octave vs theirs: keep ours only if close
                midi = midi if os.environ.get('SEG_OCT', 'ours') == 'ours' else float(mm)
            events.append(dict(midi=midi, t0=a - offset, t1=b - offset, art='x'))
        kind = 'notes'
        if os.environ.get('SPELL', '1') == '1':
            spell(events)
        # a very short piece touching a neighbour on the same note is one note (consonant / onset split)
        # a short piece (< SEG_SCOOP s) leading straight into a longer note within ~1.5 st, with no re-articulation, is
        # the scoop into that note (owner's sing-backs: "47" for 1/16 sliding into a held 46)
        sc_ = float(os.environ.get('SEG_SCOOP', 0.2))
        if sc_ > 0 and len(events) > 1:
            out = []
            for k, e in enumerate(events):
                nx = events[k + 1] if k + 1 < len(events) else None
                dd = abs(e.get('midi_raw', e['midi']) - nx.get('midi_raw', nx['midi'])) if nx is not None else 99
                # up to 1.5 st, or up to 4 st for a very short piece (< 0.15 s): owner's 0.13 s G2 scooping into A#2
                if (nx is not None and e['t1'] - e['t0'] < sc_ and nx['t1'] - nx['t0'] > e['t1'] - e['t0'] and nx['t0'] - e['t1'] < 0.04
                        and (dd <= 1.5 or (dd <= float(os.environ.get('SEG_SCOOP_ST', 4)) and e['t1'] - e['t0'] < 0.15))):
                    i0, ib, i1 = (min(len(ldb), max(0, int((q + offset) * sr / lh))) for q in (e['t0'], nx['t0'], nx['t1']))
                    sa, sb, gp = ldb[i0:ib], ldb[ib:i1], ldb[max(i0, ib - 8):ib + 8]
                    if len(sa) and len(sb) and len(gp) and min(sa.max(), sb.max()) - gp.min() < 6:
                        nx['t0'] = e['t0']; continue
                out.append(e)
            events = out
        mn = float(os.environ.get('SEG_MIN', 0.18))
        if mn > 0 and events:
            out = [events[0]]
            for e in events[1:]:
                p_ = out[-1]
                if e['midi'] == p_['midi'] and e['t0'] - p_['t1'] < 0.03 and min(e['t1'] - e['t0'], p_['t1'] - p_['t0']) < mn:
                    p_['t1'] = e['t1']; continue
                out.append(e)
            events = out
        # the same note twice with no re-articulation between (no loudness dip >= SEG_DIP dB, default 6) is one held note: the model
        # sometimes splits a wavering held note into copies (owner, 2026-10-05); "da da" has a consonant dip and stays split
        dipdb = float(os.environ.get('SEG_DIP', 6))   # 6 dB (owner's wavering held note dipped ~3-5 dB; 'da' consonants dip > 10): HumTrans held-out seq 0.723 -> ~0.765, Molina COnP 0.756 -> ~0.71
        if dipdb > 0 and events:
            out = [events[0]]
            for e in events[1:]:
                p_ = out[-1]
                if e['midi'] == p_['midi'] and e['t0'] - p_['t1'] < 0.04:
                    i0, ib, i1 = (min(len(ldb), max(0, int((q + offset) * sr / lh))) for q in (p_['t0'], e['t0'], e['t1']))
                    sa, sb, gp = ldb[i0:ib], ldb[ib:i1], ldb[max(i0, ib - 8):ib + 8]
                    if len(sa) and len(sb) and len(gp) and min(sa.max(), sb.max()) - gp.min() < dipdb:
                        p_['t1'] = e['t1']; continue
                out.append(e)
            events = out
    elif vfrac > 0.35:
        # onset-first: every re-articulation (loudness rise) starts a note; pitch steps inside a sounding stretch
        # (plateau segmentation) also start one. Each note's pitch = median of its voiced frames.
        bounds = [(a, True) for a in loud_onsets(ldb, lh / sr, rise=float(os.environ.get('ONSET_RISE', 12)), gap=float(os.environ.get('ONSET_GAP', 0.1)))]
        for m, a, b in T.segment_notes(st, voiced, t, ldb, env_t, min_plateau=0.06):
            bounds.append((a, False))
        xo = sorted(extra_onsets or [])
        if xo and os.environ.get('XO_MODE', 'add') == 'replace':  # the other detector's onsets replace the loudness ones
            bounds = [(a, b) for a, b in bounds if not b]
        bounds += [(a, 'x') for a in xo]
        bounds = sorted(bounds, key=lambda q: q[0]); merged, art = [], []   # art: a re-articulation (True = loudness onset, 'x' = confirmed by extra_onsets), False = pitch change only
        for b0, isl in bounds:
            if not merged or b0 - merged[-1] > 0.06: merged.append(b0); art.append(isl)
            elif isl == 'x' or (isl and not art[-1]):
                if isl == 'x' and os.environ.get('XO_SNAP', '1') == '1': merged[-1] = b0   # trust the model's onset time
                art[-1] = isl
        sm = st.copy()
        for i, a in enumerate(merged):
            b = merged[i + 1] if i + 1 < len(merged) else len(xw) / sr
            # note end: where loudness falls 15 dB below this note's peak (or the next onset)
            ia, ib = int(a * sr / lh), max(int(a * sr / lh) + 1, int(b * sr / lh))
            seg = ldb[ia:ib]
            if not len(seg) or seg.max() < -30: continue
            below = np.where(seg < seg.max() - 15)[0]; below = below[below > int(np.argmax(seg))]
            end = a + (below[0] if len(below) else len(seg)) * lh / sr
            sel = (t >= a) & (t < end) & ~np.isnan(sm)
            # pitch from the middle of the note (skip a scoop into it and the fall-off at its end)
            npm = os.environ.get('NOTE_PITCH', 'mid')
            if os.environ.get('MIDPITCH', '1') == '1' and sel.sum() >= 5:
                idx = np.where(sel)[0]
                idx = idx[int(len(idx) * 0.3): int(np.ceil(len(idx) * 0.9))] if npm == 'late' else idx[len(idx) // 5: len(idx) - len(idx) // 5]
                sel = np.zeros_like(sel); sel[idx] = True
            # a sounding note without a usable pitch keeps the rhythm: it borrows the nearest voiced pitch
            midi = None
            if sel.sum() >= 2:
                v = sm[sel]
                if npm == 'stable' and len(v) >= 4:  # weight frames by pitch stability (glides/scoops count less)
                    d = np.abs(np.gradient(v)); w = 1 / (0.05 + d)
                    o = np.argsort(v); cw = np.cumsum(w[o]); midi = float(v[o][np.searchsorted(cw, cw[-1] / 2)])
                elif npm == 'hist' and len(v) >= 4:  # most-occupied 0.2-st bin, refined by the median around it
                    h, edges = np.histogram(v, bins=np.arange(v.min() - 0.1, v.max() + 0.3, 0.2))
                    h = np.convolve(h, [1, 2, 1], 'same'); c = edges[np.argmax(h)] + 0.1
                    midi = float(np.median(v[np.abs(v - c) < 0.5]))
                else:
                    midi = float(np.median(v))
            events.append(dict(midi=midi, t0=a - offset, t1=end - offset, art=art[i]))
        # scoops and fall-offs: a short stretch (< SCOOP_S, or 0.9 of a 16th in tempo mode) split off only by a pitch
        # change is part of its neighbour: into the next note when the next one starts without re-articulating
        # (an approach/scoop/overshoot), else into the previous one (a fall-off or passing pitch)
        if os.environ.get('SCOOP', '1') == '1':
            sc = float(os.environ.get('SCOOP_S', 0.15))
            if bpm: sc = min(sc, 0.9 * 60 / bpm / 4)
            res = []
            for k, e in enumerate(events):
                nx = events[k + 1] if k + 1 < len(events) else None
                if e['t1'] - e['t0'] < sc and nx is not None and not nx['art'] and nx['t0'] - e['t1'] < 0.04:
                    if os.environ.get('FWD_T0', 'move') == 'move': nx['t0'] = e['t0']
                    nx['art'] = e['art']
                    if nx['midi'] is None: nx['midi'] = e['midi']
                    continue
                res.append(e)
            events = []
            for e in res:
                if events and not e['art'] and e['t1'] - e['t0'] < sc and e['t0'] - events[-1]['t1'] < 0.04:
                    events[-1]['t1'] = e['t1']; continue
                events.append(e)
        # merge neighbours on the same pitch (< 0.5 st apart, touching) unless the voice re-articulates between
        # them (a loudness dip > MERGE_DIP dB below both): vibrato / loudness wobble must not split a note
        if os.environ.get('MERGE', '1') == '1':
            dipdb = float(os.environ.get('MERGE_DIP', 9)); out = []
            for e in events:
                if out and e.get('art') != 'x' and out[-1]['midi'] is not None and e['midi'] is not None and abs(out[-1]['midi'] - e['midi']) < 0.5 and e['t0'] - out[-1]['t1'] < 0.04:
                    i0, i1 = int((out[-1]['t0'] + offset) * sr / lh), int((e['t1'] + offset) * sr / lh)
                    ib = int((e['t0'] + offset) * sr / lh)
                    seg_a, seg_b = ldb[i0:ib], ldb[ib:i1]
                    gap = ldb[max(i0, ib - 6):ib + 6]
                    if len(seg_a) and len(seg_b) and len(gap) and min(seg_a.max(), seg_b.max()) - gap.min() < dipdb:
                        out[-1]['t1'] = e['t1']; continue
                out.append(e)
            events = out
        # notes shorter than MIN_NOTE s are folded into the previous note (scoops, consonant blips)
        mn = float(os.environ.get('MIN_NOTE', 0.12))
        if mn > 0:
            out = []
            for e in events:
                if out and e['t1'] - e['t0'] < mn and e['t0'] - out[-1]['t1'] < 0.04 and e.get('art') != 'x':
                    out[-1]['t1'] = e['t1']; continue
                out.append(e)
            events = out
            if os.environ.get('MIN_FWD', '1') == '1':  # a blip not touching the previous note leads into the next one
                out = []
                for k, e in enumerate(events):
                    nx = events[k + 1] if k + 1 < len(events) else None
                    if e['t1'] - e['t0'] < mn and nx is not None and nx['t0'] - e['t1'] < 0.04:
                        if os.environ.get('FWD_T0', 'move') == 'move': nx['t0'] = e['t0']
                        if nx['midi'] is None: nx['midi'] = e['midi']
                        continue
                    out.append(e)
                events = out
        voiced_m = [(e['t0'], e['midi']) for e in events if e['midi'] is not None]
        for e in events:
            if e['midi'] is None:
                e['midi'] = min(voiced_m, key=lambda q: abs(q[0] - e['t0']))[1] if voiced_m else float(np.nanmedian(st))
        kind = 'notes'
        if os.environ.get('SPELL', '1') == '1':
            spell(events)
    else:
        # hits: onsets of loudness rises (> 15 dB above the preceding dip)
        on, last = [], -1
        for k in range(2, len(ldb)):
            if ldb[k] > -25 and ldb[k] - ldb[max(0, k - 8):k].min() > 12 and (k - last) * lh / sr > 0.06:
                on.append(k * lh / sr); last = k
        for i, a in enumerate(on):
            b = on[i + 1] if i + 1 < len(on) else len(xw) / sr
            seg = ldb[int(a * sr / lh):int(b * sr / lh)]
            end = a + (np.argmax(seg < seg.max() - 25) if np.any(seg < seg.max() - 25) else len(seg)) * lh / sr
            events.append(dict(midi=None, t0=a - offset, t1=min(b, end) - offset))
        kind = 'hits'
    if kind == 'notes' and os.environ.get('SLIDES', '1') == '1':
        mark_slides(events, st, t, ldb, lh, sr, offset)
    if os.environ.get('TRILLS', '1') == '1':
        mark_trills(events, xw, sr, offset)
    # the end of a recording: a short lower note right after the last one is the voice falling off, not a note
    if kind == 'notes' and len(events) >= 2 and os.environ.get('FALLOFF', '1') == '1':
        a_, b_ = events[-2], events[-1]
        if (b_['t1'] - b_['t0'] < 0.2 and a_.get('midi') is not None and b_.get('midi') is not None and 0.5 <= a_['midi'] - b_['midi'] <= 5
                and b_['t0'] - a_['t1'] < 0.05):
            a_['t1'] = b_['t1']; events = events[:-1]
    if bpm:  # quantise to 16ths: Viterbi with a metrical prior + IOI consistency + phase search (rquant)
        events = grid_events(events, bpm, bars)
    return kind, events, vfrac


def mark_slides(events, st, t, ldb, lh, sr, offset):
    """Legato slides (owner, 2026-10-05: "should have been a legato slide, not discrete steps"): a change to another
    note with the voice sounding throughout (no voicing gap), no re-articulation (loudness dip < 6 dB) and a gradual
    pitch transition (>= 3 frames, ~48 ms, between the two pitches). Sets e['slide'] = glide time (s) on the second note."""
    hop = float(t[1] - t[0]) if len(t) > 1 else 0.016
    for a, b in zip(events, events[1:]):
        if a.get('midi') is None or b.get('midi') is None or a['midi'] == b['midi'] or b['t0'] - a['t1'] > 0.04: continue
        tb = b['t0'] + offset
        sel = (t >= tb - 0.15) & (t <= tb + 0.15); seg = st[sel]
        if len(seg) < 5 or np.isnan(seg).sum() > 2: continue
        lo_, hi_ = sorted([a.get('midi_raw', a['midi']), b.get('midi_raw', b['midi'])])
        step_st = abs(a['midi'] - b['midi'])   # the written interval (raw medians can sit closer than a semitone)
        mid = int(np.sum((seg > lo_ + 0.3) & (seg < hi_ - 0.3)))
        n_ = len(ldb)
        ia, ib, i1 = (min(n_, max(0, int(q * sr / lh))) for q in (a['t0'] + offset, tb, b['t1'] + offset))
        if not (ia < ib < i1): continue   # (a note can start before the window, e.g. during the count-in)
        dip = min(ldb[ia:ib].max(), ldb[ib:i1].max()) - ldb[max(ia, ib - 8):ib + 8].min()
        if dip > 6: continue
        if mid >= 3:
            b['slide'] = round(float(min(0.4, max(0.05, mid * hop))), 3)
        elif step_st <= 2 and min(a['t1'] - a['t0'], b['t1'] - b['t0']) < 0.25:
            # a quick run of small connected steps (a scoop through semitones): too fast to show frames in between
            b['slide'] = round(float(min(0.08, (b['t1'] - b['t0']) / 2)), 3)


def mark_trills(events, xw, sr, offset, lo=12.0, hi=45.0):
    """Fast flutter inside a note ("krrr" machine gun, rolled r, fast wobble; owner 2026-10-05): a strong peak at
    12-45 Hz in the note's loudness envelope (>= 4x the band median, >= 6 dB peak-to-peak), measured on a 5 ms
    envelope (the 20 ms one used for onsets halves a 30 Hz flutter). Sets e['trill'] = rate (Hz)."""
    fl, h = int(0.005 * sr), int(0.0025 * sr); fs = sr / h
    for e in events:
        a0, a1 = max(0, int((e['t0'] + offset) * sr)), min(len(xw), int((e['t1'] + offset) * sr))
        if a1 - a0 < int(0.15 * sr): continue
        seg = xw[a0:a1]
        env = np.array([np.mean(seg[i:i + fl] ** 2) for i in range(0, len(seg) - fl, h)]) + 1e-12
        db = 10 * np.log10(env / env.max())
        k = max(3, int(0.06 * fs)); sm = np.convolve(db, np.ones(k) / k, mode='same'); d = np.clip((db - sm)[k:-k], -30, 30)
        if len(d) < 32: continue
        def peak(x):
            n = 1 << int(np.ceil(np.log2(len(x) * 2)))
            A_ = np.abs(np.fft.rfft(x * np.hanning(len(x)), n)); f = np.fft.rfftfreq(n, 1 / fs)
            band = (f >= lo) & (f <= hi); j = int(np.argmax(np.where(band, A_, 0)))
            return float(f[j]), A_[j] / (np.median(A_[band]) + 1e-12), float(np.percentile(x, 95) - np.percentile(x, 5))
        fr, ratio, p2p = peak(d)
        if ratio < 8 or p2p < 10: continue   # owner's krrr: 11.6x / 13.5 dB; a slightly buzzing held note (not meant): 7.0x / 9.6 dB
        # it must flutter all through the note (the rate may drift, a trill speeds up), not just in a moment of vocal
        # fry on a low note: owner's krrr: quarters 4.6-28x; fry on single notes: 1.2-1.9x
        q = len(d) // 4
        if q < 16: continue
        if np.median([peak(d[i * q:(i + 1) * q])[1] for i in range(4)]) >= 3:
            e['trill'] = round(fr, 1)


def trill_controls(events, bars, kind='notes'):
    """A gated tremolo on the trilled notes only (depth 1 there, 0 elsewhere) at their median rate."""
    ev = sorted(events, key=lambda e: e['s0'])
    rates = [e['trill'] for e in ev if e.get('trill')]
    if not rates: return ''
    dp = bar_pattern(ev, bars, kind, lambda e: '1' if e.get('trill') else '0')
    return f'.tremolo({np.median(rates):.3g}).tremolodepth("{dp}").tremoloshape("square")'


def slide_controls(events, bars):
    """Strudel pitch-envelope patterns that glide each slid note in from the previous note's pitch (superdough has no
    portamento): penv = previous - this (semitones), panchor/psustain 0, pdecay = glide time."""
    ev = sorted(events, key=lambda e: e['s0']); d = {}
    for i, e in enumerate(ev):
        d[id(e)] = (ev[i - 1]['midi'] - e['midi'], e['slide']) if i and e.get('slide') else (0, 0.001)
    if not any(v[0] for v in d.values()): return ''
    pe = bar_pattern(ev, bars, 'notes', lambda e: f'{d[id(e)][0]:g}')
    pd = bar_pattern(ev, bars, 'notes', lambda e: f'{d[id(e)][1]:g}')
    return f'.penv("{pe}").panchor(0).psustain(0).pattack(0.001).pdecay("{pd}")'


def grid_events(events, bpm, bars):
    """Quantise events (t0/t1 in s from bar 1) to the 16th grid: s0/s1 step indices, no overlaps, one note per step."""
    import rquant
    step = 60 / bpm / 4; nsteps = bars * 16
    events = sorted(events, key=lambda e: e['t0'])
    pos = rquant.quantise([ev['t0'] for ev in events], step) if events else []
    q = []
    for ev, s0 in zip(events, pos):
        s1 = max(s0 + 1, int(round(ev['t1'] / step + (s0 - ev['t0'] / step))))
        if 0 <= s0 < nsteps:
            q.append(dict(ev, s0=s0, s1=min(s1, nsteps)))
        elif nsteps <= s0 <= nsteps + 1 and ev.get('midi') is not None and ev['t1'] - ev['t0'] >= 0.08 and os.environ.get('END_KEEP', '1') == '1':
            q.append(dict(ev, s0=nsteps - 1, s1=nsteps, late=True))   # a last note sung up to an 8th late still counts (owner)
    q.sort(key=lambda e: e['s0'])
    for i in range(len(q) - 1):  # no overlaps
        q[i]['s1'] = min(q[i]['s1'], q[i + 1]['s0']) if q[i + 1]['s0'] > q[i]['s0'] else q[i]['s1']
    gf = int(os.environ.get('GAP_FILL', 1))   # a 16th gap before the next note is the voice letting go early, not a rest
    for i in range(len(q) - 1):                # (owner: "cut notes a bit too short, leaving an awkward gap")
        if q[i].get('midi') is not None and 0 < q[i + 1]['s0'] - q[i]['s1'] <= gf:
            q[i]['s1'] = q[i + 1]['s0']
    events = [e for e in q if e['s1'] > e['s0']]
    dedup = []
    for e in events:
        if dedup and dedup[-1]['s0'] == e['s0']:
            if e.get('late'): dedup[-1] = e   # the late last note wins the final step
            continue
        dedup.append(e)
    return dedup


MAJOR = np.array([1, 0, 1, 0, 1, 1, 0, 1, 0, 1, 0, 1], bool)


def spell(events, lam=None):
    """Float note pitches -> integer MIDI: remove the singer's global tuning offset (duration-weighted circular mean of
    the fractional parts), then snap each note to the nearer of floor/ceil with a penalty lam for leaving the best-fit
    diatonic scale (any mode), so an out-of-scale note needs to be sung within ~0.35 st of it. HumTrans tempo mode:
    exact step+pitch F 0.689 -> 0.722 (local/drifting tuning was worse). Sets e['midi_raw'] and e['midi'] (int).
    Returns (tuning offset in semitones, tonic pitch class of the major-scale rotation)."""
    lam = float(os.environ.get('SPELL_LAM', 0.3)) if lam is None else lam
    if not events:
        return 0.0, 0
    m = np.array([e['midi'] for e in events], float); w = np.array([max(0.02, e['t1'] - e['t0']) for e in events])
    off = float(np.angle(np.sum(w * np.exp(2j * np.pi * (m - np.round(m))))) / (2 * np.pi))
    b = m - off
    tonic = max(range(12), key=lambda t: float(np.sum(w * MAJOR[(np.round(b).astype(int) - t) % 12])))
    for e, x in zip(events, b):
        c = sorted({int(np.floor(x)), int(np.ceil(x))})
        e['midi_raw'] = round(float(e['midi']), 2); e['tune'] = round(off, 3)
        e['midi'] = min(c, key=lambda ci: abs(x - ci) + (lam if not MAJOR[(ci - tonic) % 12] else 0.0))
    return off, tonic


def clean_breath(x, sr=48000, atten_db=-40.0):
    """Pitched takes only: silence breath / background between voiced notes before scoring, so the search does not
    reproduce it as a noise bed. Keeps 40 ms around voiced regions (consonant attacks, releases) and loud unvoiced
    sounds (> -10 dB re peak: deliberate consonants). Returns (cleaned audio, fraction of frames silenced)."""
    import librosa
    y16 = resample_poly(x, 1, 3)
    f0, vo = pyin_adaptive(y16, hop=160)
    if len(vo) == 0 or vo.mean() < 0.35:
        return x, 0.0
    fr = sr // 100
    e = np.array([np.mean(x[i * fr:(i + 1) * fr] ** 2) for i in range(len(x) // fr)]) + 1e-12
    db = 10 * np.log10(e / e.max()); n = min(len(db), len(vo))
    keep = vo[:n].copy()
    for i in np.where(vo[:n])[0]: keep[max(0, i - 4):i + 4] = True
    breath = (~keep) & (db[:n] < -10)
    g = np.repeat(np.where(breath, 10 ** (atten_db / 20), 1.0), fr)
    g = np.convolve(g, np.ones(fr) / fr, mode='same')
    y = x.copy(); m = min(len(y), len(g)); y[:m] *= g[:m]
    return y, float(breath.mean())


def loud_onsets(ldb, hop, rise=9, floor=-30, gap=0.07):
    """Note onsets from a loudness envelope (dB re peak): a rise of > rise dB above the minimum of the last
    80 ms, reaching above floor; at least gap s apart. Times are backed up to the start of the rise."""
    on, last = [], -1e9
    for k in range(1, len(ldb)):
        lo = ldb[max(0, k - 16):k].min()
        if ldb[k] > floor and ldb[k] - lo > rise and k * hop - last > gap:
            j = k
            while j > 0 and ldb[j - 1] < ldb[j] and ldb[j - 1] > lo + 1: j -= 1
            on.append(j * hop); last = k * hop
    return on


def bar_pattern(events, bars, kind, token):
    """Mini-notation, one [ ... ] per bar of 16 steps, joined with < > (one bar per cycle)."""
    out = []
    for b in range(bars):
        evs = [e for e in events if b * 16 <= e['s0'] < (b + 1) * 16]
        items, pos = [], b * 16
        for e in evs:
            if e['s0'] > pos: items.append(f'~@{e["s0"] - pos}' if e['s0'] - pos > 1 else '~')
            s1 = min(e['s1'], (b + 1) * 16)
            tok = token(e)
            items.append(f'{tok}@{s1 - e["s0"]}' if s1 - e['s0'] > 1 else tok); pos = s1
        if (b + 1) * 16 > pos: items.append(f'~@{(b + 1) * 16 - pos}' if (b + 1) * 16 - pos > 1 else '~')
        out.append('[' + ' '.join(items) + ']')
    return out[0] if bars == 1 else '<' + ' '.join(out) + '>'


def voice_contour(xw, sr, bpm, bars, offset, tune=0.0, tol=0.25):
    """The voice's continuous pitch line for the legato option (owner 2026-10-06: "the legato option needs to be
    fundamentally different ... a continuous slide"). Pitch (semitones, tuning removed, not rounded) and loudness on a
    1/32-note grid, simplified per voiced phrase into straight pitch segments (Douglas-Peucker, tol semitones).
    Returns [dict(s0, s1, p0, p1, gain)] in 1/32 steps from bar 1."""
    from scipy.signal import resample_poly as rp, medfilt
    f0, v = pyin_adaptive(rp(xw, 1, 3))
    t = np.arange(len(f0)) * 256 / 16000 - offset
    st = 12 * np.log2(np.where(v, f0, np.nan) / 440) + 69 - tune
    st = T.octave_fix(st)
    ok = ~np.isnan(st)
    if ok.sum() > 5: st[ok] = medfilt(st[ok], 5)
    fl, lh = int(0.02 * sr), int(0.005 * sr)
    e = np.array([np.mean(xw[i:i + fl] ** 2) for i in range(0, max(1, len(xw) - fl), lh)]) + 1e-12
    ldb = 10 * np.log10(e / e.max()); et = np.arange(len(ldb)) * lh / sr + fl / (2 * sr) - offset
    slot = 60 / bpm / 8; n = bars * 32
    P = np.full(n + 1, np.nan); G = np.full(n + 1, -99.0)
    for k in range(n + 1):
        sel = (t >= k * slot - slot / 2) & (t < k * slot + slot / 2) & ~np.isnan(st)
        lsel = (et >= k * slot - slot / 2) & (et < k * slot + slot / 2)
        if lsel.any(): G[k] = float(np.max(ldb[lsel]))
        if sel.sum() >= 1 and G[k] > -30: P[k] = float(np.median(st[sel]))
    def dp(idx):   # Douglas-Peucker on (slot, pitch) points of one voiced run
        if len(idx) <= 2: return [idx[0], idx[-1]]
        a, b = idx[0], idx[-1]; pa, pb = P[a], P[b]
        line = pa + (pb - pa) * (np.array(idx) - a) / max(1, b - a)
        d = np.abs(P[idx] - line); j = int(np.argmax(d))
        if d[j] <= tol: return [a, b]
        left = dp(idx[:j + 1]); right = dp(idx[j:])
        return left[:-1] + right
    out, k = [], 0
    while k <= n:
        if np.isnan(P[k]): k += 1; continue
        j = k
        while j + 1 <= n and not np.isnan(P[j + 1]): j += 1
        if j > k:
            pts = dp(list(range(k, j + 1)))
            for a, b in zip(pts[:-1], pts[1:]):
                g = float(np.clip(10 ** (np.max(G[a:b + 1]) / 20), 0.05, 1.0))
                out.append(dict(s0=a, s1=b, p0=round(float(P[a]), 2), p1=round(float(P[b]), 2), gain=round(g, 2)))
        k = j + 1
    return [q for q in out if q['s1'] <= n and q['s1'] > q['s0']]


def bar_pattern32(segs, bars, token):
    """Like bar_pattern on a 32-slot bar (1/32 notes)."""
    out = []
    for b in range(bars):
        evs = [e for e in segs if b * 32 <= e['s0'] < (b + 1) * 32]; items, pos = [], b * 32
        for e in evs:
            if e['s0'] > pos: items.append(f'~@{e["s0"] - pos}' if e['s0'] - pos > 1 else '~')
            s1 = min(e['s1'], (b + 1) * 32); tok = token(e)
            items.append(f'{tok}@{s1 - e["s0"]}' if s1 - e['s0'] > 1 else tok); pos = s1
        if (b + 1) * 32 > pos: items.append(f'~@{(b + 1) * 32 - pos}' if (b + 1) * 32 - pos > 1 else '~')
        out.append('[' + ' '.join(items) + ']')
    return out[0] if bars == 1 else '<' + ' '.join(out) + '>'


def contour_code(st, u, segs, bars, bpm, events=None):
    """The legato option: the patch's timbre playing the voice's pitch line. Each straight segment of the contour is one
    event gliding from its start to its end pitch (penv over the whole event) with the voice's loudness as gain, and
    short crossfades between events, so the pitch moves continuously instead of note by note."""
    slot = 60 / bpm / 8
    base = st.code(u, 60.0)
    tone = next((l for l in base.split('\n') if re.search(r'note\(', l)), base).strip().rstrip(',')
    tone = re.sub(r'\.(penv|panchor|psustain|pattack|pdecay|attack|decay|sustain|release)\([^)]*\)', '', tone)
    tone = re.sub(r'note\((?:"[^"]*"|[0-9.]+)\)', '', tone)
    note = bar_pattern32(segs, bars, lambda e: f"{e['p1']:.2f}")
    penv = bar_pattern32(segs, bars, lambda e: f"{e['p0'] - e['p1']:.2f}")
    pdec = bar_pattern32(segs, bars, lambda e: f"{(e['s1'] - e['s0']) * slot:.3f}")
    gain = bar_pattern32(segs, bars, lambda e: f"{e['gain']:.2f}")
    # 20 ms crossfades, each event held 10 ms into the next (join level within ~1-2 dB on the owner's take)
    clip = bar_pattern32(segs, bars, lambda e: f"{((e['s1'] - e['s0']) * slot + 0.01) / ((e['s1'] - e['s0']) * slot):.4f}")
    code = (f'note("{note}").penv("{penv}").panchor(0).psustain(0).pattack(0.001).pdecay("{pdec}")' + tone +
            f'.gain("{gain}").attack(0.02).decay(0.05).sustain(1).release(0.02).clip("{clip}")')
    if events and any(e.get('trill') for e in events) and 's0' in events[0]:   # flutter on the contour segments inside trilled notes
        tr = [e for e in events if e.get('trill')]; rate = float(np.median([e['trill'] for e in tr]))
        inside = lambda q: any(e['s0'] * 2 <= (q['s0'] + q['s1']) / 2 < e['s1'] * 2 for e in tr)
        code += f'.tremolo({rate:.3g}).tremolodepth("{bar_pattern32(segs, bars, lambda q: "1" if inside(q) else "0")}").tremoloshape("square")'
    return f'setcps({bpm}/60/4)\n' + code


def bar_clip(events, bars, kind='notes'):
    """Notes held across a bar line: with one bar per cycle a note can't continue into the next bar (it was cut at the
    bar line; owner: "abruptly cut off even though it shows the note is sustained"). The note's first-bar part gets
    .clip(full length / part in its bar); Strudel multiplies the note's duration by clip. '' if nothing crosses."""
    ev = sorted([e for e in events if 's0' in e], key=lambda e: e['s0'])
    if not any(e['s1'] > (e['s0'] // 16 + 1) * 16 for e in ev): return ''
    def f(e):
        inbar = min(e['s1'], (e['s0'] // 16 + 1) * 16) - e['s0']
        return f'{(e["s1"] - e["s0"]) / max(1, inbar):.4g}'
    return f'.clip("{bar_pattern(ev, bars, kind, f)}")'


def articulation_of(events):
    """What the articulated option adds for this line ('' if nothing was detected)."""
    out = []
    if any(e.get('slide') for e in events): out.append('legato: follows your pitch line')
    if any(e.get('trill') for e in events): out.append('flutter')
    return ' + '.join(out)


def glide_pattern(events, bars, porta, mode='always'):
    """Portamento code for a note line: .portamento(g), plus in 'auto' mode a per-note .glide pattern: glide only into
    notes the voice slid into (mark_slides), at that slide's speed; re-attack elsewhere."""
    if not porta or porta <= 0: return ''
    nb = f', {int(bars)}' if bars and int(bars) > 1 else ''   # phrases glide across the take's bar lines, not its loop point
    if mode != 'auto' or not events or 's0' not in events[0]: return f'.portamento({porta:.3g}{nb})'
    ev = sorted(events, key=lambda e: e['s0'])
    gp = bar_pattern(ev, bars, 'notes', lambda e: f"{min(0.4, max(0.03, e['slide'])):.3g}" if e.get('slide') else '0')
    return f'.glide("{gp}").portamento({porta:.3g}{nb})'


def line_code(st, u, events, bars, bpm, kind, tuning, artic=False, porta=0.0, porta_mode='always'):
    """Whole-line Strudel: the option's patch with the line's notes/hits as bar patterns.
    artic: also play the detected legato slides (pitch glides) and flutter (tremolo). Owner 2026-10-06: by default the
    notes stay discrete; the slides/flutter version is offered as one of the options."""
    base = st.code(u, 60.0)
    v = st.decode(u)
    # the fitted detune only absorbs the singer's tuning offset in the excerpt; the line itself is played in tune (A440)
    det = (v.get('detune', 0.0) + tuning) if os.environ.get('KEEP_DETUNE') == '1' else 0.0
    def add_trills(code):
        tc = trill_controls(events, bars, kind) if artic and events and 's0' in events[0] else ''
        if not tc: return code
        return '\n'.join(re.sub(r'(\.s\("[^"]*"\))', lambda m: m.group(1) + tc, l, count=1) if (re.search(r'note\(', l) or re.match(r'\s*s\(', l)) else l
                         for l in code.split('\n'))
    if kind == 'notes':
        pat = bar_pattern(events, bars, kind, lambda e: note_name(e['midi']))
        base = re.sub(r'note\((?:"[^"]*"|[0-9.]+)\)', f'note("{pat}")' + (f'.add(note({det:.2f}))' if abs(det) >= 0.05 else '') + bar_clip(events, bars), base, count=1)
        sl = slide_controls(events, bars) if artic and events and 's0' in events[0] else ''
        if sl:
            lines = base.split('\n')
            for li, l in enumerate(lines):
                if re.search(r'note\(', l):
                    l = re.sub(r'\.(penv|panchor|psustain|pattack|pdecay)\([^)]*\)', '', l)
                    lines[li] = re.sub(r'(note\("[^"]*"\)(?:\.add\(note\([^)]*\)\))?)', lambda m: m.group(1) + sl, l, count=1)
            base = '\n'.join(lines)
        base = add_trills(base)
        pg = glide_pattern(events, bars, porta, porta_mode)
        if pg:   # true portamento (src/porta.mjs): touching notes glide on one voice, no re-attack
            base = '\n'.join((re.sub(r'(note\("[^"]*"\))', lambda m: m.group(1) + pg, l, count=1)
                               if re.search(r'note\(', l) else l) for l in base.split('\n'))
        # a voice is monophonic: each note's release ends as the next note starts (tails only ring into rests)
        if os.environ.get('MONO', '1') == '1' and events and 's0' in events[0]:
            step = 60 / bpm / 4; rel = v.get('rel', 0.05); ev = sorted(events, key=lambda e: e['s0']); rmap = {}
            for i, e in enumerate(ev):
                gap = (ev[i + 1]['s0'] - e['s1']) * step if i + 1 < len(ev) else 9.0
                rmap[id(e)] = min(rel, max(0.02, gap + 0.02))
            if any(r_ < rel - 1e-3 for r_ in rmap.values()):
                rpat = bar_pattern(ev, bars, kind, lambda e: f'{rmap[id(e)]:.3g}')
                lines = base.split('\n')
                for li, l in enumerate(lines):
                    if re.search(r'note\(', l) or re.match(r'\s*s\("[^"]*(white|pink|brown)', l):
                        lines[li] = re.sub(r'\.release\([0-9.e-]+\)', f'.release("{rpat}")', l, count=1)
                base = '\n'.join(lines)
    else:  # hits: a tone layer plays on the line's hits too, at its fitted pitch (it kept the excerpt's own pattern before)
        m = re.search(r'note\("?\s*([0-9.]+)', base)
        if m:
            pitch = m.group(1)
            base = re.sub(r'note\((?:"[^"]*"|[0-9.]+)\)', f'note("{bar_pattern(events, bars, kind, lambda e: pitch)}")', base, count=1)
        base = add_trills(base)
    rhythm = bar_pattern(events, bars, kind, lambda e: 'x')
    base = re.sub(r's\("(white|pink)(@[^"]*)?[^"]*"\)', lambda m: f's("{rhythm.replace("x", m.group(1))}")', base)
    return f'setcps({bpm}/60/4)\n' + base


def high_pitched(events, kind='notes'):
    """Whistle-range line (a note at or above A#5, ~930 Hz): voice analysis and the scorer need the 2 kHz pitch ceiling."""
    return kind == 'notes' and any(e.get('midi') is not None and e['midi'] >= 82 for e in events)


def harmonic_clean(code, S, cps, cycles, tid, events, max_loss=1.15, min_gain=2.0, tail=0.3):
    """Final cleanup for pitched lines (static audit, 2026-10-05): the pitch envelope and FM were the settings that
    most often turned clean notes into buzz/static (HNR -6.4 / -1.2 dB on average, up to -30 dB). Try the line without
    them; keep the most harmonic variant whose line loss stays within max_loss x the original and that gains at least
    min_gain dB of harmonic-to-noise ratio. Returns (code, hnr_before, hnr_after, what was removed)."""
    from harm import hnr_track, note_lookup
    look = note_lookup(dict(events=events, bpm=cps * 240))
    def no_beds(c):  # drop sustained noise layers (attack clicks stay)
        out = [l for l in c.split('\n') if not (re.match(r'\s*s\("[^"]*(white|pink|brown)', l)
                                                and not re.search(r'\.sustain\(0\)', l))]
        return re.sub(r',\s*\n\)', '\n)', '\n'.join(out))
    strip = {'pitch env': lambda c: re.sub(r'\.(penv|panchor|psustain|pattack|pdecay)\([^)]*\)', '', c) if 'penv("' not in c else c,
             'FM': lambda c: re.sub(r'\.(fm|fmh|fmdecay|fmsustain|fmattack)\([^)]*\)', '', c),
             'noise layers': no_beds}
    cands = [('', code)]
    import itertools
    for r_ in (1, 2, 3):
        for ks in itertools.combinations(strip, r_):
            c2 = code
            for k in ks: c2 = strip[k](c2)
            if c2 != code and all(c2 != c for _, c in cands): cands.append((' + '.join(ks), c2))
    if len(cands) == 1: return code, None, None, ''
    ys = S.render([c for _, c in cands], cps, tail, cycles=cycles)
    res = []
    for (k, c), y in zip(cands, ys):
        if not len(y): continue
        h = hnr_track(y, look); loss = S.score_audio(tid, y)['loss']
        res.append((k, c, float(np.median(h)) if len(h) else -99.0, loss))
    if not res or res[0][0] != '': return code, None, None, ''
    k0, c0, h0, l0 = res[0]
    ok = [r for r in res[1:] if r[3] <= l0 * max_loss and (r[2] >= h0 + min_gain or (r[0] == 'noise layers' and r[2] >= h0 - 0.5))]
    if not ok: return code, round(h0, 1), round(h0, 1), ''
    k, c, h, l = max(ok, key=lambda r: r[2])
    return c, round(h0, 1), round(h, 1), k


def tame_noise(code, S, cps, cycles, max_db=None, tail=0.3):
    """Pitched lines: keep any sustained noise bed at least |max_db| dB below the whole sound (default -24 dB).
    The per-parameter cap (ng <= 0.12) is absolute, so with a quiet fitted tone a full-band bed could sit only ~5 dB
    below it: audible static (owner, 2026-10-05). Measures the bed's share by rendering with and without it, then
    scales its .gain(). Short attack clicks (sustain ~0, decay < 0.1 s) are left alone. Returns (code, bed level dB
    before, after) or (code, None, None) if there is no bed."""
    max_db = float(os.environ.get('NOISE_MAX_DB', -30)) if max_db is None else max_db   # -24 dB beds still read as static (owner review)
    lines = code.split('\n')
    def is_bed(l):
        if not re.match(r'\s*s\("[^"]*(white|pink|brown)', l): return False
        sus = re.search(r'\.sustain\(([0-9.e-]+)\)', l); dec = re.search(r'\.decay\(([0-9.e-]+)\)', l)
        return not (sus and float(sus.group(1)) < 0.05 and dec and float(dec.group(1)) < 0.1)
    beds = [i for i, l in enumerate(lines) if is_bed(l)]
    if not beds:
        return code, None, None
    def without(ix):
        out = [l for i, l in enumerate(lines) if i not in ix]
        txt = '\n'.join(out)
        return re.sub(r',\s*\n\)', '\n)', txt)   # no dangling comma before the stack's closing paren
    def share(c_all, c_wo):
        a, b = S.render([c_all, c_wo], cps, tail, cycles=cycles)
        n = min(len(a), len(b))
        if n == 0: return None
        return 10 * np.log10(((a[:n] - b[:n]) ** 2).sum() / ((a[:n] ** 2).sum() + 1e-12) + 1e-12)
    wo = without(set(beds))
    before = share(code, wo)
    if before is None or before <= max_db:
        return code, before, before
    g = 10 ** ((max_db - before) / 20) * 0.9          # bed amplitude scales with its gain
    for i in beds:
        m = re.search(r'\.gain\(([0-9.e-]+)\)', lines[i])
        if m: lines[i] = lines[i].replace(m.group(0), f'.gain({float(m.group(1)) * g:.3g})', 1)
        else: lines[i] = lines[i].rstrip(',') + f'.gain({g:.3g})' + (',' if lines[i].rstrip().endswith(',') else '')
    new = '\n'.join(lines)
    return new, before, share(new, wo)


def prepare_excerpt(S, xw, events, kind, bpm, profile, hint=None):
    """The excerpt a patch is fitted on (around the most typical note/hit, with the excerpt's own notes), its analysis,
    the candidate structures and the scorer target. Shared by fit_excerpt and refit_excerpt."""
    sr = 48000; step = 60 / bpm / 4 if bpm else None
    durs = [((e['s1'] - e['s0']) * step if step else e['t1'] - e['t0']) for e in events] or [len(xw) / sr]
    med = float(np.median(durs)) if events else len(xw) / sr
    # the event whose duration is closest to the median, preferring earlier ones; excerpt = it + following events
    if events:
        k = int(np.argmin([abs(d - med) for d in durs]))
        t_start = (events[k]['s0'] * step if step else events[k]['t0'])
        sel = [e for e in events if (e['s0'] * step if step else e['t0']) >= t_start - 1e-6]
        t_end = t_start
        ex_ev = []
        for e in sel:
            a = e['s0'] * step if step else e['t0']; b = e['s1'] * step if step else e['t1']
            if b - t_start > float(os.environ.get('EXCERPT_MAX', 1.5)) and ex_ev: break
            ex_ev.append((e, a - t_start, b - t_start)); t_end = b
        dur = min(float(os.environ.get('EXCERPT_MAX', 1.5)), max(0.15, t_end - t_start))
    else:
        t_start, dur, ex_ev = 0.0, min(float(os.environ.get('EXCERPT_MAX', 1.5)), len(xw) / sr), []
    a = int(max(0, t_start) * sr); b = int(min(len(xw), (t_start + dur + 0.25) * sr))
    xe = xw[a:b]
    hi = high_pitched(events, kind)
    _, info = F.analyse(xe, fast=True, fmax=2100 if hi else 1000)
    info['on'] = 0.0; info['off'] = dur
    pl = T.plan(xe, sr, info, (lambda y, r: F.yin_f0(y, r, fmax=2100)) if hi else F.yin_f0)
    rel = [(e['midi'] if e['midi'] is not None else pl['midi'], ra / dur, (rb - ra) / dur) for e, ra, rb in ex_ev]
    if len(rel) >= 2:  # per-note envelope from the excerpt's notes (median attack to peak, decay to -10 dB, level at 70%)
        lh = int(0.005 * sr); fl = int(0.02 * sr)
        e = np.array([np.mean(xe[i:i + fl] ** 2) for i in range(0, max(1, len(xe) - fl), lh)]) + 1e-12
        ldb = 10 * np.log10(e / e.max()); atk, dec, sus = [], [], []
        for _, ra, rb in ex_ev:
            seg = ldb[int(ra * sr / lh):max(int(ra * sr / lh) + 2, int(rb * sr / lh))]
            if len(seg) < 3: continue
            k = int(np.argmax(seg)); atk.append(max(0.002, k * lh / sr))
            after = np.where(seg[k:] < seg[k] - 10)[0]; dec.append(max(0.02, (after[0] if len(after) else len(seg) - k) * lh / sr))
            sus.append(float(10 ** ((seg[min(len(seg) - 1, int(0.7 * len(seg)))] - seg[k]) / 20)))
        if atk:
            pl['vals'].update(att=float(np.median(atk)), dec=float(np.median(dec)), sus=float(np.clip(np.median(sus), 0, 1)), rel=0.05,
                              natt=float(np.median(atk)), ndec=float(np.median(dec)), nsus=float(np.clip(np.median(sus), 0, 1)))
    # excerpt structures carry the excerpt's own (quantised) notes/hits, so options keep the rhythm
    structs = [s.variant(notes=rel if len(rel) >= 2 else None) for s in pl['structs']]
    if kind == 'notes' and pl['pitched'] and len(structs) > 3:
        # 3 shapes instead of 4: two waves that suit the take's brightness + one contrast
        hb = np.log2(max(pl['centroid'], 1) / (440 * 2 ** ((pl['midi'] - 69) / 12)))
        want = ['triangle', 'sine', 'sawtooth'] if hb < 2.5 else ['sawtooth', 'square', 'triangle']
        structs = [next(s for s in structs if s.wave == w) for w in want if any(s.wave == w for s in structs)]
    if kind == 'notes':  # the line transcribed as notes, so it is pitched even if this excerpt alone looks noisy: no noise-only patches
        tonal = [s.variant(line=True) for s in structs if s.tone]
        structs = tonal or [T.Structure(wave=w, noise=True, click=True, notes=rel if len(rel) >= 2 else None, line=True) for w in ('sawtooth', 'square', 'triangle')]
    if kind == 'hits':
        structs = [T.Structure(tone=False, noise=True, click=True, noise_type=n, notes=rel if len(rel) >= 2 else None) for n in ('white', 'pink')] + \
                  [T.Structure(wave=w, noise=True, click=True, notes=rel if len(rel) >= 2 else None) for w in ('sine', 'triangle')]
    hint_fx = None
    if hint:  # text hint (L15): narrows templates / parameter ranges / effects; the audio still decides
        structs, _, hint_fx, _ = H.replicate_ranges(hint, structs)
    xe_clean, breath_frac = clean_breath(xe) if kind == 'notes' else (xe, 0.0)
    x24 = resample_poly(xe_clean, 1, 2)
    cps = 1.0 / dur; tail = max(0.05, len(x24) / 24000 - dur + 0.01)
    # pitched takes: a quiet noise layer at most (a voice's breathiness is not the imitated synth's noise),
    # unless the hint asks for noise
    if kind == 'notes' and not (hint and hint.get('noisiness') in ('some', 'noisy')):
        # pitched lines: no noise layer and no oscillator noise at all (owner, repeatedly: "static / brush high noise";
        # even a -30 dB bed sat alone above a dark tone), and the tone's filter never closes below 1.5x the lowest note
        # (an option with lpf 60 Hz under ~130 Hz notes: "can't hear the actual notes")
        f0min = 440 * 2 ** ((min(e['midi'] for e in events if e.get('midi') is not None) - 69) / 12) if events else 60.0
        cmin = float(max(60.0, 1.5 * f0min))
        structs = [s.variant(noise=False, ranges=dict(s.ranges, nz=(0.0, 1e-4), cut=(cmin, max(cmin * 1.5, s.ranges.get('cut', (60, 18000))[1]))))
                   if s.tone else s for s in structs]
    opts = dict(mode='feat', **({'fmax': 2000} if hi else {}))
    if profile:
        opts['profile'] = profile_for(S, x24, profile)
    tid = f'ex{time.time_ns()}'
    S.set_target(tid, x24, opts)
    return dict(pl=pl, structs=structs, hint_fx=hint_fx, x24=x24, cps=cps, tail=tail, opts=opts, tid=tid, t_start=t_start,
                dur=dur, ex_ev=ex_ev, breath_frac=breath_frac)


def fit_excerpt(S, S48, xw, events, kind, bpm, profile, nopt, clock, hint=None):
    """Pick an excerpt (<= 1.5 s) around the most typical note/hit; fit with the excerpt's own notes."""
    E = prepare_excerpt(S, xw, events, kind, bpm, profile, hint)
    pl, structs, hint_fx, x24, cps, tail, opts, tid = E['pl'], E['structs'], E['hint_fx'], E['x24'], E['cps'], E['tail'], E['opts'], E['tid']
    t_start, dur, ex_ev, breath_frac = E['t_start'], E['dur'], E['ex_ev'], E['breath_frac']
    midi = pl['midi']
    searches = [B.Search(S, tid, st, st.encode(pl['vals']), midi, cps, tail, 0.2, i + 1000 * r, clock)
                for i, st in enumerate(structs) for r in range(B.RESTARTS)]
    B.cma_lockstep(searches, B.R1)
    searches.sort(key=lambda s: s.best[0])
    keep = []
    for s in searches:
        if all(k.st.name != s.st.name for k in keep): keep.append(s)
        if len(keep) == 2: break
    clock.draft_s = round(time.time() - clock.t0, 2)  # a first draft (round-1 best) exists from here on
    if os.environ.get('FX', 'off') == 'on' or hint_fx:  # effects round only on request or when a hint asks (worklets ~3x slower)
        bst = keep[0]; fxst = bst.st.variant(fx=True)
        keep.append(B.Search(S, tid, fxst, fxst.encode(dict(pl['vals'], **bst.st.decode(bst.best[1]))), midi, cps, tail, 0.12, 50, clock))
    B.cma_lockstep(keep, B.R2)
    pool = list({id(x): x for x in searches + keep}.values())
    options, D = diverse_options(S, tid, pool, pl, midi, cps, tail, clock, nopt)
    S48.set_target(tid, x24, opts)
    protect = (['no pitch env'] if pl['bend'] >= 0.7 else []) + (['no vibrato'] if pl['vib_depth'] > 0 else [])
    def polish(oi, o):
        if oi == 0:
            o.S = S48; o.best = (np.inf, o.best[1], None)
            o.lm(B.R3)
        else:
            o.lm(B.R3 // 3)
        f_s, u_s, applied = B.simplify(o, protect=protect + (['no room', 'no delay'] if getattr(o, 'wet', False) else []))
        return dict(search=o, u=u_s, loss_excerpt=f_s, simplified=applied, descriptor=D.get(id(o)) or B.describe(o))
    # option 1 is polished on the 48 kHz server while options 2-3 use the 24 kHz one: independent searches on separate
    # servers, so running them at the same time gives the same results (2026-10-06 speed-up)
    import threading
    res = [None] * len(options); err = []
    def first():
        try: res[0] = polish(0, options[0])
        except Exception as ex: err.append(ex)
    th = threading.Thread(target=first); th.start()
    for oi, o in enumerate(options[1:], 1): res[oi] = polish(oi, o)
    th.join()
    if err: raise err[0]
    return res, pl, dict(t_start=t_start, dur=dur, n_events=len(ex_ev), breath_silenced=round(breath_frac, 3))


def struct_spec(st):
    """A Structure as plain data (saved with each option so it can be refitted later)."""
    return dict(wave=st.wave, noise=st.noise, click=st.click, fx=st.fx, seg2=st.seg2, noise_type=st.noise_type, tone=st.tone,
                ranges={k: [float(a), float(b)] for k, (a, b) in st.ranges.items()}, line=st.line,
                notes=[[float(x) for x in n] for n in st.notes] if st.notes else None)


def struct_from(spec):
    d = dict(spec); d['ranges'] = {k: tuple(v) for k, v in (d.get('ranges') or {}).items()}
    d['notes'] = [tuple(n) for n in d['notes']] if d.get('notes') else None
    return T.Structure(**d)


FX_NEUTRAL = dict(dist=0.0, crush=16.0, room=0.0, delay=0.0, dtime=0.2, dfb=0.3)


def refit_excerpt(S, S48, xw, events, kind, bpm, profile, clock, patch, limits, protect=(), budget=None):
    """Refit a saved patch (struct spec + values) on the same excerpt, inside new parameter limits (adjust.refit_limits):
    the requested aspects move the way the words say, everything else re-fits to the voice. Two short CMA-ES searches
    from the saved patch (narrow and wide), the better one polished (LM) and simplified with the asked-for parts
    protected. Returns (result dict like fit_excerpt's, the excerpt info)."""
    E = prepare_excerpt(S, xw, events, kind, bpm, profile)
    kw, R = limits
    st0 = struct_from(patch['struct'])
    st = st0.variant(**kw, ranges=dict(st0.ranges, **R))
    vals = dict(FX_NEUTRAL, **patch['vals'])
    u0 = np.clip(st.encode(vals), 0, 1)
    midi = E['pl']['midi']
    searches = [B.Search(S, E['tid'], st, u0, midi, E['cps'], E['tail'], sig, 1200 + i, clock) for i, sig in enumerate((0.08, 0.18))]
    B.cma_lockstep(searches, budget or max(160, B.R2 // 2))
    best = min(searches, key=lambda x: x.best[0])
    best.lm(max(60, B.R3 // 2))
    pl = E['pl']
    base_protect = (['no pitch env'] if pl['bend'] >= 0.7 else []) + (['no vibrato'] if pl['vib_depth'] > 0 else [])
    f_s, u_s, applied = B.simplify(best, protect=list(base_protect) + list(protect))
    return dict(search=best, u=u_s, loss_excerpt=f_s, simplified=applied), E


def diverse_options(S, tid, pool, pl, midi, cps, tail, clock, n=3, min_d=0.8):
    """Best patch + the most different near-best ones; if the pool lacks variety, generate constrained variants
    (another wave family, darker or brighter filter, gritty vs clean) from the best patch and search briefly."""
    opts, D = B.pick_options(pool, n=n, delta=0.3)
    D = dict(D)
    def mind(o, others): return min(B.ddist(D[id(o)], D[id(x)]) for x in others) if others else 9
    ok = [opts[0]] + [o for o in opts[1:] if mind(o, [p for p in opts if p is not o and opts.index(p) < opts.index(o)]) >= min_d]
    if len(ok) < n:
        best = opts[0]; v = best.st.decode(best.best[1]); st = best.st
        cands = []
        if st.tone:
            other = 'sine' if st.wave in ('sawtooth', 'square') else 'sawtooth'
            cands.append(st.variant(wave=other))
            cmin = st.ranges.get('cut', (60, 18000))[0]
            cands.append(st.variant(ranges=dict(st.ranges, cut=(cmin, max(cmin * 1.3, v['cut'] / 3)))))     # darker (not below the floor)
            cands.append(st.variant(ranges=dict(st.ranges, cut=(min(17000, v['cut'] * 3), 18000))))  # brighter
            cands.append(st.variant(fx=not st.fx))                                                  # gritty / clean
        else:
            cands.append(st.variant(noise_type='pink' if st.noise_type == 'white' else 'white'))
            cands.append(T.Structure(wave='sine', noise=True, click=st.click, notes=st.notes))
        new = [B.Search(S, tid, c, c.encode(dict(pl['vals'], **v)), midi, cps, tail, 0.15, 700 + i, clock) for i, c in enumerate(cands)]
        B.cma_lockstep(new, max(160, B.R2 // 3))
        for x in new: D[id(x)] = B.describe(x)
        allp = ok + new
        while len(ok) < n:
            rest = [x for x in allp if x not in ok and x.best[0] <= ok[0].best[0] * 1.6]
            if not rest: rest = [x for x in allp if x not in ok]
            if not rest: break
            ok.append(max(rest, key=lambda x: mind(x, ok)))
    ok = ok[:n]
    # one wet option (owner: "too dry / should be wetter"; earlier "some of the effects were good"): the best patch
    # with reverb + echo held at a clearly audible minimum (the dry take would otherwise fit them away)
    if os.environ.get('WET_OPTION', '1') == '1' and len(ok) == n and n >= 3 and ok[0].st.tone and not any(o.st.fx for o in ok):
        best = ok[0]; v = best.st.decode(best.best[1])
        wst = best.st.variant(fx=True, ranges=dict(best.st.ranges, dist=(0.0, 0.02), crush=(15.5, 16.0), room=(0.3, 0.9), delay=(0.08, 0.45)))
        w = B.Search(S, tid, wst, wst.encode(dict(pl['vals'], **v, room=0.5, delay=0.2, dtime=0.18, dfb=0.3, dist=0.0, crush=16.0)),
                     midi, cps, tail, 0.12, 900, clock)
        B.cma_lockstep([w], max(120, B.R2 // 4))
        w.wet = True; D[id(w)] = B.describe(w)
        ok = [ok[0], w] + ok[2:n]   # option 2 (option 1 stays the closest fit, option 3 the legato/flutter version)
    return ok, D


def profile_for(S, x24, prof):
    """Person-relative targets for this take from the user's profile (L16)."""
    f = S.features(x24)
    keep = (f['pw'] > -30) & ~np.isnan(f['alpha'])
    w = 10 ** (0.03 * f['pw'][keep])
    a_take = float(np.sum(w * f['alpha'][keep]) / np.sum(w)) if keep.any() else -25.0
    lo, hi = prof['alpha_db']['ooh'], prof['alpha_db']['eee']
    p = float(np.clip((a_take - lo) / max(1e-3, hi - lo), -0.25, 1.25))
    return dict(alphaTarget=-40 + 28 * p, flat=dict(mmm=prof['log_flatness']['mmm'], hhh=prof['log_flatness']['hhh']),
                take_alpha=a_take, position=p)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('session'); ap.add_argument('out')
    ap.add_argument('--profile'); ap.add_argument('--only', default=''); ap.add_argument('--tag', default='')
    ap.add_argument('--hints', help='JSON file {take: constraints} from the hint parser')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    meta = json.load(open(f'{a.session}/meta.json'))
    prof_all = json.load(open(a.profile)) if a.profile else None
    hints_all = json.load(open(a.hints)) if a.hints else {}
    lat_prof = json.load(open(f'{a.session}/profile.json')) if os.path.exists(f'{a.session}/profile.json') else {}
    latency = (lat_prof.get('timing', {}).get('offset_ms') or 0) / 1000.0  # device latency: both conditions
    K = int(os.environ.get('K', 2))   # 2 render pages per server (4+4 pages per run helped fill the 16 GB machine)
    S = F.ScoreServer(k=K, sr=24000, nice=int(os.environ.get('NICE', 10)))
    S48 = F.ScoreServer(k=int(os.environ.get('K48', K)), sr=48000, nice=int(os.environ.get('NICE', 10)))
    rows = []
    takes = sorted(n for n, p in meta['prompts'].items() if p.get('label') and a.only in n)
    for name in takes:
        p = meta['prompts'][name]; t_begin = time.time(); clock = B.Clock(t_begin)
        x = load48(f'{a.session}/{name}.wav')
        xw, bpm, bars, t0 = take_window(x, p, latency)
        offset = 0.03 if bars else 0.0
        kind, events, vfrac = line_events(xw, 48000, bpm, bars, offset)
        if not bpm:  # free take: one "bar" spanning the take, events on a 16-step grid of its length
            dur = len(xw) / 48000; bpm_eff = 240 / dur; bars_eff = 1
            kind, events, vfrac = line_events(xw, 48000, bpm_eff, 1, 0.0)
            bpm, bars = round(bpm_eff, 3), 1
        tuning = float(events[0].get('tune', 0.0)) if kind == 'notes' and events else 0.0   # spell() already rounded the notes
        hint = hints_all.get(name)
        res, pl, ex = fit_excerpt(S, S48, xw[int(offset * 48000):], events, kind, bpm, prof_all, B.NOPT, clock, hint=hint)
        # whole-line render + score per option
        xl = xw[int(offset * 48000):int((offset + bars * 240 / bpm + 0.3) * 48000)]
        xl24 = resample_poly(clean_breath(xl)[0] if kind == 'notes' else xl, 1, 2)
        opts = dict(mode='feat', **({'fmax': 2000} if high_pitched(events, kind) else {}))
        if prof_all: opts['profile'] = profile_for(S, xl24, prof_all)
        S.set_target(name, xl24, opts)
        cps = bpm / 240; outs = []
        art = articulation_of(events)
        contour = voice_contour(xw, 48000, bpm, bars, offset, tuning) if any(e.get('slide') for e in events) else None
        for ri, r in enumerate(res):
            artic = bool(art) and ri == len(res) - 1   # option 3 = the legato / flutter version (owner 2026-10-06)
            if artic and contour:   # legato = the voice's continuous pitch line, not notes with glides
                code = contour_code(r['search'].st, r['u'], contour, bars, bpm, events)
            else:
                code = line_code(r['search'].st, r['u'], events, bars, bpm, kind, tuning, artic=artic)
            bed = (None, None)
            harm_ = (None, None, '')
            if kind == 'notes' and not (hint and hint.get('noisiness') in ('some', 'noisy')):
                code, *bed = tame_noise(code, S, cps, bars)
                code, *harm_ = harmonic_clean(code, S, cps, bars, name, events)
            y48 = S48.render([code], cps, 0.3, cycles=bars)[0]
            f_line = S.score_audio(name, resample_poly(y48, 1, 2))
            outs.append(dict(code=code, y=y48, loss_line=f_line['loss'], parts=f_line.get('parts'), loss_excerpt=r['loss_excerpt'],
                             structure=r['search'].st.name, simplified=r['simplified'], descriptor={k: round(v, 3) for k, v in r['descriptor'].items()},
                             noise_bed_db=[None if b is None else round(b, 1) for b in bed], harmonic_clean=list(harm_),
                             articulation=art if artic else ''))
        if hint and hint.get('words'):  # the owner-picked library patch for each hinted word, playing this line
            pat = bar_pattern(events, bars, kind, lambda e: note_name(e['midi'])) if kind == 'notes' else bar_pattern(events, bars, kind, lambda e: 'c3')
            for w, lc in H.library_codes(hint['words'][:1], f'note("{pat}")'):
                code = f'setcps({bpm}/60/4)\n' + lc
                y48 = S48.render([code], cps, 0.3, cycles=bars)[0]
                if len(y48):
                    f_line = S.score_audio(name, resample_poly(y48, 1, 2))
                    outs.append(dict(code=code, y=y48, loss_line=f_line['loss'], parts=f_line.get('parts'), loss_excerpt=None,
                                     structure=f'library:{w}', simplified=[], descriptor={}))
        outs.sort(key=lambda o: (bool(o.get('articulation')), o['loss_line']))   # the articulated version stays last
        tag = a.tag or ('prof' if prof_all else 'noprof')
        for i, o in enumerate(outs):
            o['tag'] = f'{tag}{i + 1}'
            sf.write(f'{a.out}/{name}_{o["tag"]}.wav', (o['y'] / (np.max(np.abs(o['y'])) + 1e-9) * 0.5).astype(np.float32), 48000)
            open(f'{a.out}/{name}_{o["tag"]}.strudel', 'w').write(f'// {name} [{p["label"]}] {o["tag"]}: {o["structure"]}, line loss {o["loss_line"]:.3f}\n{o["code"]}\n')
            del o['y']
        sf.write(f'{a.out}/{name}_target.wav', (xl / (np.max(np.abs(xl)) + 1e-9) * 0.5).astype(np.float32), 48000)
        row = dict(take=name, label=p['label'], kind=kind, bpm=bpm, bars=bars, n_events=len(events), vfrac=round(vfrac, 2), tuning=round(tuning, 2),
                   events=[{k: (round(v, 3) if isinstance(v, float) else v) for k, v in e.items()} for e in events],
                   excerpt=ex, profile=(opts.get('profile') and {k: round(v, 3) if isinstance(v, float) else v for k, v in opts['profile'].items()}),
                   options=outs, renders=clock.n, draft_s=getattr(clock, 'draft_s', None), wall_s=round(time.time() - t_begin, 1))
        rows.append(row)
        print(json.dumps(dict(take=name, label=p['label'], kind=kind, events=len(events), options=[(o['tag'], o['structure'], round(o['loss_line'], 3)) for o in outs],
                              draft_s=row['draft_s'], wall=row['wall_s'])), flush=True)
        rf = f'{a.out}/results_{a.tag or ("prof" if prof_all else "noprof")}.json'
        keep = [r for r in json.load(open(rf)) if r['take'] not in {x['take'] for x in rows}] if os.path.exists(rf) and a.only else []
        json.dump(sorted(keep + rows, key=lambda r: r['take']), open(rf, 'w'), indent=1)   # --only runs merge into the existing file
    S.close(); S48.close()


if __name__ == '__main__':
    main()
