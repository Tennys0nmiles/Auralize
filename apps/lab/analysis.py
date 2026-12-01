"""Auralize Lab analysis: melody transcription and rhythm transcription for single takes.
Kept separate from the synth fitting on purpose (owner, 2026-10-05): each stage is checked on its own, playing the
result on plain instruments with no effects.

melody(x48, ...)  -> notes [{midi, t0, t1, s0?, s1?}], Strudel code on a plain piano / plain synth
rhythm(x48, ...)  -> hits  [{t, cls, vel, step?}],      Strudel code on a plain drum kit
"""
import json, os, sys
import numpy as np
from scipy.signal import resample_poly

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from home import HOME  # noqa: E402
sys.path.insert(0, f'{HOME}/ext/render-poc')
import replicate_lines as R  # noqa: E402
# the default note finder (A, the Studio, Replicate): Auralize's own note model (D16; owner 2026-12-01: "if the other note
# model [is] much better then change it"). SEG_MODEL=some brings SOME back as the default (and D16 as B).
os.environ.setdefault('SEG_MODEL', 'nn')

SR = 48000
NAMES = R.NAMES


def note_name(m):
    return R.note_name(m)


def window(x, bpm, bars, countin, latency):
    """Cut the 1-bar count-in (if any) and shift by the device latency; free takes start at the first sound."""
    if bpm and bars:
        beat = 60.0 / bpm
        meta = dict(clickTimes=[0.0, 0.0, 0.0, 0.0, 4 * beat if countin else 0.0], bpm=bpm, bars=bars)
        xw, bpm, bars, t0 = R.take_window(x, meta, latency)
        return xw, 0.03, t0
    xw, _, _, t0 = R.take_window(x, {}, latency)
    return xw, 0.0, t0


# ------------------------------------------------------------------------------------------- melody
def melody_code(notes, grid, bpm, bars, dur, synth=True, porta=0.0, porta_mode='always'):
    """Strudel code for a note list on a plain piano (and a plain synth): bar-based on the grid, else @ weights."""
    if grid:
        pat = R.bar_pattern(notes, bars, 'notes', lambda e: note_name(e['midi']))
        cps = bpm / 240.0; cycles = bars; head = f'setcps({bpm}/60/4)\n'
    else:  # free timing: one cycle = the take, notes placed with @ weights on a 10 ms grid
        cps = 1.0 / max(0.2, dur); cycles = 1
        items, t = [], 0.0
        for e in notes:
            a, b = max(0.0, e['t0']), max(e['t0'] + 0.03, e['t1'])
            if a - t > 0.005: items.append(f'~@{round((a - t) * 100)}')
            items.append(f'{note_name(e["midi"])}@{max(1, round((b - a) * 100))}'); t = b
        if dur - t > 0.005: items.append(f'~@{round((dur - t) * 100)}')
        pat = ' '.join(items) if items else '~'
        head = f'setcps({cps:.4f})\n'
    cl = R.bar_clip(notes, bars) if grid and notes and 's0' in notes[0] else ''   # notes held across a bar line keep ringing
    codes = {'piano': head + f'note("{pat}"){cl}.s("gm_piano").n(1)'}
    sl = R.slide_controls(notes, bars) if grid and notes and 's0' in notes[0] else ''   # legato slides (a piano can't)
    tr = R.trill_controls(notes, bars) if grid and notes and 's0' in notes[0] else ''   # flutter ("krrr") as tremolo
    pt = R.glide_pattern(notes, bars, porta, porta_mode) if porta and porta > 0 and grid else ''   # true portamento (render-poc/src/porta.mjs)
    if synth: codes['synth'] = head + f'note("{pat}"){cl}{pt}.s("triangle"){sl if not pt else ""}{tr}.attack(0.005).decay(0.1).sustain(0.8).release(0.05)'
    return codes, pat, cps, cycles


def melody(x, bpm=None, bars=None, countin=True, latency=0.0, params=None):
    p = dict(params or {})
    for k, v in p.items():  # live-tunable knobs map onto the line pipeline's env settings
        os.environ[k] = str(v)
    xw, offset, t0 = window(x, bpm, bars, countin, latency)
    grid = bool(bpm and bars)
    # A: the default note boundaries (D16, or SOME with SEG_MODEL=some) + our pitch + spelling (R.line_events' default)
    # B: the other one, shown next to A so the owner can compare them on their own voice (onset-first if it isn't installed)
    nn = os.environ.get('SEG_MODEL', 'nn') == 'nn'
    segs = R.note_segments(xw, SR) if os.environ.get('LAB_SOME', '1') == '1' else None
    kind, events, vf = R.line_events(xw, SR, bpm if grid else None, bars if grid else None, offset, segments=segs if segs else False)
    notes = [e for e in events if e.get('midi') is not None]
    tuning = float(notes[0].get('tune', 0.0)) if notes else 0.0   # line_events spells the notes (tuning + key, R.spell)
    dur = len(xw) / SR - offset
    codes, pat, cps, cycles = melody_code(notes, grid, bpm, bars, dur, porta=float(p.get('porta') or 0), porta_mode=p.get('porta_mode', 'always'))
    clean = lambda ns: [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in e.items()} for e in ns]
    res = dict(kind='melody', notes=clean(notes), transcriber=('Auralize note model (D16)' if nn else 'SOME segments') + ' + Auralize pitch' if segs else 'Auralize onset-first',
               some_raw=[[round(a - offset, 3), round(b - offset, 3), round(m, 2) if m is not None and np.isfinite(m) else None] for a, b, m in segs] if segs else None,   # A's raw boundaries, for debugging (D16 gives no pitch: None)
               tuning=round(tuning, 2), voiced=round(vf, 2), grid=grid, bpm=bpm, bars=bars, cps=cps, cycles=cycles,
               window_start=round(t0, 3), offset=offset, duration=round(dur, 3), codes=codes, pattern=pat)
    if segs:   # B: SOME when A is D16 (if SOME is installed), D16 when A is SOME (LAB_B=nn, the default); else onset-first
        import noteseg as NS
        if nn: nb, bname = R.some_segments(xw, SR), 'SOME (the old default)'
        else: nb, bname = (NS.segments(xw, SR) if os.environ.get('LAB_B', 'nn') == 'nn' else None), 'Auralize note model (D16)'
        _, evb, _ = R.line_events(xw, SR, bpm if grid else None, bars if grid else None, offset, segments=nb if nb else False)
        evb = [e for e in evb if e.get('midi') is not None]
        cb, patb, _, _ = melody_code(evb, grid, bpm, bars, dur, synth=False)
        res['codes']['piano_b'] = cb['piano']
        res['alt'] = dict(name=bname if nb else 'onset-first (old)', notes=clean(evb), pattern=patb)
    return res, xw[int(offset * SR):]


# ------------------------------------------------------------------------------------------- rhythm
import drums as D  # noqa: E402
CLASSES = D.CLASSES
SOUND = {'kick': 'bd', 'snare': 'sd', 'hat': 'hh'}
CAL = os.environ.get('AURALIZE_LAB', f'{HOME}/lab') + '/rhythm_examples.jsonl'   # user-corrected hits (learn from corrections, L12)
import threading as _th
CTX = _th.local()   # per request: the Studio profile's own taught drum sounds (server sets CTX.cal); the Lab uses CAL


def cal_path():
    return getattr(CTX, 'cal', None) or CAL


def onsets_superflux(y22, delta=0.1, wait_s=0.07):
    """Session-2 best beatbox onset detector on AVP (SuperFlux, F50 0.93)."""
    import librosa
    HOP = 128; SR22 = 22050
    S = librosa.feature.melspectrogram(y=y22, sr=SR22, n_fft=2048, hop_length=HOP, fmin=27.5, fmax=11000, n_mels=138)
    env = librosa.onset.onset_strength(S=librosa.power_to_db(S, ref=np.max), sr=SR22, hop_length=HOP, lag=2, max_size=3)
    env = env / (env.max() + 1e-12)
    w = int(round(wait_s * SR22 / HOP))
    fr = librosa.onset.onset_detect(onset_envelope=env, sr=SR22, hop_length=HOP, delta=delta, wait=w, pre_max=int(0.03 * SR22 / HOP),
                                    post_max=int(0.03 * SR22 / HOP), pre_avg=int(0.1 * SR22 / HOP), post_avg=int(0.1 * SR22 / HOP), units='frames')
    if len(fr):
        fr = librosa.onset.onset_backtrack(fr, env)
    return librosa.frames_to_time(fr, sr=SR22, hop_length=HOP)


def load_examples():
    X, y = [], []
    if os.path.exists(cal_path()):
        for line in open(cal_path()):
            try:
                r = json.loads(line)
                if len(r['f']) == 56: X.append(r['f']); y.append(r['cls'])   # current feature set only
            except Exception:
                pass
    return np.array(X), y


def rhythm(x, bpm=None, bars=None, countin=True, latency=0.0, params=None):
    p = dict(params or {})
    xw, offset, t0 = window(x, bpm, bars, countin, latency)
    y22 = resample_poly(xw, 22050, SR)
    on = onsets_superflux(y22, delta=float(p.get('delta', 0.07)), wait_s=float(p.get('wait', 0.07)))  # delta 0.07: rhythm_bench hit F 0.938 -> 0.956
    X, y = load_examples()
    hits = []
    for t, F in zip(on, D.features_for(y22, list(on))):
        cls, how, conf = D.classify(F, X, y)
        hits.append(dict(t=round(float(t - offset), 3), cls=cls, how=how, conf=conf, level_db=round(D.level_db(F), 1),
                         f=[round(float(v), 5) for v in F]))
    for t_o, c_o in p.get('overrides', []):  # the user's corrections win (and are kept across re-analysis)
        near = [h for h in hits if abs(h['t'] - t_o) < 0.015]
        if near: near[0]['cls'] = c_o; near[0]['how'] = 'user'
    if hits:
        top = max(h['level_db'] for h in hits)
        for h in hits: h['vel'] = round(float(np.clip(1 + (h['level_db'] - top) / 30, 0.25, 1)), 2)
    grid = bool(bpm and bars)
    dur = len(xw) / SR - offset
    if grid:
        import rquant
        step = 60.0 / bpm / 4; n = bars * 16
        pos = rquant.quantise([h['t'] for h in hits], step) if hits else []   # metrical-prior Viterbi (see rquant.py)
        for h, s_ in zip(hits, pos):
            h['step'] = s_
        hits = [h for h in hits if 0 <= h['step'] < n]
        lines = kit_lines(hits, bars)
        cps = bpm / 240.0; cycles = bars; head = f'setcps({bpm}/60/4)\n'
    else:
        cps = 1.0 / max(0.2, dur); cycles = 1; head = f'setcps({cps:.4f})\n'
        lines = []
        for c in CLASSES:
            hs = [h for h in hits if h['cls'] == c]
            if not hs: continue
            items, t = [], 0.0
            for h in hs:
                if h['t'] - t > 0.005: items.append(f'~@{round((h["t"] - t) * 100)}')
                items.append(f'{SOUND[c]}@1'); t = h['t'] + 0.01
            if dur - t > 0.005: items.append(f'~@{round((dur - t) * 100)}')
            lines.append(f's("{" ".join(items)}")')
    body = lines[0] if len(lines) == 1 else ('stack(\n  ' + ',\n  '.join(lines) + '\n)' if lines else 's("~")')
    codes = {'kit': head + body}
    return dict(kind='rhythm', hits=hits, grid=grid, bpm=bpm, bars=bars, cps=cps, cycles=cycles, window_start=round(t0, 3), offset=offset,
                duration=round(dur, 3), codes=codes, n_examples=len(y)), xw[int(offset * SR):]


def kit_lines(hits, bars):
    """One s("...").gain("...") line per drum from grid hits (step = 16th index), one bar per cycle."""
    lines = []
    for c in CLASSES:
        steps = {h['step']: h for h in hits if h['cls'] == c}
        if not steps: continue
        bars_txt = []
        for b in range(bars):
            toks = [SOUND[c] if (b * 16 + i) in steps else '~' for i in range(16)]
            bars_txt.append('[' + ' '.join(toks) + ']')
        pat = bars_txt[0] if bars == 1 else '<' + ' '.join(bars_txt) + '>'
        vel = []
        for b in range(bars):
            vel.append('[' + ' '.join(str(steps[b * 16 + i].get('vel', 0.9)) if (b * 16 + i) in steps else '0' for i in range(16)) + ']')
        vpat = vel[0] if bars == 1 else '<' + ' '.join(vel) + '>'
        lines.append(f's("{pat}").gain("{vpat}")')
    return lines


def kit_code(hits, bpm, bars):
    """The whole kit code for grid hits (the beat editor re-writes a take's kit with this)."""
    lines = kit_lines(hits, bars)
    body = lines[0] if len(lines) == 1 else ('stack(\n  ' + ',\n  '.join(lines) + '\n)' if lines else 's("~")')
    return f'setcps({bpm}/60/4)\n' + body


def set_example(f, cls, src=None):
    """Like add_example, but a sound already taught from the same take (same features) is re-labelled instead of added
    again, so clicking a hit through kick -> snare -> hat leaves one example labelled hat, not three."""
    if os.path.exists(cal_path()):
        lines = open(cal_path()).read().splitlines(); hit = False
        for i, l in enumerate(lines):
            try:
                r = json.loads(l)
                if r.get('src') == src and r.get('f') == f:
                    r['cls'] = cls; lines[i] = json.dumps(r); hit = True
            except Exception:
                pass
        if hit:
            open(cal_path(), 'w').write(''.join(l + '\n' for l in lines)); return
    add_example(f, cls, src)


def add_example(f, cls, src=None):
    """src: the teach session or take the example came from, so deleting that session/take (History trash) removes it."""
    os.makedirs(os.path.dirname(cal_path()), exist_ok=True)
    with open(cal_path(), 'a') as fh:
        fh.write(json.dumps(dict(f=f, cls=cls, src=src, t=__import__('time').strftime('%Y-%m-%d %H:%M:%S'))) + '\n')


def move_examples(src, frm, to):
    """Move the examples that came from `src` between two example files (trash / restore). Returns how many."""
    if not os.path.exists(frm): return 0
    lines = open(frm).read().splitlines(); keep, gone = [], []
    for l in lines:
        try: (gone if json.loads(l).get('src') == src else keep).append(l)
        except Exception: keep.append(l)
    if gone:
        open(frm, 'w').write(''.join(l + '\n' for l in keep))
        os.makedirs(os.path.dirname(to), exist_ok=True)
        with open(to, 'a') as fh: fh.write(''.join(l + '\n' for l in gone))
    return len(gone)


def suspect_examples():
    """Taught/corrected sounds whose 3 nearest other examples mostly carry a different drum (leave-one-out).
    Returns [(line index, labelled as, looks like)]."""
    if not os.path.exists(cal_path()): return []
    rows = []
    for i, l in enumerate(open(cal_path())):
        try:
            r = json.loads(l)
            if len(r['f']) == 56: rows.append((i, r['f'], r['cls']))
        except Exception: pass
    if len(rows) < 6: return []
    m = D.model(); Z = (np.array([r[1] for r in rows]) - m['mean']) / m['scale']; y = [r[2] for r in rows]; out = []
    for k, (i, _, c) in enumerate(rows):
        d = np.sqrt(((Z - Z[k]) ** 2).sum(1)); d[k] = np.inf
        votes = [y[j] for j in np.argsort(d)[:3]]; pred = max(set(votes), key=votes.count)
        if pred != c and votes.count(pred) >= 2: out.append((i, c, pred))
    return out


# ------------------------------------------------------------------------------------------- replicate
def replicate(x, bpm=None, bars=None, countin=True, latency=0.0, profile=None, S24=None, S48=None, nopt=3, porta=0.0, porta_mode='always'):
    """Synth-target Replicate (L8) for one take: line transcription (as in the Melody tab) + 3 diverse synth patches
    fitted on a short excerpt (breath removed, noise capped for pitched takes), each rendered playing the whole line."""
    import replicate_lines as RL
    import step_b as B
    xw, offset, t0 = window(x, bpm, bars, countin, latency)
    grid = bool(bpm and bars)
    if not grid:
        dur = len(xw) / SR; bpm, bars = round(240 / max(0.5, dur), 3), 1
    kind, events, vf = RL.line_events(xw, SR, bpm, bars, offset if grid else 0.0)
    tuning = float(events[0].get('tune', 0.0)) if kind == 'notes' and events else 0.0   # spell() already rounded the notes
    clock = B.Clock(__import__('time').time())
    os.environ.setdefault('R1', '120'); os.environ.setdefault('R2', '400'); os.environ.setdefault('R3', '240')
    B.R1, B.R2, B.R3, B.NOPT = int(os.environ['R1']), int(os.environ['R2']), int(os.environ['R3']), nopt
    xs = xw[int((offset if grid else 0.0) * SR):]
    res, pl, ex = RL.fit_excerpt(S24, S48, xs, events, kind, bpm, profile, nopt, clock)
    xl = xs[:int((bars * 240 / bpm + 0.3) * SR)]
    opts = dict(mode='feat', **({'fmax': 2000} if RL.high_pitched(events, kind) else {}))
    if profile: opts['profile'] = RL.profile_for(S24, resample_poly(xl, 1, 2), profile)
    tid = f'line{__import__("time").time_ns()}'
    S24.set_target(tid, resample_poly(RL.clean_breath(xl)[0] if kind == 'notes' else xl, 1, 2), opts)
    art = RL.articulation_of(events)
    contour = RL.voice_contour(xw, SR, bpm, bars, offset if grid else 0.0, tuning) if any(e.get('slide') for e in events) else None
    def finish(ri, r):
        artic = bool(art) and ri == len(res) - 1   # option 3 = the legato / flutter version (owner 2026-10-06)
        if artic and contour:   # legato = the voice's continuous pitch line, not notes with glides
            code = RL.contour_code(r['search'].st, r['u'], contour, bars, bpm, events)
        else:
            code = RL.line_code(r['search'].st, r['u'], events, bars, bpm, kind, tuning, artic=artic, porta=porta, porta_mode=porta_mode)
        if kind == 'notes':  # keep any sustained noise bed >= 24 dB below the sound (no background static), then the
            code, *_ = RL.tame_noise(code, S24, bpm / 240, bars)   # most harmonic variant that still fits (pitch env / FM off)
            code, *_ = RL.harmonic_clean(code, S24, bpm / 240, bars, tid, events)
        y = S48.render([code], bpm / 240, 0.3, cycles=bars)[0]
        f = S24.score_audio(tid, resample_poly(y, 1, 2)) if len(y) else {'loss': 9.9}
        return dict(code=code, y=y, loss=round(f['loss'], 3), structure=r['search'].st.name, simplified=r['simplified'], articulation=art if artic else '',
                    patch=dict(struct=RL.struct_spec(r['search'].st), vals=r['search'].st.decode(r['u'])))   # for "refit" adjustments
    # the options are finished at the same time (independent; the render servers take one request at a time each)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=max(1, len(res))) as pool_:   # (not `ex`: that's the excerpt info, saved below)
        out = list(pool_.map(lambda a: finish(*a), list(enumerate(res))))
    out.sort(key=lambda o: (bool(o.get('articulation')), o['loss']))   # the articulated version stays option 3
    pat = RL.bar_pattern(events, bars, kind, (lambda e: note_name(e['midi'])) if kind == 'notes' else (lambda e: 'x'))
    notes = [dict(midi=e.get('midi'), s0=e.get('s0'), s1=e.get('s1'), t0=round(e['t0'], 3), t1=round(e['t1'], 3),
                  **({'slide': round(float(e['slide']), 3)} if e.get('slide') else {})) for e in events]   # slides: Studio's glide switch
    return dict(kind='replicate', line_kind=kind, events=len(events), notes=notes, pattern=pat, bpm=bpm, bars=bars, grid=grid, tuning=round(tuning, 2),
                draft_s=getattr(clock, 'draft_s', None), excerpt=ex, options=out), xl


def adjust_option(x, take, k, words, S24, S48, profile=None, refit=True):
    """A fitted option adjusted by words (adjust.py): "refit" re-fits the saved patch to the voice inside the limits the
    words set (replicate takes with a saved patch); otherwise the words edit the code directly. The take is analysed
    again exactly as in replicate() (deterministic), so the line, its notes and the scoring target are the same."""
    import replicate_lines as RL, step_b as B, adjust as ADJ
    o = take['options'][k - 1]; op = take.get('opts') or {}; p = op.get('params') or {}
    bpm, bars = take.get('bpm'), take.get('bars'); countin = bool(op.get('countin', True)); lat = float(op.get('latency_ms', 0)) / 1000
    porta, porta_mode = float(p.get('porta') or 0), p.get('porta_mode', 'always')
    xw, offset, t0 = window(x, bpm, bars, countin, lat)
    grid = bool(bpm and bars)
    if not grid:
        dur = len(xw) / SR; bpm, bars = round(240 / max(0.5, dur), 3), 1
    kind, events, vf = RL.line_events(xw, SR, bpm, bars, offset if grid else 0.0)
    tuning = float(events[0].get('tune', 0.0)) if kind == 'notes' and events else 0.0
    xs = xw[int((offset if grid else 0.0) * SR):]
    xl = xs[:int((bars * 240 / bpm + 0.3) * SR)]
    topts = dict(mode='feat', **({'fmax': 2000} if RL.high_pitched(events, kind) else {}))
    if profile: topts['profile'] = RL.profile_for(S24, resample_poly(xl, 1, 2), profile)
    tid = f'line{__import__("time").time_ns()}'
    S24.set_target(tid, resample_poly(RL.clean_breath(xl)[0] if kind == 'notes' else xl, 1, 2), topts)
    how, patch, simplified, structure = 'quick', None, o.get('simplified'), o.get('structure')
    if refit and o.get('patch') and not o.get('articulation'):
        os.environ.setdefault('R1', '120'); os.environ.setdefault('R2', '400'); os.environ.setdefault('R3', '240')
        B.R1, B.R2, B.R3 = int(os.environ['R1']), int(os.environ['R2']), int(os.environ['R3'])
        kw, R, protect, post = ADJ.refit_limits(RL.struct_from(o['patch']['struct']), o['patch']['vals'], words)
        r, E = RL.refit_excerpt(S24, S48, xs, events, kind, bpm, profile, B.Clock(__import__('time').time()), o['patch'], (kw, R), protect)
        code = RL.line_code(r['search'].st, r['u'], events, bars, bpm, kind, tuning, artic=False, porta=porta, porta_mode=porta_mode)
        if kind == 'notes':
            if not words.get('air', 0) > 0: code, *_ = RL.tame_noise(code, S24, bpm / 240, bars)
            if not any(words.get(w, 0) > 0 for w in ('buzz', 'swoop', 'air')):
                code, *_ = RL.harmonic_clean(code, S24, bpm / 240, bars, tid, events)
        code, _ = ADJ.quick(code, post)
        patch = dict(struct=RL.struct_spec(r['search'].st), vals=r['search'].st.decode(r['u']))
        how, simplified, structure = 'refit', r['simplified'], r['search'].st.name
    else:
        code, _ = ADJ.quick(o['code'], words)
    render = lambda c: S48.render([c], bpm / 240, 0.3, cycles=bars)[0]
    y = render(code); topped = []
    if how == 'refit':   # a word the refit undid (re-fitting the rest to the voice) gets its code edit on top
        import wordcheck as WC
        code, y, topped = WC.top_up(code, words, render(o['code']), y, render)
        topped = sorted(set(topped) | {w for w in post if w not in ADJ.REFIT_POST})   # code edits on top of the refit, kept with the option
    f = S24.score_audio(tid, resample_poly(y, 1, 2)) if len(y) else {'loss': 9.9}
    return dict(code=code, y=y, loss=round(f['loss'], 3), structure=structure, simplified=simplified, articulation=o.get('articulation', ''),
                patch=patch, adjusted_from=k, words=words, how=how, topped=topped, label=f"option {k} · {ADJ.summary(words)}" + (' (refit)' if how == 'refit' else ''))


# ------------------------------------------------------------------------------------------- sing-back tests
# Guided recordings with an answer key (owner, 2026-10-05: "my recordings were sloppy"): the Lab plays a short target
# melody or beat, the user sings/beatboxes it back over the click, and both transcribers are scored against the target.
MEL_RHYTHMS = {  # 2-bar rhythm templates in 16th steps: (start, length); levels 1-4 (1 = easy: quarters and halves only)
    1: [[(0, 4), (4, 4), (8, 8), (16, 4), (20, 4), (24, 8)],
        [(0, 8), (8, 8), (16, 4), (20, 4), (24, 8)],
        [(0, 4), (4, 4), (8, 4), (12, 4), (16, 8), (24, 8)],
        [(0, 8), (8, 4), (12, 4), (16, 8), (24, 8)]],
    2: [[(0, 4), (4, 4), (8, 4), (12, 4), (16, 4), (20, 4), (24, 8)],
        [(0, 4), (4, 2), (6, 2), (8, 4), (12, 4), (16, 8), (24, 8)],
        [(0, 8), (8, 4), (12, 4), (16, 4), (20, 4), (24, 8)],
        [(0, 2), (2, 2), (4, 4), (8, 2), (10, 2), (12, 4), (16, 4), (20, 4), (24, 8)]],
    3: [[(0, 6), (6, 2), (8, 4), (12, 4), (16, 2), (18, 2), (20, 4), (24, 8)],
        [(0, 4), (4, 4), (8, 8), (20, 2), (22, 2), (24, 8)],
        [(0, 2), (2, 2), (4, 2), (6, 2), (8, 8), (16, 4), (20, 2), (22, 2), (24, 4), (28, 4)],
        [(2, 2), (4, 4), (8, 2), (10, 6), (16, 4), (20, 4), (24, 6), (30, 2)]],
    4: [[(0, 3), (3, 3), (6, 2), (8, 2), (10, 2), (12, 4), (16, 1), (17, 1), (18, 2), (20, 4), (24, 8)],
        [(0, 2), (3, 1), (4, 2), (6, 2), (8, 4), (12, 2), (14, 2), (16, 6), (22, 2), (24, 3), (27, 5)],
        [(1, 2), (3, 3), (6, 2), (8, 4), (12, 1), (13, 1), (14, 2), (16, 4), (20, 2), (22, 2), (24, 8)]],
}
MAJOR_STEPS = [0, 2, 4, 5, 7, 9, 11]
MINOR_STEPS = [0, 2, 3, 5, 7, 8, 10]


def melody_target(seed, level, lo, hi):
    """A singable 2-bar melody in [lo, hi] (MIDI). Level 1 (easy, owner 2026-10-06 "the easier ones need to be easier"):
    quarters and halves, major key, steps of one scale note or repeats inside the first 5 scale notes, starting and
    ending on the home note. Levels 2-4: mostly steps, some leaps (up to an octave at level 4), repeated notes, a held
    last note. Returns [{s0, s1, midi}]."""
    rng = np.random.default_rng(seed)
    rhythm = MEL_RHYTHMS[level][rng.integers(len(MEL_RHYTHMS[level]))]
    if level == 1:
        tonic = int(round((lo + hi) / 2 - 3)) + int(rng.integers(-2, 3))   # degrees 1-5 around the middle of the range, varied key
        five = [tonic + st for st in MAJOR_STEPS[:5]]
        for _ in range(50):   # at least 3 different notes (a one-note "melody" tests nothing about pitch)
            i = 0; out = []
            for k, (s0, ln) in enumerate(rhythm):
                if 0 < k < len(rhythm) - 1:
                    i = int(np.clip(i + int(rng.choice([-1, 0, 1, 1])), 0, 4))
                    if k == len(rhythm) - 2: i = min(i, 2)           # no big jump back to the home note
                elif k == len(rhythm) - 1:
                    i = 0                                             # end on the home note
                out.append(dict(s0=s0, s1=s0 + ln, midi=int(five[i])))
            if len({e['midi'] for e in out}) >= 3: break
        return out
    level -= 1   # levels 2-4 are the original levels 1-3
    scale = MAJOR_STEPS if rng.random() < 0.6 else MINOR_STEPS
    tonic = int(rng.integers(int(lo), int(lo) + 5))
    pitches = sorted({tonic + 12 * o + st for o in range(-1, 3) for st in scale if lo <= tonic + 12 * o + st <= hi})
    i = int(np.argmin([abs(p - tonic - (4 if level > 1 else 2)) for p in pitches]))
    out = []
    for k, (s0, ln) in enumerate(rhythm):
        if k:
            r = rng.random()
            if r < 0.15 + 0.05 * (3 - level): mv = 0                                   # repeated note
            elif r < 0.75: mv = int(rng.choice([-2, -1, 1, 2]))                        # step
            else: mv = int(rng.choice([-4, -3, 3, 4] + ([-7, 7] if level == 3 else [])))  # leap
            i = int(np.clip(i + mv, 0, len(pitches) - 1))
        out.append(dict(s0=s0, s1=s0 + ln, midi=int(pitches[i])))
    return out


BEATS = {  # 16-step bars: K kick, S snare, H hat, . rest (one sound at a time: a voice can't do two)
    1: ['K...S...K...S...', 'K...H...S...H...', 'K...S...K.K.S...', 'K...K...S.......', 'H...H...H...H...'],   # easy: quarters
    2: ['K.H.S.H.K.H.S.H.', 'K...S...K...S...', 'K.H.S.H.K.K.S.H.', 'K..HS.H.K..HS.H.'],
    3: ['K.H.S.HKK.H.S.H.', 'K..KS.H.K.H.S..H', 'K.HHS.H.K.HHS.HH', 'K..H..S.K.K...S.'],
    4: ['K.HKS.HHK.HKS.HS', 'KH.HS.HKH.KHS.H.', 'K.H.SHH.KHK.S.HH', 'K..KS..H.KK.S.HK'],
}


def rhythm_target(seed, level, bars=2):
    rng = np.random.default_rng(seed)
    pats = [BEATS[level][rng.integers(len(BEATS[level]))] for _ in range(bars)]
    m = {'K': 'kick', 'S': 'snare', 'H': 'hat'}
    return [dict(step=b * 16 + i, cls=m[c]) for b, p in enumerate(pats) for i, c in enumerate(p) if c in m]


def target_code(kind, tgt, bpm, bars):
    head = f'setcps({bpm}/60/4)\n'
    if kind == 'melody':
        pat = R.bar_pattern([dict(e) for e in tgt], bars, 'notes', lambda e: note_name(e['midi']))
        return head + f'note("{pat}").s("gm_piano").n(1)'
    lines = []
    for c in CLASSES:
        steps = {h['step'] for h in tgt if h['cls'] == c}
        if not steps: continue
        bt = ['[' + ' '.join(SOUND[c] if b * 16 + i in steps else '~' for i in range(16)) + ']' for b in range(bars)]
        lines.append(f's("{bt[0] if bars == 1 else "<" + " ".join(bt) + ">"}")')
    return head + ('stack(\n  ' + ',\n  '.join(lines) + '\n)' if len(lines) > 1 else lines[0])


def score_melody(notes, tgt):
    """Against the target: right 16th step, right step + pitch (octave-invariant: the singer may pick another octave),
    note-sequence accuracy. Returns a dict, or None if there are no notes."""
    if not notes: return dict(step_F=0.0, stepP_F=0.0, seq=0.0, n=0, n_target=len(tgt), octave=0)
    T = {e['s0']: e['midi'] for e in tgt}
    best = None
    for o in (-24, -12, 0, 12, 24):
        on = sum(1 for e in notes if e.get('s0') in T)
        ex = sum(1 for e in notes if T.get(e.get('s0')) == e['midi'] + o)
        a, b = [e['midi'] for e in tgt], [e['midi'] + o for e in notes]
        d = np.zeros((len(a) + 1, len(b) + 1), int); d[:, 0] = range(len(a) + 1); d[0, :] = range(len(b) + 1)
        for i in range(1, len(a) + 1):
            for j in range(1, len(b) + 1):
                d[i, j] = min(d[i - 1, j] + 1, d[i, j - 1] + 1, d[i - 1, j - 1] + (a[i - 1] != b[j - 1]))
        r = dict(step_F=round(2 * on / (len(tgt) + len(notes)), 3), stepP_F=round(2 * ex / (len(tgt) + len(notes)), 3),
                 seq=round(1 - d[-1, -1] / max(1, len(a)), 3), n=len(notes), n_target=len(tgt), octave=-o)
        if best is None or r['stepP_F'] > best['stepP_F']: best = r
    return best


def score_rhythm(hits, tgt):
    T = {h['step']: h['cls'] for h in tgt}
    est = {}
    for h in hits:
        if 'step' in h: est.setdefault(h['step'], h['cls'])
    on = sum(1 for s in est if s in T); ex = sum(1 for s, c in est.items() if T.get(s) == c)
    f = lambda m: round(2 * m / max(1, len(T) + len(est)), 3)
    return dict(hit_F=f(on), exact_F=f(ex), drum_acc=round(ex / max(1, on), 3), n=len(est), n_target=len(T))
