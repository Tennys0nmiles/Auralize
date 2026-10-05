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


def line_events(xw, sr, bpm, bars, offset):
    """Notes (pitched) or hits (unpitched) over the whole window, times in s from the grid start."""
    from scipy.signal import resample_poly as rp
    y16 = rp(xw, 1, 3)
    if os.environ.get('PITCH', 'pyin') == 'pyin':  # probabilistic YIN: fewer octave/pitch errors on hums
        import librosa
        f0, voiced, _ = librosa.pyin(y16, fmin=60, fmax=1000, sr=16000, frame_length=1024, hop_length=256)
        f0 = np.where(voiced, f0, np.nan)
    else:
        f0, voiced = F.yin_f0(y16, 16000, thresh=0.25)  # lenient: low breathy 'dum's still get a pitch
    st = T.octave_fix(12 * np.log2(np.where(voiced, f0, np.nan) / 440) + 69)
    t = np.arange(len(f0)) * 256 / 16000
    fl, lh = int(0.02 * sr), int(0.005 * sr)
    e = np.array([np.mean(xw[i:i + fl] ** 2) for i in range(0, max(1, len(xw) - fl), lh)]) + 1e-12
    ldb = 10 * np.log10(e / e.max()); env_t = np.arange(len(ldb)) * lh / sr + fl / (2 * sr)
    vfrac = float(np.mean(voiced[(ldb[np.minimum(len(ldb) - 1, (t * sr / lh).astype(int))] > -30)])) if len(voiced) else 0
    events = []
    if vfrac > 0.35:
        # onset-first: every re-articulation (loudness rise) starts a note; pitch steps inside a sounding stretch
        # (plateau segmentation) also start one. Each note's pitch = median of its voiced frames.
        bounds = [a for a in loud_onsets(ldb, lh / sr, rise=float(os.environ.get('ONSET_RISE', 12)), gap=float(os.environ.get('ONSET_GAP', 0.1)))]
        for m, a, b in T.segment_notes(st, voiced, t, ldb, env_t, min_plateau=0.06):
            bounds.append(a)
        bounds = sorted(bounds); merged = []
        for b0 in bounds:
            if not merged or b0 - merged[-1] > 0.06: merged.append(b0)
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
            if os.environ.get('MIDPITCH', '1') == '1' and sel.sum() >= 5:
                idx = np.where(sel)[0]; idx = idx[len(idx) // 5: len(idx) - len(idx) // 5]
                sel = np.zeros_like(sel); sel[idx] = True
            # a sounding note without a usable pitch keeps the rhythm: it borrows the nearest voiced pitch
            midi = float(np.median(sm[sel])) if sel.sum() >= 2 else None
            events.append(dict(midi=midi, t0=a - offset, t1=end - offset))
        # merge neighbours on the same pitch (< 0.5 st apart, touching) unless the voice re-articulates between
        # them (a loudness dip > MERGE_DIP dB below both): vibrato / loudness wobble must not split a note
        if os.environ.get('MERGE', '1') == '1':
            dipdb = float(os.environ.get('MERGE_DIP', 9)); out = []
            for e in events:
                if out and out[-1]['midi'] is not None and e['midi'] is not None and abs(out[-1]['midi'] - e['midi']) < 0.5 and e['t0'] - out[-1]['t1'] < 0.04:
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
                if out and e['t1'] - e['t0'] < mn and e['t0'] - out[-1]['t1'] < 0.04:
                    out[-1]['t1'] = e['t1']; continue
                out.append(e)
            events = out
        voiced_m = [(e['t0'], e['midi']) for e in events if e['midi'] is not None]
        for e in events:
            if e['midi'] is None:
                e['midi'] = min(voiced_m, key=lambda q: abs(q[0] - e['t0']))[1] if voiced_m else float(np.nanmedian(st))
        kind = 'notes'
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
    if bpm:  # quantise to 16ths, after aligning the grid phase to this take's onsets (+-80 ms)
        step = 60 / bpm / 4; nsteps = bars * 16
        ons = np.array([ev['t0'] for ev in events])
        if len(ons):
            shifts = np.arange(-0.08, 0.0801, 0.005)
            cost = [np.sum(np.abs((ons - sh) / step - np.round((ons - sh) / step))) for sh in shifts]
            sh = float(shifts[int(np.argmin(cost))])
            for ev in events: ev['t0'] -= sh; ev['t1'] -= sh
        q = []
        for ev in events:
            s0 = int(round(ev['t0'] / step)); s1 = max(s0 + 1, int(round(ev['t1'] / step)))
            if 0 <= s0 < nsteps:
                q.append(dict(ev, s0=s0, s1=min(s1, nsteps)))
        q.sort(key=lambda e: e['s0'])
        for i in range(len(q) - 1):  # no overlaps
            q[i]['s1'] = min(q[i]['s1'], q[i + 1]['s0']) if q[i + 1]['s0'] > q[i]['s0'] else q[i]['s1']
        events = [e for e in q if e['s1'] > e['s0']]
        # drop duplicates on the same step
        dedup = []
        for e in events:
            if dedup and dedup[-1]['s0'] == e['s0']: continue
            dedup.append(e)
        events = dedup
    return kind, events, vfrac


def clean_breath(x, sr=48000, atten_db=-40.0):
    """Pitched takes only: silence breath / background between voiced notes before scoring, so the search does not
    reproduce it as a noise bed. Keeps 40 ms around voiced regions (consonant attacks, releases) and loud unvoiced
    sounds (> -10 dB re peak: deliberate consonants). Returns (cleaned audio, fraction of frames silenced)."""
    import librosa
    y16 = resample_poly(x, 1, 3)
    f0, vo, _ = librosa.pyin(y16, fmin=60, fmax=1000, sr=16000, frame_length=1024, hop_length=160)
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


def line_code(st, u, events, bars, bpm, kind, tuning):
    """Whole-line Strudel: the option's patch with the line's notes/hits as bar patterns."""
    base = st.code(u, 60.0)
    v = st.decode(u)
    det = v.get('detune', 0.0) + tuning
    if kind == 'notes':
        pat = bar_pattern(events, bars, kind, lambda e: note_name(e['midi']))
        base = re.sub(r'note\((?:"[^"]*"|[0-9.]+)\)', f'note("{pat}")' + (f'.add(note({det:.2f}))' if abs(det) >= 0.05 else ''), base, count=1)
    rhythm = bar_pattern(events, bars, kind, lambda e: 'x')
    base = re.sub(r's\("(white|pink)(@[^"]*)?[^"]*"\)', lambda m: f's("{rhythm.replace("x", m.group(1))}")', base)
    return f'setcps({bpm}/60/4)\n' + base


def fit_excerpt(S, S48, xw, events, kind, bpm, profile, nopt, clock, hint=None):
    """Pick an excerpt (<= 2.5 s) around the most typical note/hit; fit with the excerpt's own notes."""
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
    _, info = F.analyse(xe, fast=True)
    info['on'] = 0.0; info['off'] = dur
    pl = T.plan(xe, sr, info, F.yin_f0)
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
    if kind == 'notes' and pl['pitched'] and not (hint and hint.get('noisiness') in ('some', 'noisy')):
        structs = [s.variant(ranges=dict(s.ranges, ng=(0.0, 0.12), nz=(0.0, 0.08))) if s.tone else s for s in structs]
    opts = dict(mode='feat')
    if profile:
        opts['profile'] = profile_for(S, x24, profile)
    tid = f'ex{time.time_ns()}'
    S.set_target(tid, x24, opts)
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
    res = []
    for oi, o in enumerate(options):
        if oi == 0:
            o.S = S48; o.best = (np.inf, o.best[1], None)
            o.lm(B.R3)
        else:
            o.lm(B.R3 // 3)
        f_s, u_s, applied = B.simplify(o, protect=protect)
        res.append(dict(search=o, u=u_s, loss_excerpt=f_s, simplified=applied, descriptor=D.get(id(o)) or B.describe(o)))
    return res, pl, dict(t_start=t_start, dur=dur, n_events=len(ex_ev), breath_silenced=round(breath_frac, 3))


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
            cands.append(st.variant(ranges=dict(st.ranges, cut=(60, max(80, v['cut'] / 3)))))     # darker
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
    return ok[:n], D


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
    K = int(os.environ.get('K', 4))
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
        tuning = 0.0
        if kind == 'notes' and events:
            devs = [e['midi'] - round(e['midi']) for e in events]; tuning = float(np.median(devs))
            for e in events: e['midi'] = round(e['midi'] - tuning)
        hint = hints_all.get(name)
        res, pl, ex = fit_excerpt(S, S48, xw[int(offset * 48000):], events, kind, bpm, prof_all, B.NOPT, clock, hint=hint)
        # whole-line render + score per option
        xl = xw[int(offset * 48000):int((offset + bars * 240 / bpm + 0.3) * 48000)]
        xl24 = resample_poly(clean_breath(xl)[0] if kind == 'notes' else xl, 1, 2)
        opts = dict(mode='feat')
        if prof_all: opts['profile'] = profile_for(S, xl24, prof_all)
        S.set_target(name, xl24, opts)
        cps = bpm / 240; outs = []
        for r in res:
            code = line_code(r['search'].st, r['u'], events, bars, bpm, kind, tuning)
            y48 = S48.render([code], cps, 0.3, cycles=bars)[0]
            f_line = S.score_audio(name, resample_poly(y48, 1, 2))
            outs.append(dict(code=code, y=y48, loss_line=f_line['loss'], parts=f_line.get('parts'), loss_excerpt=r['loss_excerpt'],
                             structure=r['search'].st.name, simplified=r['simplified'], descriptor={k: round(v, 3) for k, v in r['descriptor'].items()}))
        if hint and hint.get('words'):  # the owner-picked library patch for each hinted word, playing this line
            pat = bar_pattern(events, bars, kind, lambda e: note_name(e['midi'])) if kind == 'notes' else bar_pattern(events, bars, kind, lambda e: 'c3')
            for w, lc in H.library_codes(hint['words'][:1], f'note("{pat}")'):
                code = f'setcps({bpm}/60/4)\n' + lc
                y48 = S48.render([code], cps, 0.3, cycles=bars)[0]
                if len(y48):
                    f_line = S.score_audio(name, resample_poly(y48, 1, 2))
                    outs.append(dict(code=code, y=y48, loss_line=f_line['loss'], parts=f_line.get('parts'), loss_excerpt=None,
                                     structure=f'library:{w}', simplified=[], descriptor={}))
        outs.sort(key=lambda o: o['loss_line'])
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
        json.dump(rows, open(f'{a.out}/results_{a.tag or ("prof" if prof_all else "noprof")}.json', 'w'), indent=1)
    S.close(); S48.close()


if __name__ == '__main__':
    main()
