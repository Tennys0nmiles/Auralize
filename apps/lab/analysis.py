"""Auralize Lab analysis: melody transcription and rhythm transcription for single takes.
Kept separate from the synth fitting on purpose (owner, 2026-10-05): each stage is checked on its own, playing the
result on plain instruments with no effects.

melody(x48, ...)  -> notes [{midi, t0, t1, s0?, s1?}], Strudel code on a plain piano / plain synth
rhythm(x48, ...)  -> hits  [{t, cls, vel, step?}],      Strudel code on a plain drum kit
"""
import json, os, sys
import numpy as np
from scipy.signal import resample_poly

sys.path.insert(0, '/mnt/data/Auralize/ext/render-poc')
import replicate_lines as R  # noqa: E402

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
def melody_code(notes, grid, bpm, bars, dur, synth=True):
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
    codes = {'piano': head + f'note("{pat}").s("gm_piano").n(1)'}
    if synth: codes['synth'] = head + f'note("{pat}").s("triangle").attack(0.005).decay(0.1).sustain(0.8).release(0.05)'
    return codes, pat, cps, cycles


def melody(x, bpm=None, bars=None, countin=True, latency=0.0, params=None):
    p = dict(params or {})
    for k, v in p.items():  # live-tunable knobs map onto the line pipeline's env settings
        os.environ[k] = str(v)
    xw, offset, t0 = window(x, bpm, bars, countin, latency)
    grid = bool(bpm and bars)
    # A: SOME note boundaries + our pitch + spelling (R.line_events default when SOME is installed)
    # B: our own onset-first segmentation (the previous default), shown next to A so the owner can compare them on their own voice
    segs = R.some_segments(xw, SR) if os.environ.get('LAB_SOME', '1') == '1' else None
    kind, events, vf = R.line_events(xw, SR, bpm if grid else None, bars if grid else None, offset, segments=segs if segs else False)
    notes = [e for e in events if e.get('midi') is not None]
    tuning = float(notes[0].get('tune', 0.0)) if notes else 0.0   # line_events spells the notes (tuning + key, R.spell)
    dur = len(xw) / SR - offset
    codes, pat, cps, cycles = melody_code(notes, grid, bpm, bars, dur)
    clean = lambda ns: [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in e.items()} for e in ns]
    res = dict(kind='melody', notes=clean(notes), transcriber='SOME segments + Auralize pitch' if segs else 'Auralize onset-first',
               tuning=round(tuning, 2), voiced=round(vf, 2), grid=grid, bpm=bpm, bars=bars, cps=cps, cycles=cycles,
               window_start=round(t0, 3), offset=offset, duration=round(dur, 3), codes=codes, pattern=pat)
    if segs:
        _, evb, _ = R.line_events(xw, SR, bpm if grid else None, bars if grid else None, offset, segments=False)
        evb = [e for e in evb if e.get('midi') is not None]
        cb, patb, _, _ = melody_code(evb, grid, bpm, bars, dur, synth=False)
        res['codes']['piano_b'] = cb['piano']
        res['alt'] = dict(name='onset-first (old)', notes=clean(evb), pattern=patb)
    return res, xw[int(offset * SR):]


# ------------------------------------------------------------------------------------------- rhythm
import drums as D  # noqa: E402
CLASSES = D.CLASSES
SOUND = {'kick': 'bd', 'snare': 'sd', 'hat': 'hh'}
CAL = os.environ.get('AURALIZE_LAB', '/mnt/data/Auralize/lab') + '/rhythm_examples.jsonl'   # user-corrected hits (learn from corrections, L12)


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
    if os.path.exists(CAL):
        for line in open(CAL):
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
                vel.append('[' + ' '.join(str(steps[b * 16 + i]['vel']) if (b * 16 + i) in steps else '0' for i in range(16)) + ']')
            vpat = vel[0] if bars == 1 else '<' + ' '.join(vel) + '>'
            lines.append(f's("{pat}").gain("{vpat}")')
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


def add_example(f, cls):
    os.makedirs(os.path.dirname(CAL), exist_ok=True)
    with open(CAL, 'a') as fh:
        fh.write(json.dumps(dict(f=f, cls=cls)) + '\n')


# ------------------------------------------------------------------------------------------- replicate
def replicate(x, bpm=None, bars=None, countin=True, latency=0.0, profile=None, S24=None, S48=None, nopt=3):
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
    out = []
    for r in res:
        code = RL.line_code(r['search'].st, r['u'], events, bars, bpm, kind, tuning)
        if kind == 'notes':  # keep any sustained noise bed >= 24 dB below the sound (no background static)
            code, *_ = RL.tame_noise(code, S24, bpm / 240, bars)
        y = S48.render([code], bpm / 240, 0.3, cycles=bars)[0]
        f = S24.score_audio(tid, resample_poly(y, 1, 2)) if len(y) else {'loss': 9.9}
        out.append(dict(code=code, y=y, loss=round(f['loss'], 3), structure=r['search'].st.name, simplified=r['simplified']))
    out.sort(key=lambda o: o['loss'])
    pat = RL.bar_pattern(events, bars, kind, (lambda e: note_name(e['midi'])) if kind == 'notes' else (lambda e: 'x'))
    notes = [dict(midi=e.get('midi'), s0=e.get('s0'), s1=e.get('s1'), t0=round(e['t0'], 3), t1=round(e['t1'], 3)) for e in events]
    return dict(kind='replicate', line_kind=kind, events=len(events), notes=notes, pattern=pat, bpm=bpm, bars=bars, grid=grid, tuning=round(tuning, 2),
                draft_s=getattr(clock, 'draft_s', None), excerpt=ex, options=out), xl
