"""Auralize Lab: a local app for checking each stage on its own, with built-in feedback (owner, 2026-10-05).
  python3 apps/lab/server.py [port=8770]   ->  http://127.0.0.1:8770
Melody: record -> transcribed notes shown as a piano roll and played on a plain piano / plain synth (no effects).
Rhythm: record -> hits on a grid, played on a plain drum kit; click a hit to correct its drum (learned from).
All takes, results and feedback are saved under <AURALIZE_HOME>/lab/ (feedback.jsonl; home.py). Binds to 127.0.0.1 only.
"""
import io, json, os, re, sys, threading, time, traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
import numpy as np, soundfile as sf
from scipy.signal import resample_poly

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from home import HOME           # noqa: E402
sys.path.insert(0, f'{HOME}/ext/render-poc')
import analysis as A          # noqa: E402
import instruments as I       # noqa: E402
import adjust as ADJ          # noqa: E402
import fastfit as F           # noqa: E402

LAB = os.environ.get('AURALIZE_LAB', f'{HOME}/lab')
# the shipped instrument-matching baseline (base_calibrations), <dir>/calib/*.json like a Lab's; '' turns it off (tests)
BASELINE = os.environ.get('AURALIZE_BASELINE', f'{HOME}/baseline')
PROFILE = os.environ.get('AURALIZE_PROFILE', f'{HOME}/recordings/owner-20261005-0608/profile.json')
os.makedirs(f'{LAB}/takes', exist_ok=True); os.makedirs(f'{LAB}/renders', exist_ok=True)
SAFE = re.compile(r'^[A-Za-z0-9_.-]{1,120}$')
LOCK = threading.Lock()
RENDER = None
SCORE24 = None


MAKE_LOCK = threading.Lock()
# ---- profiles (Studio): "me" is the owner's data (this Lab folder); others (e.g. "guest") live in LAB/profiles/<id>.
# Each request sets the profile from ?p=; Lab pages never send it, so the Lab is always "me".
CTX = threading.local()


def pid():
    return getattr(CTX, 'pid', 'me')


def pdir(p=None):
    p = p or pid()
    if p == 'me': return LAB
    d = f'{LAB}/profiles/{p}'; os.makedirs(d, exist_ok=True); return d


def voice_profile_path():
    return PROFILE if pid() == 'me' else f'{pdir()}/voice.json'


def voice_profile():
    """The voice calibration used by matching / Replicate, if it has the references they need (a guest's first-use
    setup may have been partly skipped)."""
    try: v = json.load(open(voice_profile_path()))
    except Exception: v = None
    if pid() == 'me' and os.path.exists(f'{LAB}/voice_studio.json'):   # the owner re-ran the setup: those values win
        try:
            st = json.load(open(f'{LAB}/voice_studio.json')); v = json.loads(json.dumps(v or {}))
            for k, val in st.items():
                if isinstance(val, dict): v.setdefault(k, {}).update(val)
                elif k not in ('user', 'created', 'note'): v[k] = val
        except Exception: pass
    if not v: return None
    ok = all(k in (v.get('alpha_db') or {}) for k in ('ooh', 'eee')) and all(k in (v.get('log_flatness') or {}) for k in ('mmm', 'hhh'))
    return v if ok else None


def studio_profile():
    """pdir/profile.json: name, whether the first-use setup was done, headphones. "me" starts set up (the Lab data)."""
    try: d = json.load(open(f'{pdir()}/profile.json'))
    except Exception: d = {}
    d.setdefault('name', 'me' if pid() == 'me' else pid()); d.setdefault('onboarded', pid() == 'me'); d.setdefault('headphones', None)
    return d


def update_voice(**kw):
    """Merge first-use measurements into this profile's voice.json (never the owner's calibration file)."""
    if pid() == 'me': path = f'{LAB}/voice_studio.json'
    else: path = voice_profile_path()
    try: v = json.load(open(path))
    except Exception: v = dict(user=pid(), created=time.strftime('%Y-%m-%d %H:%M'), note='first-use setup in the Studio')
    for k, val in kw.items():
        if isinstance(val, dict): v.setdefault(k, {}).update(val)
        else: v[k] = val
    json.dump(v, open(path, 'w'), indent=1)
    return v


def set_profile(q):
    p = q.get('p') or 'me'
    if p != 'me' and not re.match(r'^[a-z0-9_-]{1,32}$', p): p = 'me'
    CTX.pid = p; A.CTX.cal = f'{pdir(p)}/rhythm_examples.jsonl' if p != 'me' else None
    return p   # never start a render server twice (each is several Chromium pages)


def scorer():
    global SCORE24
    with MAKE_LOCK:
        if SCORE24 is None:
            SCORE24 = F.ScoreServer(k=int(os.environ.get('LAB_PAGES', 3)), sr=24000, nice=5)
    return SCORE24


def renderer():
    # thread-safe per request (fastfit.ScoreServer._call), so playback renders (Track / Studio loop) needn't wait for
    # a running analysis: they don't take LOCK, which guards the analyses' process-wide settings (os.environ knobs)
    global RENDER
    with MAKE_LOCK:
        if RENDER is None:
            RENDER = F.ScoreServer(k=2, sr=48000, nice=5)
            RENDER.samples('http://localhost:7357/samples/uzu-drumkit/strudel.local.json')
            RENDER.rec_done = set(); _render = RENDER.render
            def render(codes, *a, **kw):   # plain recordings (Audio layers) are samples: loaded before the first render using them
                ensure_rec(codes); return _render(codes, *a, **kw)
            RENDER.render = render
    return RENDER


# ---- Audio layers (Studio): a plain recording, cut to its bars on the beat grid and played as a sample (s("rec_...")).
# The clips live where the render pages can load them (browser-renderer serves render-poc/ at http://localhost:7357/).
REC_DIR = f'{HOME}/ext/render-poc/samples/rec'
REC_RE = re.compile(r'\brec_(\d{8}_\d{6}_audio)\b')


def rec_name(tid):
    return 'rec_' + tid.replace('-', '_')


def write_rec(tid):
    """The take from bar 1 (after the count-in, shifted by the device latency) for exactly its bars, with short fades.
    Returns (clip, sample rate)."""
    r = json.load(open(f'{LAB}/takes/{tid}.json')); o = r.get('opts') or {}
    y, sr = sf.read(f'{LAB}/takes/{tid}.wav', always_2d=True); x = y.mean(1); x = resample_poly(x, 48000, sr) if sr != 48000 else x
    beat = 60.0 / float(r['bpm']); n = int(round(int(r['bars']) * 4 * beat * 48000))
    i0 = int(round(((4 * beat if o.get('countin', True) else 0.0) + float(o.get('latency_ms', 0)) / 1000) * 48000))
    clip = np.zeros(n); seg = x[max(0, i0):max(0, i0) + n - max(0, -i0)]; clip[max(0, -i0):max(0, -i0) + len(seg)] = seg
    fi, fo = int(0.004 * 48000), int(0.015 * 48000)
    clip[:fi] *= np.linspace(0, 1, fi); clip[-fo:] *= np.linspace(1, 0, fo)
    pk = float(np.max(np.abs(clip))) if len(clip) else 0.0
    clip = clip / pk * 0.7 if pk > 1e-6 else clip   # about the level of a sound at full gain in the engine
    os.makedirs(REC_DIR, exist_ok=True); sf.write(f'{REC_DIR}/{tid}.wav', clip.astype(np.float32), 48000)
    return clip, 48000


def ensure_rec(codes):
    need = {m for c in codes for m in REC_RE.findall(c)} - RENDER.rec_done
    if not need: return
    mp = {}
    for k in need:
        tid = k.replace('_', '-')
        try:
            if not os.path.exists(f'{REC_DIR}/{tid}.wav'): write_rec(tid)
            mp['rec_' + k] = f'{tid}.wav'
        except Exception: traceback.print_exc()
    if mp: RENDER.samples(mp, 'http://localhost:7357/samples/rec/'); RENDER.rec_done |= set(mp)


def run_audio(tid, bpm, bars, t0):
    """Audio: keep the recording itself (no notes, no instrument): one sample a loop of its bars long."""
    clip, sr = write_rec(tid)
    hop = max(1, len(clip) // 240); env = [round(float(np.sqrt(np.mean(clip[i:i + hop] ** 2))), 4) for i in range(0, len(clip) - hop + 1, hop)]
    code = f'setcps({bpm}/60/4)\ns("{rec_name(tid)}").slow({bars})'
    norm_write(f'{LAB}/renders/{tid}_orig.wav', clip)
    pk = float(np.max(np.abs(clip))) if len(clip) else 0.0
    return dict(code=code, codes={'audio': code}, env=env, silent=bool(max(env or [0]) < 0.01), sample=rec_name(tid),
                files={'orig': f'{tid}_orig.wav'}, cps=bpm / 240, cycles=bars, analysis_s=round(time.time() - t0, 2), render_s=0.0, peak=round(pk, 3))


def profile_latency_ms():
    for path in (f'{LAB}/voice_studio.json', PROFILE):   # the Studio setup's "ta" timing, else the calibration profile's
        try:
            v = int(json.load(open(path)).get('timing', {}).get('offset_ms') or 0)
            if v: return v
        except Exception: pass
    return 0


def timing_calibration(min_takes=3):
    """Latency measured from the owner's sing-backs marked "sang it right": per take, the median offset of each
    transcriber's note starts from the answer key, averaged over A and B (singers put the vowel on the beat: A's model
    onsets sit on it, B's loudness onsets slightly before), then the median over takes, added to the latency that take
    was recorded with. (2026-10-06: A +105 ms, B +55 ms late at 230 ms -> about 310 ms.)"""
    if not os.path.exists(f'{LAB}/feedback.jsonl'): return None
    fb = {}
    for line in open(f'{LAB}/feedback.jsonl'):
        try: r = json.loads(line); fb[r['id']] = r
        except Exception: pass
    est = []
    for tid, r in fb.items():
        if not (r.get('test') and r.get('verdict') == 'right' and r.get('mode') == 'melody'): continue
        try: t = json.load(open(f'{LAB}/takes/{tid}.json'))
        except Exception: continue
        step = 60 / t['bpm'] / 4; T = sorted(e['s0'] for e in t['test']['target']); meds = []
        for notes in (t.get('notes') or [], (t.get('alt') or {}).get('notes') or []):
            offs = [n['t0'] - min(T, key=lambda q: abs(q * step - n['t0'])) * step for n in notes]
            offs = [d for d in offs if abs(d) < 0.3]
            if offs: meds.append(float(np.median(offs)))
        if meds: est.append(t['opts'].get('latency_ms', 0) / 1000 + float(np.mean(meds)))
    if len(est) < min_takes: return None
    return dict(latency_ms=int(round(1000 * float(np.median(est)))), takes=len(est))


def default_latency_ms():
    if pid() != 'me':   # measured in the profile's first-use setup (even if its voice steps were skipped); else a typical laptop round trip
        try: v = json.load(open(voice_profile_path()))
        except Exception: v = {}
        return int((v.get('timing') or {}).get('offset_ms') or 200)
    c = timing_calibration()
    return c['latency_ms'] if c else profile_latency_ms()


def norm_write(path, y):
    pk = float(np.max(np.abs(y))) if len(y) else 0.0
    sf.write(path, (y / (pk + 1e-9) * 0.5 if pk > 0 else y).astype(np.float32), 48000)


def f0_track(xw):
    import librosa
    y16 = resample_poly(xw, 1, 3)
    import replicate_lines as RL
    f0, v = RL.pyin_adaptive(y16, hop=320)  # up to ~1 kHz, 2.1 kHz for whistles
    t = np.arange(len(f0)) * 320 / 16000
    return [[round(float(a), 3), round(float(69 + 12 * np.log2(b / 440)), 2)] for a, b, ok in zip(t, f0, v) if ok and b > 0]


def run(tid, mode, opts):
    """Analyse a stored take and render its plain playback. Returns the result dict (also saved as JSON)."""
    y, sr = sf.read(f'{LAB}/takes/{tid}.wav', always_2d=True)
    x = y.mean(1); x = resample_poly(x, 48000, sr) if sr != 48000 else x
    bpm = float(opts.get('bpm') or 0) or None; bars = int(opts.get('bars') or 0) or None
    countin = bool(int(opts.get('countin', 1))); lat = float(opts.get('latency_ms', default_latency_ms())) / 1000.0
    params = opts.get('params') or {}
    t0 = time.time()
    if mode == 'instrument':
        return run_instrument(tid, x, bpm, bars, countin, lat, params, opts, t0)
    if mode == 'audio':
        if not (bpm and bars): raise ValueError('a plain recording needs a tempo and a length in bars')
        res = dict(id=tid, mode=mode, bpm=bpm, bars=bars, grid=True,
                   opts=dict(bpm=bpm, bars=bars, countin=countin, latency_ms=round(lat * 1000), params=params))
        json.dump(res, open(f'{LAB}/takes/{tid}.json', 'w'), indent=1)   # write_rec reads the timing from it
        res.update(run_audio(tid, bpm, bars, t0))
        if pid() != 'me': res['profile'] = pid()
        json.dump(res, open(f'{LAB}/takes/{tid}.json', 'w'), indent=1)
        return res
    if mode == 'replicate':
        prof = None
        if int(opts.get('profile', 1)):
            prof = voice_profile()
        res, xl = A.replicate(x, bpm, bars, countin, lat, prof, scorer(), renderer(), porta=float(params.get('porta') or 0), porta_mode=params.get('porta_mode', 'always'))
        res['analysis_s'] = round(time.time() - t0, 2)
        files = {'orig': f'{tid}_orig.wav'}; norm_write(f'{LAB}/renders/{tid}_orig.wav', xl)
        for i, o in enumerate(res['options']):
            if len(o['y']):
                norm_write(f'{LAB}/renders/{tid}_opt{i + 1}.wav', o['y']); files[f'opt{i + 1}'] = f'{tid}_opt{i + 1}.wav'
            del o['y']
        res['codes'] = {f'option {i + 1}': o['code'] for i, o in enumerate(res['options'])}
        if pid() != 'me': res['profile'] = pid()
        res.update(id=tid, mode=mode, files=files, render_s=0.0,
                   opts=dict(bpm=bpm, bars=bars, countin=countin, latency_ms=round(lat * 1000), profile=bool(prof), params=params))
        json.dump(res, open(f'{LAB}/takes/{tid}.json', 'w'), indent=1)
        return res
    if mode == 'melody':
        res, xw = A.melody(x, bpm, bars, countin, lat, params)
        res['f0'] = f0_track(xw)
    else:
        res, xw = A.rhythm(x, bpm, bars, countin, lat, params)
    res['analysis_s'] = round(time.time() - t0, 2)
    S = renderer()
    files = {'orig': f'{tid}_orig.wav'}
    norm_write(f'{LAB}/renders/{tid}_orig.wav', xw)
    t1 = time.time()
    for name, code in res['codes'].items():
        yr = S.render([code], res['cps'], 1.0, cycles=res['cycles'])[0]
        if len(yr):
            norm_write(f'{LAB}/renders/{tid}_{name}.wav', yr); files[name] = f'{tid}_{name}.wav'
            # a mix of your take and the transcription, to hear them against each other
            n = min(len(yr), len(xw))
            if n:
                mix = 0.5 * xw[:n] / (np.max(np.abs(xw[:n])) + 1e-9) + 0.5 * yr[:n] / (np.max(np.abs(yr[:n])) + 1e-9)
                norm_write(f'{LAB}/renders/{tid}_{name}_mix.wav', mix); files[f'{name}_mix'] = f'{tid}_{name}_mix.wav'
    res['render_s'] = round(time.time() - t1, 2)
    res.update(id=tid, mode=mode, opts=dict(bpm=bpm, bars=bars, countin=countin, latency_ms=round(lat * 1000), params=params, target=opts.get('target')), files=files)
    if pid() != 'me': res['profile'] = pid()
    tg = opts.get('target')
    if tg and SAFE.match(tg) and os.path.exists(f'{LAB}/targets/{tg}.json'):  # sing-back test: score against the answer key
        t = json.load(open(f'{LAB}/targets/{tg}.json'))
        if mode == 'melody':
            res['test'] = dict(target=t['target'], A=A.score_melody(res['notes'], t['target']),
                               B=A.score_melody(res['alt']['notes'], t['target']) if res.get('alt') else None)
        else:
            res['test'] = dict(target=t['target'], A=A.score_rhythm(res['hits'], t['target']))
        files['target'] = t['file']
    json.dump(res, open(f'{LAB}/takes/{tid}.json', 'w'), indent=1)
    return res


def voice_range():
    try:
        r = json.load(open(voice_profile_path())).get('range_midi')
        if r: return (float(r[0]), float(r[1]))
    except Exception: pass
    return (45.0, 64.0)


def base_calibrations():
    """The instrument-matching baseline: the owner's Calibrate imitations (not their picks). The copy shipped with the
    repo (BASELINE, from setup/assets) for every profile, and for other profiles the live calibrations of whoever runs
    this Lab on top (on the owner's laptop: the owner's own). The 'me' profile has its own calibrations as its own."""
    out = dict(I.load_calibrations(BASELINE)) if BASELINE else {}
    if pid() != 'me': out.update(I.load_calibrations(LAB))
    for n, c in list(out.items()):
        us = [u for u in c.get('units') or [] if u and not u.get('from_pick')]
        if us: out[n] = dict(c, units=us)
        else: del out[n]
    return out


def how_ranked(b):
    """Why an instrument was suggested: the user's own examples, the owner's baseline, or the sound match alone."""
    if not b or b[0] <= 0: return 'sound match'
    return 'your calibration' if b[2] == 'own' else 'calibration'


def run_instrument(tid, x, bpm, bars, countin, lat, params, opts, t0):
    """Instrument matcher: transcribe the line (Melody tab's A), rank the candidate presets (category / specific picks /
    all) by the sound-unit matcher, boosted where the take is close to this user's own examples of a preset (or, for a
    preset they have none of, the owner's Calibrate imitations), then play the top 3 on the line."""
    import match as M
    res, xw = A.melody(x, bpm, bars, countin, lat, params)
    allp = {p['name']: p for p in I.presets()}
    picks = [n for n in (opts.get('picks') or []) if n in allp]
    cat = opts.get('category') or ''
    if cat == 'favorites':   # the profile's starred sounds, each playing this line
        return run_favorites(tid, x, bpm, bars, countin, lat, params, opts, t0)
    cands = picks or [n for n, p in allp.items() if not cat or p['category'] == cat]
    vu, units, spread = M.take_units(xw, scorer())
    prof = voice_profile()
    ru = [(sc, name) for sc, name, *_ in M.rank_unit(vu, prof, melodic=False) if name in cands]
    calibs = I.load_calibrations(pdir())   # this profile's instrument calibrations (own imitations, picks)
    base = base_calibrations()
    tu = I.take_note_units(xw, res['notes'], scorer())   # kept with the take: a pick later teaches the matcher (learn_pick)
    # every candidate scores by its sound-match rank; a calibrated one gains up to one top rank's worth, only as far as
    # the take is close to this user's own examples of it, or a smaller share for the owner's (instruments.calibrated_boosts)
    boosts = I.calibrated_boosts(tu, calibs, cands, base)
    score = {}
    for i, (_, n) in enumerate(ru): score.setdefault(n, 1.0 / (10 + i))
    for n in cands: score.setdefault(n, 0.0)
    for n, (b, *_) in boosts.items(): score[n] += 0.1 * b
    order = sorted(score, key=lambda n: -score[n])
    if not cat and not picks:   # no category chosen: the best instrument of each of the 3 best categories (owner liked
        top, seen_c = [], set()  # "all three good options and from diff categories")
        for n in order:
            if allp[n]['category'] not in seen_c: top.append(n); seen_c.add(allp[n]['category'])
            if len(top) == 3: break
    else:
        top = order[:3]
    S = renderer(); files = {'orig': f'{tid}_orig.wav'}; norm_write(f'{LAB}/renders/{tid}_orig.wav', xw)
    head = res['codes']['piano'].split('\n')[0]; pat = res['pattern']; options = []
    for i, name in enumerate(top):
        code = f'{head}\nnote("{pat}"){A.R.bar_clip(res["notes"], res["bars"]) if res.get("grid") else ""}.s("{name}").n({allp[name]["n"]})'
        y = S.render([code], res['cps'], 1.0, cycles=res['cycles'])[0]
        if len(y):
            norm_write(f'{LAB}/renders/{tid}_opt{i + 1}.wav', y); files[f'opt{i + 1}'] = f'{tid}_opt{i + 1}.wav'
        options.append(dict(name=name, label=allp[name]['label'], category=allp[name]['category'], code=code,
                            how=how_ranked(boosts.get(name)), structure=allp[name]['label']))
    if pid() != 'me': res['profile'] = pid()
    res['units'] = [{k: (round(float(v), 5) if isinstance(v, (float, np.floating)) else v) for k, v in u_.items()} for u_ in tu]
    res.update(mode='instrument', id=tid, options=options, files=files, codes={o['label']: o['code'] for o in options},
               candidates=len(cands), category=cat, picks=picks, calibrated=sum(1 for n in cands if n in calibs),
               baseline=sum(1 for n in cands if n in base and n not in calibs),
               boosts={n: [round(b_, 2), round(d_, 1), src] for n, (b_, d_, src) in sorted(boosts.items(), key=lambda kv: kv[1][1])},
               ranking=[n for n in order[:10]], analysis_s=round(time.time() - t0, 2), render_s=0.0,
               opts=dict(bpm=bpm, bars=bars, countin=countin, latency_ms=round(lat * 1000), params=params, category=cat, picks=picks))
    json.dump(res, open(f'{LAB}/takes/{tid}.json', 'w'), indent=1, default=float)
    return res


# ------------------------------------------------------------------ track: layers from any result, played together
def load_track():
    try: return json.load(open(f'{pdir()}/track.json'))
    except Exception: return dict(bpm=90, layers=[])


def save_track(t):
    json.dump(t, open(f'{pdir()}/track.json', 'w'), indent=1)


def layer_from_take(tid, which):
    """The Strudel code of one playable result of a take: melody piano/synth/piano_b, rhythm kit, replicate or
    instrument option N."""
    r = json.load(open(f'{LAB}/takes/{tid}.json')); mode = r['mode']; which = (which or '').replace('_mix', '')
    if mode in ('replicate', 'instrument'):
        k = int(which[3:]) - 1 if which.startswith('opt') else 0
        o = r['options'][k]; code = o['code']; label = o.get('label') or o.get('structure') or f'option {k + 1}'
        name = f"{'Instrument' if mode == 'instrument' else 'Replicate'} · {label}"
    elif mode == 'rhythm':
        code = r['codes']['kit']; name = 'Drums · kit'
    elif mode == 'audio':
        code = r['codes']['audio']; name = 'Audio · recording'
    else:
        if which.startswith('edit_piano') and 'corrected piano' in r.get('codes', {}):
            code = r['codes']['corrected piano']; name = 'Melody · piano (your corrected notes)'
        else:
            key = which if which in ('piano', 'synth', 'piano_b') else 'piano'
            code = r['codes'][key]; name = f"Melody · {dict(piano='piano', synth='plain synth', piano_b='piano (B)')[key]}"
    artic_ok = bool(re.search(r'\.s\("(sine|triangle|square|sawtooth)"\)', code)) and 'penv("<' not in code   # portamento: synth waves, not the contour option
    return dict(id=f'{tid}:{which or "default"}', take=tid, which=which, mode=mode, name=name, code=code,
                bars=int(r.get('bars') or r.get('cycles') or 1), free=not r.get('grid', True), gain=1.0, mute=False, solo=False,
                kind='beat' if mode == 'rhythm' else 'audio' if mode == 'audio' else 'line', artic_ok=artic_ok)


# ---- Studio (apps/lab/studio.html, docs/INTERFACE.md): per-layer edits that only re-write the code, no re-analysis
def set_octave(code, k):
    """Shift a line by k octaves: one .add(note(12k)) right after its note pattern (replacing an earlier shift)."""
    code = re.sub(r'\.add\(note\((-?(?:12|24|36))\)\)', '', code)
    return re.sub(r'(note\("[^"]*"\))', lambda m: m.group(1) + f'.add(note({12 * k}))', code, count=1) if k else code


def set_artic(code, notes, bars, mode, porta):
    """Re-write a line's portamento (off / auto = where the voice slid / always) from the take's notes."""
    code = re.sub(r'\.glide\("[^"]*"\)', '', code); code = re.sub(r'\.portamento\([^)]*\)', '', code)
    if mode in ('auto', 'always') and porta > 0:
        pg = A.R.glide_pattern(notes, bars, porta, mode)
        code = re.sub(r'(note\("[^"]*"\))', lambda m: m.group(1) + pg, code, count=1)
    return code


def auto_octave(l):
    """Octaves (-3..3) that put a hummed line into the matched instrument's playing range (a bass line hummed an octave
    up plays in the bass register): fewest notes outside the range, then the smallest shift. 0 for anything else."""
    r = json.load(open(f"{LAB}/takes/{l['take']}.json")); w = l.get('which') or ''
    if w.startswith('gm:'): name = w[3:]   # an instrument browsed under Other
    elif r.get('mode') == 'instrument' and w.startswith('opt'): name = r['options'][int(w[3:]) - 1].get('name')
    else: return 0
    fam = next((p['family'] for p in I.presets() if p['name'] == name), None)
    ms = [n['midi'] for n in ((l.get('edited') or {}).get('notes') or r.get('notes', [])) if n.get('midi') is not None]
    if not fam or not ms: return 0
    lo, hi = I.natural_range(name, fam)
    return min(range(-3, 4), key=lambda k: (sum(1 for m in ms if not lo <= m + 12 * k <= hi), abs(k)))


def renote(code, notes, bars, bpm):
    """Rewrite a line's code for edited notes, keeping its sound: the note pattern, notes held over bar lines
    (.clip), and the one-voice releases (each note's release ends where the next note starts). Per-note glides are
    dropped (the layer's glide setting is re-applied from the edited notes)."""
    R = A.R; ns = sorted(notes, key=lambda n: n['s0'])
    pat = R.bar_pattern(ns, bars, 'notes', lambda e: A.note_name(e['midi']))
    code = re.sub(r'\.glide\("[^"]*"\)', '', code); code = re.sub(r'\.portamento\([^)]*\)', '', code)
    code = re.sub(r'\.clip\("[^"]*"\)', '', code)
    code = re.sub(r'note\("[^"]*"\)', lambda m: f'note("{pat}")' + R.bar_clip(ns, bars), code, count=1)
    m = re.search(r'\.release\("([^"]*)"\)', code)
    if m:   # a per-note release pattern: rebuild it for the new notes from the fitted release (its largest value)
        rel = max([float(x) for x in ADJ.NUM.findall(m.group(1))] or [0.05]); step = 60 / bpm / 4; rmap = {}
        for i, e in enumerate(ns):
            gap = (ns[i + 1]['s0'] - e['s1']) * step if i + 1 < len(ns) else 9.0
            rmap[id(e)] = min(rel, max(0.02, gap + 0.02))
        code = code.replace(m.group(0), f'.release("{R.bar_pattern(ns, bars, "notes", lambda e: f"{rmap[id(e)]:.3g}")}")')
    return code


def edited_line_code(l, notes):
    """Base code for a line layer with edited notes: a fitted sound with a saved patch is regenerated with
    line_code (the parts the fit's clean-up removed stay removed); anything else is rewritten in place (renote)."""
    r = json.load(open(f"{LAB}/takes/{l['take']}.json")); bars = int(l.get('bars') or r.get('bars') or 1); bpm = float(r.get('bpm') or 90)
    k = int((l.get('which') or 'opt1')[3:] or 1) if (l.get('which') or '').startswith('opt') else 0
    o = (r.get('options') or [None] * max(1, k))[k - 1] if k and r.get('options') else None
    orig = l.get('base_code') or l['code']
    if (l.get('which') or '').startswith('fav:'):   # a favorite sound: rebuilt from the favorite for the new notes
        fav = next((f for f in load_favs() if f['id'] == l['which'][4:]), None)
        if fav: return fav_code(dict(fav, adjust=[]), notes, bars, bpm)
    if o and o.get('patch') and not o.get('articulation') and r.get('mode') == 'replicate':
        st = A.R.struct_from(o['patch']['struct']); u = st.encode(o['patch']['vals'])
        code = A.R.line_code(st, u, [dict(n, t0=0, t1=0) for n in notes], bars, bpm, 'notes', 0.0, artic=False)
        if '.penv(' not in orig: code = re.sub(r'\.(penv|panchor|psustain|pattack|pdecay)\([^)]*\)', '', code)
        if '.fm(' not in orig: code = re.sub(r'\.(fm|fmh|fmdecay|fmsustain|fmattack)\([^)]*\)', '', code)
        for w_ in [o.get('words')] if o.get('how') == 'refit' and o.get('words') else []:   # (+ words topped up after the refit)
            code, _ = ADJ.quick(code, {kk: vv for kk, vv in w_.items() if kk in ADJ.REFIT_POST or kk in (o.get('topped') or [])})
        return code
    if o and o.get('articulation') and r.get('mode') == 'replicate':
        raise ValueError('this sound follows your voice\'s pitch line; pick another sound to edit its notes')
    return renote(orig, notes, bars, bpm)


# ---- favorites ("save sounds you like"): per profile; a favorite plays any line (patch / preset / code template)
def load_favs():
    try: return json.load(open(f'{pdir()}/favorites.json'))
    except Exception: return []


def save_favs(f):
    json.dump(f, open(f'{pdir()}/favorites.json', 'w'), indent=1)


def fav_from_layer(l, name):
    r = json.load(open(f"{LAB}/takes/{l['take']}.json")); which = (l.get('which') or '')
    fav = dict(id=f'fav{time.time_ns()}', name=str(name)[:60], created=time.strftime('%Y-%m-%d %H:%M'), adjust=l.get('adjust') or [],
               code=l.get('base_code') or l['code'])   # the sound exactly as starred (after the fit's clean-up passes)
    if which.startswith('fav:'):
        old = next((f for f in load_favs() if f['id'] == which[4:]), None)
        if old: return dict(old, id=fav['id'], name=fav['name'], created=fav['created'], adjust=fav['adjust'] or old.get('adjust', []))
    o = r['options'][int(which[3:]) - 1] if which.startswith('opt') and r.get('options') else None
    if r['mode'] == 'replicate' and o and o.get('patch') and not o.get('articulation'):
        fav.update(kind='patch', patch=o['patch'], post={k: v for k, v in (o.get('words') or {}).items() if k in ADJ.REFIT_POST or k in (o.get('topped') or [])})
    elif r['mode'] == 'instrument' and o:
        fav.update(kind='preset', preset=o['name'], n=int(re.search(r'\.n\((\d+)\)', o['code']).group(1)) if re.search(r'\.n\((\d+)\)', o['code']) else 0)
    elif which.startswith('gm:'):   # an instrument browsed under Other
        p_ = next((pp for pp in I.presets() if pp['name'] == which[3:]), None)
        fav.update(kind='preset', preset=which[3:], n=p_['n'] if p_ else 0)
    else:
        fav.update(kind='code', code=l.get('base_code') or l['code'])
    return fav


def fav_code(fav, notes, bars, bpm):
    """A favorite sound playing notes [{s0, s1, midi}] (a line on the 16th grid)."""
    ns = sorted(notes, key=lambda n: n['s0'])
    if fav['kind'] == 'patch' and not fav.get('code'):   # (no starred code saved): rebuilt from the patch
        st = A.R.struct_from(fav['patch']['struct']); code = A.R.line_code(st, st.encode(fav['patch']['vals']), [dict(n, t0=0, t1=0) for n in ns], bars, bpm, 'notes', 0.0)
        code, _ = ADJ.quick(code, fav.get('post') or {})
    elif fav['kind'] == 'preset':
        pat = A.R.bar_pattern(ns, bars, 'notes', lambda e: A.note_name(e['midi']))
        code = f'setcps({bpm}/60/4)\nnote("{pat}"){A.R.bar_clip(ns, bars)}.s("{fav["preset"]}").n({fav.get("n", 0)})'
    else:
        code = renote(fav['code'], ns, bars, bpm)
    for w in fav.get('adjust') or []: code, _ = ADJ.quick(code, w)
    return code


def run_favorites(tid, x, bpm, bars, countin, lat, params, opts, t0):
    """A Line recorded with the "Favorites" sound category: the line on each of this profile's starred sounds."""
    res, xw = A.melody(x, bpm, bars, countin, lat, params)
    favs = load_favs()[:9]; S = renderer(); files = {'orig': f'{tid}_orig.wav'}; norm_write(f'{LAB}/renders/{tid}_orig.wav', xw)
    ns = [n for n in res['notes'] if n.get('midi') is not None and n.get('s0') is not None]; options = []
    for i, fv in enumerate(favs):
        code = fav_code(fv, ns, res['bars'], res['bpm']) if ns else 'silence'
        y = S.render([code], res['cps'], 1.0, cycles=res['cycles'])[0]
        if len(y): norm_write(f'{LAB}/renders/{tid}_opt{i + 1}.wav', y); files[f'opt{i + 1}'] = f'{tid}_opt{i + 1}.wav'
        options.append(dict(name=fv['id'], label='★ ' + fv['name'], category='Favorites', code=code, how='favorite', structure=fv['name'], favorite=fv['id']))
    if pid() != 'me': res['profile'] = pid()
    res.update(mode='instrument', id=tid, options=options, files=files, codes={o['label']: o['code'] for o in options}, candidates=len(favs), category='favorites',
               picks=[], calibrated=0, ranking=[], analysis_s=round(time.time() - t0, 2), render_s=0.0,
               opts=dict(bpm=bpm, bars=bars, countin=countin, latency_ms=round(lat * 1000), params=params, category='favorites', picks=[]))
    json.dump(res, open(f'{LAB}/takes/{tid}.json', 'w'), indent=1, default=float)
    return res


# ---- learning instrument matching from picks (per profile): the picked take's notes become imitation examples.
# Only the sound a line layer ends up on teaches, once it settles (the next recording, a loop or song change): switching
# back and forth before that teaches nothing, and a layer changed later un-teaches its old sound (latest choice wins).
def learn_example(tid, name):
    try:
        r = json.load(open(f'{LAB}/takes/{tid}.json'))
        p = {pp['name']: pp for pp in I.presets()}.get(name)
        if not p or not r.get('units'): return False
        d = f'{pdir()}/calib'; os.makedirs(d, exist_ok=True); path = f'{d}/{name}.json'
        c = json.load(open(path)) if os.path.exists(path) else dict(name=name, label=p['label'], category=p['category'], units=[], source='picks')
        if tid in (c.get('pick_takes') or []): return False
        c['units'] = (c.get('units') or []) + [dict(u, from_pick=tid) for u in r['units'] if u.get('mfcc')]
        c.setdefault('pick_takes', []).append(tid)
        json.dump(c, open(path, 'w'), indent=1); return True
    except Exception:
        traceback.print_exc(); return False


def learn_pick(tid, k):
    """The Lab's best-match verdict on an instrument take (option k) teaches the matcher."""
    try:
        r = json.load(open(f'{LAB}/takes/{tid}.json'))
        o = r['options'][k - 1] if r.get('mode') == 'instrument' and r.get('options') else None
        return bool(o and not o.get('favorite')) and learn_example(tid, o['name'])
    except Exception:
        traceback.print_exc(); return False


def picked_takes():
    """{take: preset} for every take that taught this profile's calibrations."""
    out = {}
    for n, c in I.load_calibrations(pdir()).items():
        for t_ in c.get('pick_takes') or []: out[t_] = n
    return out


def unlearn(tid):
    d = f'{pdir()}/calib'
    for n, c in I.load_calibrations(pdir()).items():
        if tid not in (c.get('pick_takes') or []): continue
        c['units'] = [u for u in c.get('units') or [] if not (u and u.get('from_pick') == tid)]
        c['pick_takes'] = [t_ for t_ in c['pick_takes'] if t_ != tid]
        if not c['units'] and c.get('source') == 'picks': os.remove(f'{d}/{n}.json')
        else: json.dump(c, open(f'{d}/{n}.json', 'w'), indent=1)


def chosen_preset(l):
    """The instrument a line layer was explicitly set to (one of its take's suggestions, or one browsed under Other), else None."""
    w = l.get('which') or ''
    if not l.get('picked'): return None
    if w.startswith('gm:'): return w[3:]
    if w.startswith('opt') and l.get('mode') == 'instrument':
        try:
            o = json.load(open(f"{LAB}/takes/{l['take']}.json"))['options'][int(w[3:]) - 1]
            return None if o.get('favorite') else o['name']
        except Exception: return None
    return None


def r_action_settles(body):
    try: return json.loads(body).get('action') in ('switch', 'new', 'duplicate')
    except Exception: return False


def learn_settled():
    """Line layers whose instrument the user chose explicitly (and kept until now) become calibration examples; a layer
    now on another sound (or a fitted / favorite one) stops teaching its old instrument."""
    t = load_track(); ch = False; taught = None
    for l in t['layers']:
        want = chosen_preset(l)
        if want and l.get('learned') == want: continue
        if taught is None: taught = picked_takes()
        for tk in dict.fromkeys((l.get('line_takes') or []) + [l['take']]):
            if tk in taught and not (want and tk == l['take'] and taught[tk] == want): unlearn(tk); taught.pop(tk); ch = True
        if want:
            if taught.get(l['take']) != want: learn_example(l['take'], want); taught[l['take']] = want
            l['learned'] = want; ch = True
        elif l.pop('learned', None): ch = True
    if ch: save_track(t)


# ---- projects (songs): per profile; the active one's track.json / song.json sit in the profile folder, others in projects/
def load_projects():
    try: d = json.load(open(f'{pdir()}/projects.json'))
    except Exception: d = dict(current='p1', order=['p1'], projects={'p1': dict(name='Song 1', created=time.strftime('%Y-%m-%d %H:%M'))})
    return d


def save_projects(d):
    json.dump(d, open(f'{pdir()}/projects.json', 'w'), indent=1)


def switch_project(d, to):
    import shutil
    cur = d['current']; od = f'{pdir()}/projects/{cur}'; os.makedirs(od, exist_ok=True)
    for f in ('track.json', 'song.json'):
        if os.path.exists(f'{pdir()}/{f}'): shutil.move(f'{pdir()}/{f}', f'{od}/{f}')
    nd = f'{pdir()}/projects/{to}'
    for f in ('track.json', 'song.json'):
        if os.path.exists(f'{nd}/{f}'): shutil.move(f'{nd}/{f}', f'{pdir()}/{f}')
    d['current'] = to


def carry_edits(old, new):
    """A layer that changes sound keeps the notes / hits the user edited in the Studio."""
    e = old.get('edited')
    if not e: return
    try:
        if e.get('hits') and new.get('mode') == 'rhythm':
            tk = json.load(open(f"{LAB}/takes/{new['take']}.json"))
            new['base_code'] = A.kit_code(e['hits'], tk.get('bpm') or 90, int(new.get('bars') or 1)); new['edited'] = e
        elif e.get('notes') and new.get('kind') == 'line':
            new['base_code'] = edited_line_code(new, e['notes']); new['edited'] = e
    except ValueError:
        pass   # e.g. the follow-my-voice sound has no editable notes: the new sound plays the recording's notes


def apply_layer_edits(l):
    """The layer's code with its octave and articulation settings applied (both idempotent)."""
    code = l['code']
    for w in l.get('adjust') or []:   # the Studio's quick adjustments (adjust.py), in the order they were made
        code, _ = ADJ.quick(code, w)
    if l.get('kind') == 'line':
        code = set_octave(code, int(l.get('octave') or 0))
        if l.get('artic_ok') and l.get('artic'):
            r = json.load(open(f"{LAB}/takes/{l['take']}.json"))
            ns = (l.get('edited') or {}).get('notes') or [n for n in r.get('notes', []) if n.get('midi') is not None and 's0' in n]
            code = set_artic(code, ns, int(r.get('bars') or 1), l['artic'], float(l.get('porta') or 0.08))
    return code


# ---- Ideas tab: recommendations to approve / reject and a shared to-do list (ideas.json; seeded from ideas_seed.py)
def load_ideas():
    import ideas_seed as SEED, importlib; importlib.reload(SEED)
    try: d = json.load(open(f'{LAB}/ideas.json'))
    except Exception: d = dict(ideas=[], todo=[])
    have = {x['id']: x for x in d['ideas']}; now = time.strftime('%Y-%m-%d %H:%M')
    for x in SEED.IDEAS:   # new seed items join; the owner's decisions and notes are kept
        if x['id'] not in have: d['ideas'].append(dict(x, status='pending', note='', added=now))
        elif have[x['id']].get('status') == 'pending' and not have[x['id']].get('note'):   # undecided: the text may be updated
            have[x['id']].update(title=x['title'], body=x['body'], rec=x['rec'], area=x['area'])
    for x in d['ideas']: x['built'] = getattr(SEED, 'BUILT', {}).get(x['id'])   # what was built for it (not an owner field)
    have = {x['id'] for x in d['todo']}
    for x in SEED.TODO:
        if x['id'] not in have: d['todo'].append(dict(x, done=False, added=now))
    return d


def save_ideas(d):
    json.dump(d, open(f'{LAB}/ideas.json', 'w'), indent=1)


# ---- Progress tab (Lab): is it getting better? Everything from the owner's own takes, ratings and answer keys
def progress():
    fb = {}
    if os.path.exists(f'{LAB}/feedback.jsonl'):
        for line in open(f'{LAB}/feedback.jsonl'):
            try: r = json.loads(line); fb[r['id']] = r
            except Exception: pass
    def when(tid, r=None):
        if r and r.get('saved_at'): return r['saved_at'][:16]
        m = re.match(r'(\d{4})(\d{2})(\d{2})-(\d{2})(\d{2})', tid)
        return f'{m[1]}-{m[2]}-{m[3]} {m[4]}:{m[5]}' if m else ''
    takes, singback, days = {}, [], {}
    for f in sorted(os.listdir(f'{LAB}/takes')):
        if not f.endswith('.json'): continue
        try: t = json.load(open(f'{LAB}/takes/{f}'))
        except Exception: continue
        if t.get('profile', 'me') != 'me': continue
        tid = t.get('id') or f[:-5]; mode = t.get('mode') or '?'; takes[mode] = takes.get(mode, 0) + 1
        r = fb.get(tid); w = when(tid, r); day = w[:10]
        if t.get('test'):   # a sing-back: the transcription scored against the answer key
            key = 'stepP_F' if mode == 'melody' else 'exact_F'; T = t['test']
            lv = re.search(r'L(\d)', str((t.get('opts') or {}).get('target') or ''))
            singback.append(dict(t=w, id=tid, mode=mode, level=int(lv[1]) if lv else None, A=(T.get('A') or {}).get(key),
                                 B=(T.get('B') or {}).get(key) if T.get('B') else None, verdict=(r or {}).get('verdict'), closer=(r or {}).get('closer')))
        if not r or not day: continue
        d = days.setdefault(day, dict(day=day, ratings=0, melody={}, rhythm={}, replicate={}, instrument={}, tags={}))
        d['ratings'] += 1; v = str(r.get('verdict') or '')
        if mode in ('melody', 'rhythm') and v: d[mode][v] = d[mode].get(v, 0) + 1
        if mode in ('replicate', 'instrument') and v:
            k = 'none' if v == 'none' else ('first' if v == 'opt1' else 'other') if v.startswith('opt') else None
            if k: d[mode][k] = d[mode].get(k, 0) + 1
        for tg in r.get('tags') or []: d['tags'][tg] = d['tags'].get(tg, 0) + 1
    X, yl = A.load_examples(); tags = {}
    for d in days.values():
        for k, n in d['tags'].items(): tags[k] = tags.get(k, 0) + n
    return dict(summary=dict(takes=takes, ratings=len(fb), answer_keys=len(singback), drum_examples={c: yl.count(c) for c in A.CLASSES},
                             calibrated=len(I.load_calibrations(LAB)), favorites=len(load_favs())),
                singback=sorted(singback, key=lambda x: x['t']), days=[days[k] for k in sorted(days)],
                tags=sorted(tags.items(), key=lambda kv: -kv[1]))


def clean_words(w):
    return {k: (1 if int(v) > 0 else -1) for k, v in (w or {}).items() if k in ADJ.WORD_KEYS and int(v) != 0}


def adjust_take(tid, k, words, refit):
    """Adjust option k of a take by words; the result is saved as a new option (opt N) of the same take. Replicate
    options with a saved patch are refitted to the voice inside the words' limits; anything else is a code edit."""
    res = json.load(open(f'{LAB}/takes/{tid}.json')); words = clean_words(words)
    if not words: raise ValueError('pick at least one "more" or "less"')
    if not 1 <= k <= len(res.get('options') or []): raise ValueError('no such option')
    if res['mode'] == 'replicate':
        y, sr = sf.read(f'{LAB}/takes/{tid}.wav', always_2d=True); x = y.mean(1)
        if sr != 48000: x = resample_poly(x, 48000, sr)
        prof = voice_profile() if (res.get('opts') or {}).get('profile') else None
        o = A.adjust_option(x, res, k, words, scorer(), renderer(), prof, refit=refit)
    else:   # instrument (or other) options: the words edit the code
        base = res['options'][k - 1]; code, _ = ADJ.quick(base['code'], words)
        yy = renderer().render([code], res['cps'], 1.0, cycles=res['cycles'])[0]
        o = dict(base, code=code, y=yy, adjusted_from=k, words=words, how='quick', label=f"{base.get('label') or f'option {k}'} · {ADJ.summary(words)}")
    n = len(res['options']) + 1
    if len(o['y']):
        norm_write(f'{LAB}/renders/{tid}_opt{n}.wav', o['y']); res.setdefault('files', {})[f'opt{n}'] = f'{tid}_opt{n}.wav'
    del o['y']
    res['options'].append(o); res.setdefault('codes', {})[o.get('label') or f'option {n}'] = o['code']
    json.dump(res, open(f'{LAB}/takes/{tid}.json', 'w'), indent=1, default=float)
    return res, n


# ---- loops and song (Studio): track.json is the loop being edited; song.json holds every loop and the arrangement
LOOP_IDS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'


def load_song():
    try:
        g = json.load(open(f'{pdir()}/song.json'))
    except Exception:
        t = load_track(); g = dict(current='A', loops={'A': dict(name='Loop A', layers=t['layers'])}, order=['A'],
                                    song=[dict(loop='A', times=2)], bpm=t.get('bpm', 90))
    g['loops'][g['current']]['layers'] = load_track()['layers']   # the edited loop lives in track.json
    g['bpm'] = load_track().get('bpm', g.get('bpm', 90))
    return g


def save_song(g):
    json.dump(g, open(f'{pdir()}/song.json', 'w'), indent=1)


def loop_bars(layers):
    import math
    c = 1
    for l in layers:
        if l.get('mute'): continue
        b = int(l.get('bars') or 1); c = c * b // math.gcd(c, b)
    return c


def stack_expr(layers):
    """A loop's layers as one expression (no tempo), as in track_code."""
    lay = [l for l in layers if not l.get('mute')]
    if any(l.get('solo') for l in lay): lay = [l for l in lay if l.get('solo')]
    body = []
    for l in lay:
        expr = '\n'.join(x for x in l['code'].split('\n') if not x.strip().startswith('setcps(')).strip()
        body.append(f"  // {l.get('label') or l['name']}\n  ({expr}).postgain({float(l.get('gain', 1)):.2f})")
    return ('stack(\n' + ',\n'.join(body) + '\n)') if body else 'silence'


def song_code(g):
    """The whole song: each section plays its loop from the loop's first bar for (loop length x times) cycles."""
    secs = [(sec, g['loops'][sec['loop']]) for sec in g.get('song', []) if sec.get('loop') in g['loops'] and int(sec.get('times', 1)) > 0]
    secs = [(sec, lp) for sec, lp in secs if any(not l.get('mute') for l in lp['layers'])]
    if not secs: return None, 0, []
    parts, timeline, at = [], [], 0
    for sec, lp in secs:
        cyc = loop_bars(lp['layers']) * int(sec.get('times', 1))
        body = stack_expr(lp['layers']).replace('\n', '\n  ')
        parts.append(f"  // {lp.get('name') or sec['loop']} x{int(sec.get('times', 1))}\n  [{cyc}, {body}]")
        timeline.append(dict(loop=sec['loop'], start=at, cycles=cyc)); at += cyc
    return f"setcps({g.get('bpm', 90)}/60/4)\narrange(\n" + ',\n'.join(parts) + '\n)', at, timeline


def track_code(t):
    """One Strudel program: the track's tempo, then every audible layer's pattern stacked, each with its own volume."""
    lay = [l for l in t['layers'] if not l.get('mute')]
    if any(l.get('solo') for l in lay): lay = [l for l in lay if l.get('solo')]
    body = []
    for l in lay:
        expr = '\n'.join(x for x in l['code'].split('\n') if not x.strip().startswith('setcps(')).strip()
        body.append(f"  // {l['name']}\n  ({expr}).postgain({float(l.get('gain', 1)):.2f})")
    return f"setcps({t.get('bpm', 90)}/60/4)\n" + ('stack(\n' + ',\n'.join(body) + '\n)' if body else 'silence')


class H(BaseHTTPRequestHandler):
    def _send(self, code, body=b'', ctype='application/json'):
        if isinstance(body, (dict, list)): body = json.dumps(body).encode()
        self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path); p = u.path
        set_profile({k: v[0] for k, v in parse_qs(u.query).items()})
        if p in ('/', '/index.html'):
            return self._send(200, open(f'{HERE}/index.html', 'rb').read(), 'text/html; charset=utf-8')
        if p in ('/studio', '/studio.html'):   # the product-interface prototype (docs/INTERFACE.md)
            return self._send(200, open(f'{HERE}/studio.html', 'rb').read(), 'text/html; charset=utf-8')
        if p.startswith('/files/'):
            parts = p[7:].split('/')
            if len(parts) == 2 and parts[0] in ('renders', 'takes', 'calib') and SAFE.match(parts[1]):
                f = f'{LAB}/{parts[0]}/{parts[1]}'
                if os.path.exists(f):
                    return self._send(200, open(f, 'rb').read(), 'audio/wav' if f.endswith('.wav') else 'application/json')
            return self._send(404, b'not found', 'text/plain')
        if p == '/api/config' and pid() != 'me':
            v = json.load(open(voice_profile_path())) if os.path.exists(voice_profile_path()) else {}
            off = (v.get('timing') or {}).get('offset_ms')
            return self._send(200, dict(latency_ms=default_latency_ms(), latency_from='measured in your setup' if off else 'a typical default (run the setup to measure yours)', profile=pid()))
        if p == '/api/profile':   # Studio: who is using it and what the app knows about them
            d = studio_profile(); X, yl = A.load_examples()
            v = json.load(open(voice_profile_path())) if os.path.exists(voice_profile_path()) else {}
            favs = json.load(open(f'{pdir()}/favorites.json')) if os.path.exists(f'{pdir()}/favorites.json') else []
            return self._send(200, dict(d, id=pid(), drums={c: yl.count(c) for c in A.CLASSES}, calibrated=len(I.load_calibrations(pdir())),
                                        range_midi=v.get('range_midi'), latency_ms=default_latency_ms(), voice=bool(voice_profile()), favorites=len(favs)))
        if p == '/api/config':
            c = timing_calibration()
            return self._send(200, dict(latency_ms=c['latency_ms'] if c else profile_latency_ms(), latency_from=f"measured from your {c['takes']} sing-backs" if c else 'from your calibration profile',
                                        profile=os.path.basename(os.path.dirname(PROFILE))))
        if p == '/api/history':
            fb = {}
            if os.path.exists(f'{LAB}/feedback.jsonl'):
                for line in open(f'{LAB}/feedback.jsonl'):
                    try:
                        r = json.loads(line); fb[r.get('id')] = r
                    except Exception:
                        pass
            out = []
            for f in sorted(os.listdir(f'{LAB}/takes'), reverse=True):
                if f.endswith('.json'):
                    try:
                        r = json.load(open(f'{LAB}/takes/{f}'))
                        if r.get('profile', 'me') != 'me': continue   # Studio guests' takes stay out of the owner's History
                        out.append(dict(id=r['id'], mode=r['mode'], cls=r.get('cls'), n=len(r.get('notes', r.get('hits', r.get('options', [])))), opts=r.get('opts'),
                                        feedback=fb.get(r['id'])))
                    except Exception:
                        pass
            return self._send(200, out[:200])
        if p == '/api/queue':  # review queue prepared offline (queue_import.py): items in order, done = has feedback
            q = json.load(open(f'{LAB}/queue.json')) if os.path.exists(f'{LAB}/queue.json') else []
            done = set()
            if os.path.exists(f'{LAB}/feedback.jsonl'):
                for line in open(f'{LAB}/feedback.jsonl'):
                    try: done.add(json.loads(line).get('id'))
                    except Exception: pass
            items = [dict(it, done=it['id'] in done) for it in q if os.path.exists(f'{LAB}/takes/{it["id"]}.json')]
            return self._send(200, dict(items=items))
        if p == '/api/target':  # a sing-back target (melody or beat) with its plain rendering
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            kind = q.get('mode', 'melody'); level = int(q.get('level', 1)); bpm = float(q.get('bpm', 90)); bars = 2
            seed = int(q.get('seed') or time.time_ns() % 1000000)
            if kind == 'melody':
                lo, hi = 48, 62
                try:
                    pr = json.load(open(PROFILE)); c = pr.get('comfort_midi'); rg = pr.get('range_midi')
                    if c: lo, hi = max(rg[0] if rg else 36, c - 5), min(rg[1] if rg else 84, c + 10)
                except Exception: pass
                tgt = A.melody_target(seed, level, lo, hi)
            else:
                tgt = A.rhythm_target(seed, level, bars)
            tid = f'target-{kind}-v2L{level}-{seed}-{int(bpm)}'
            code = A.target_code(kind, tgt, bpm, bars)
            with LOCK:
                y = renderer().render([code], bpm / 240, 0.6, cycles=bars)[0]
            norm_write(f'{LAB}/renders/{tid}.wav', y)
            t = dict(id=tid, mode=kind, level=level, levels='v2', seed=seed, bpm=bpm, bars=bars, target=tgt, code=code, file=f'{tid}.wav')   # v2: level 1 = easy, old 1-3 -> 2-4
            os.makedirs(f'{LAB}/targets', exist_ok=True); json.dump(t, open(f'{LAB}/targets/{tid}.json', 'w'), indent=1)
            return self._send(200, t)
        if p == '/api/track':
            t = load_track(); return self._send(200, dict(t, code=track_code(t)))
        if p == '/api/export_midi':   # Studio: the loop or the whole song as a .mid file (one track per layer)
            import midi_export as MX
            scope = parse_qs(u.query).get('scope', ['loop'])[0]; g = load_song()
            gm = json.load(open(f'{HOME}/soundfonts/gm_clean.json'))
            if scope == 'song':
                secs, at = [], 0
                for sec in g.get('song', []):
                    lp = g['loops'].get(sec.get('loop'))
                    if not lp: continue
                    steps = loop_bars(lp['layers']) * 16; times = int(sec.get('times', 1))
                    secs.append((at, steps, times, lp['layers'], f"{sec['loop']} {lp.get('name') or ''}".strip())); at += steps * times
            else:
                t = load_track(); lp = g['loops'][g['current']]
                secs = [(0, loop_bars(t['layers']) * 16, 1, t['layers'], f"{g['current']} {lp.get('name') or ''}".strip())]
            takes = {}
            for _, _, _, layers, _ in secs:
                for l in layers:
                    if l['take'] not in takes: takes[l['take']] = json.load(open(f"{LAB}/takes/{l['take']}.json"))
            data = MX.build(secs, float(g.get('bpm') or 90), takes, gm)
            self.send_response(200); self.send_header('Content-Type', 'audio/midi'); self.send_header('Content-Length', str(len(data)))
            self.send_header('Content-Disposition', f"attachment; filename=auralize-{scope}-{time.strftime('%Y%m%d-%H%M')}.mid"); self.end_headers(); self.wfile.write(data); return
        if p == '/api/ideas':
            d = load_ideas(); save_ideas(d); return self._send(200, d)
        if p == '/api/progress':
            return self._send(200, progress())
        if p == '/api/favorites':
            return self._send(200, dict(favorites=load_favs()))
        if p == '/api/projects':
            return self._send(200, load_projects())
        if p == '/api/song':   # Studio: every loop (name, length, layer count) and the arrangement, with the song's code
            g = load_song(); code, cyc, tl = song_code(g)
            return self._send(200, dict(current=g['current'], order=g['order'], song=g['song'], bpm=g['bpm'], code=code, cycles=cyc, timeline=tl,
                                        loops={k: dict(name=v.get('name') or f'Loop {k}', bars=loop_bars(v['layers']), layers=len(v['layers'])) for k, v in g['loops'].items()}))
        if p == '/api/adjectives':   # "needs more / needs less" words for adjusting a sound (adjust.py)
            out = dict(words=[dict(key=k, label=l, less=a, more=b, hint=h) for k, l, a, b, h in ADJ.WORDS])
            lid = parse_qs(u.query).get('layer', [None])[0]
            l = next((x for x in load_track()['layers'] if x['id'] == lid), None) if lid else None
            if l and l.get('mode') != 'replicate': out['can'] = ADJ.can(l['code'])   # code edits: what this sound can do (a refit can do all)
            return self._send(200, out)
        if p == '/api/instruments':
            calibs = I.load_calibrations(pdir())
            ps = [dict(p, calibrated=p['name'] in calibs) for p in I.presets()]
            return self._send(200, dict(categories=[c for c, _ in I.CATEGORIES], presets=ps, calibrated=sum(1 for p in ps if p['calibrated'])))
        if p == '/api/calib_unit':  # a preset's three notes with pauses (rendered once, cached)
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            allp = {pp['name']: pp for pp in I.presets()}; pr = allp[q['name']]
            notes = I.calib_notes(pr['name'], pr['family'], voice_range())
            code, cps = I.unit_code(pr['name'], pr['n'], notes)
            fn = f"calib-{pr['name']}-{'-'.join(map(str, notes))}.wav"
            if not os.path.exists(f'{LAB}/renders/{fn}'):
                with LOCK:
                    y = renderer().render([code], cps, 0.8, cycles=1)[0]
                norm_write(f'{LAB}/renders/{fn}', y)
            c = I.load_calibrations(LAB).get(pr['name'])
            return self._send(200, dict(pr, notes=notes, note_names=[I.note_name(m) for m in notes], file=fn, code=code,
                                        note_s=I.NOTE_S, pause_s=I.PAUSE_S, lead_clicks=I.LEAD_CLICKS, click_s=I.CLICK_S,
                                        recorded=(c or {}).get('file'), recorded_at=(c or {}).get('recorded_at')))
        if p == '/api/examples':
            X, yl = A.load_examples()
            return self._send(200, dict(counts={c: yl.count(c) for c in A.CLASSES}, suspects=len(A.suspect_examples())))
        if p == '/api/take':
            tid = parse_qs(u.query).get('id', [''])[0]
            if SAFE.match(tid) and os.path.exists(f'{LAB}/takes/{tid}.json'):
                return self._send(200, open(f'{LAB}/takes/{tid}.json', 'rb').read())
            return self._send(404, b'{}')
        self._send(404, b'not found', 'text/plain')

    def do_POST(self):
        u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        set_profile(q)
        n = int(self.headers.get('Content-Length', 0))
        if n > 80_000_000: return self._send(413, b'{"error":"too big"}')
        body = self.rfile.read(n)
        try:
            if u.path == '/api/analyze':
                mode = q.get('mode', 'melody')
                if q.get('studio'): learn_settled()   # a new layer: the sounds picked so far are the user's choices
                tid = time.strftime('%Y%m%d-%H%M%S') + f'-{mode}'
                y, sr = sf.read(io.BytesIO(body), always_2d=True)
                sf.write(f'{LAB}/takes/{tid}.wav', y.mean(1).astype(np.float32), sr)
                opts = dict(bpm=q.get('bpm'), bars=q.get('bars'), countin=q.get('countin', '1'), latency_ms=q.get('latency_ms', default_latency_ms()),
                            params=json.loads(q.get('params', '{}')), profile=q.get('profile', '1'), target=q.get('target'),
                            category=q.get('category', ''), picks=[x_ for x_ in q.get('picks', '').split(',') if x_])
                with LOCK:
                    return self._send(200, run(tid, mode, opts))
            if u.path == '/api/reanalyze':
                r = json.loads(body); tid = r['id']
                assert SAFE.match(tid)
                with LOCK:
                    return self._send(200, run(tid, r.get('mode', 'melody'), r))
            if u.path == '/api/render_notes':   # the note editor: play corrected notes (and keep them with the take)
                r = json.loads(body); tid = r['id']; assert SAFE.match(tid)
                res = json.load(open(f'{LAB}/takes/{tid}.json'))
                bpm, bars = float(res['bpm']), int(res['bars']); step = 60 / bpm / 4
                notes = [dict(midi=int(n['midi']), s0=int(n['s0']), s1=int(n['s1']), t0=int(n['s0']) * step, t1=int(n['s1']) * step)
                         for n in r['notes'] if int(n['s1']) > int(n['s0'])]
                notes.sort(key=lambda n: n['s0'])
                for a_, b_ in zip(notes, notes[1:]):   # one voice: overlaps end where the next note begins
                    if b_['s0'] > a_['s0'] and a_['s1'] > b_['s0']: a_['s1'] = b_['s0']; a_['t1'] = a_['s1'] * step
                notes = [n for i_, n in enumerate(notes) if not (i_ and n['s0'] == notes[i_ - 1]['s0'])]
                codes, pat, cps, cycles = A.melody_code(notes, True, bpm, bars, bars * 240 / bpm, synth=False)
                with LOCK:
                    y = renderer().render([codes['piano']], cps, 1.0, cycles=cycles)[0]
                files = {}
                if len(y):
                    norm_write(f'{LAB}/renders/{tid}_edit_piano.wav', y); files['edit_piano'] = f'{tid}_edit_piano.wav'
                    if os.path.exists(f'{LAB}/renders/{tid}_orig.wav'):
                        xo, _ = sf.read(f'{LAB}/renders/{tid}_orig.wav'); n_ = min(len(xo), len(y))
                        mix = 0.5 * xo[:n_] / (np.max(np.abs(xo[:n_])) + 1e-9) + 0.5 * y[:n_] / (np.max(np.abs(y[:n_])) + 1e-9)
                        norm_write(f'{LAB}/renders/{tid}_edit_piano_mix.wav', mix); files['edit_piano_mix'] = f'{tid}_edit_piano_mix.wav'
                res['corrected_notes'] = [dict(midi=n['midi'], s0=n['s0'], s1=n['s1']) for n in notes]
                res.setdefault('files', {}).update(files); res.setdefault('codes', {})['corrected piano'] = codes['piano']
                json.dump(res, open(f'{LAB}/takes/{tid}.json', 'w'), indent=1, default=float)
                return self._send(200, dict(files=files, code=codes['piano']))
            if u.path == '/api/favorite':   # star a layer's sound (add), rename or delete a favorite
                r = json.loads(body); favs = load_favs(); a = r.get('action')
                if a == 'add':
                    t = load_track(); l = next((x for x in t['layers'] if x['id'] == r.get('layer')), None)
                    if not l: return self._send(404, dict(error='no such layer'))
                    fav = fav_from_layer(l, r.get('name') or 'my sound'); favs.insert(0, fav); save_favs(favs)
                    l['favorite'] = fav['id']; save_track(t)
                elif a == 'delete': favs = [f for f in favs if f['id'] != r.get('id')]; save_favs(favs)
                elif a == 'rename':
                    for f in favs:
                        if f['id'] == r.get('id'): f['name'] = str(r.get('name') or f['name'])[:60]
                    save_favs(favs)
                return self._send(200, dict(favorites=favs))
            if u.path == '/api/layer_favorite':   # put a favorite sound on a line layer (its own notes)
                r = json.loads(body); t = load_track()
                l = next((x for x in t['layers'] if x['id'] == r.get('id')), None); fav = next((f for f in load_favs() if f['id'] == r.get('fav')), None)
                if not l or not fav: return self._send(404, dict(error='no such layer or favorite'))
                tk = json.load(open(f"{LAB}/takes/{l['take']}.json")); bars = int(l.get('bars') or tk.get('bars') or 1)
                ns = (l.get('edited') or {}).get('notes') or [n for n in tk.get('notes', []) if n.get('midi') is not None and n.get('s0') is not None]
                if not ns: return self._send(400, dict(error='this layer has no notes to play'))
                code = fav_code(dict(fav, adjust=[]), ns, bars, float(tk.get('bpm') or 90))
                l.update(base_code=code, which=f"fav:{fav['id']}", favorite=fav['id'], adjust=list(fav.get('adjust') or []), name=f"★ {fav['name']}",
                         artic_ok=bool(re.search(r'\.s\("(sine|triangle|square|sawtooth)"\)', code)) and 'penv("<' not in code)
                l['code'] = apply_layer_edits(dict(l, code=l['base_code'])); save_track(t)
                return self._send(200, dict(t, code=track_code(t)))
            if u.path == '/api/layer_instrument':   # "Other…": any instrument on a line layer, playing its own notes
                r = json.loads(body); t = load_track(); p_ = {pp['name']: pp for pp in I.presets()}.get(r.get('name'))
                l = next((x for x in t['layers'] if x['id'] == r.get('id')), None)
                if not l or not p_: return self._send(404, dict(error='no such layer or instrument'))
                if l.get('kind') == 'beat': return self._send(400, dict(error='a beat layer plays drums'))
                mode_ = lambda id_: (json.load(open(f'{LAB}/takes/{id_}.json')).get('mode') if os.path.exists(f'{LAB}/takes/{id_}.json') else None)
                src = next((id_ for id_ in [l['take']] + (l.get('line_takes') or []) if mode_(id_) in ('instrument', 'melody')), l['take'])
                tk = json.load(open(f'{LAB}/takes/{src}.json')); bars = int(l.get('bars') or tk.get('bars') or 1)
                ns = (l.get('edited') or {}).get('notes') or [n for n in tk.get('notes', []) if n.get('midi') is not None and n.get('s0') is not None]
                if not ns: return self._send(400, dict(error='this layer has no notes to play'))
                code = fav_code(dict(kind='preset', preset=p_['name'], n=p_['n']), ns, bars, float(tk.get('bpm') or 90))
                for k_ in ('favorite', 'learned', 'artic', 'porta'): l.pop(k_, None)
                l.update(take=src, mode=tk['mode'], which=f"gm:{p_['name']}", base_code=code, adjust=[], name=f"Instrument · {p_['label']}", artic_ok=False,
                         picked=True, others=list(dict.fromkeys([p_['name']] + (l.get('others') or [])))[:6])   # an explicit choice: teaches once it settles
                if not l.get('octave_manual'): l['octave'] = auto_octave(l); l['octave_auto'] = True
                l['code'] = apply_layer_edits(dict(l, code=l['base_code'])); save_track(t)
                return self._send(200, dict(t, code=track_code(t)))
            if u.path == '/api/projects':   # songs: new / switch / rename / delete (per profile)
                r = json.loads(body); d = load_projects(); a = r.get('action'); learn_settled()
                if a == 'new':
                    nid = f'p{int(time.time())}'; d['projects'][nid] = dict(name=str(r.get('name') or f"Song {len(d['projects']) + 1}")[:60], created=time.strftime('%Y-%m-%d %H:%M'))
                    d['order'].append(nid); switch_project(d, nid)
                elif a == 'switch' and r.get('id') in d['projects'] and r['id'] != d['current']: switch_project(d, r['id'])
                elif a == 'rename' and r.get('id') in d['projects']: d['projects'][r['id']]['name'] = str(r.get('name') or '')[:60] or d['projects'][r['id']]['name']
                elif a == 'delete' and r.get('id') in d['projects'] and len(d['projects']) > 1:
                    if r['id'] == d['current']: switch_project(d, next(k for k in d['order'] if k != r['id']))
                    import shutil; shutil.rmtree(f"{pdir()}/projects/{r['id']}", ignore_errors=True)
                    del d['projects'][r['id']]; d['order'] = [k for k in d['order'] if k != r['id']]
                save_projects(d); return self._send(200, d)
            if u.path == '/api/ideas':   # decide an idea, add one, or edit the to-do list
                r = json.loads(body); d = load_ideas(); a = r.get('action'); now = time.strftime('%Y-%m-%d %H:%M')
                if a == 'decide':
                    for x in d['ideas']:
                        if x['id'] == r.get('id'):
                            if 'status' in r and r['status'] in ('pending', 'approved', 'rejected', 'later'): x['status'] = r['status']; x['decided'] = now
                            if 'note' in r: x['note'] = str(r['note'])[:2000]
                elif a == 'idea_add' and str(r.get('title', '')).strip():
                    d['ideas'].append(dict(id=f'own-{time.time_ns()}', area='yours', title=str(r['title'])[:200], body=str(r.get('body', ''))[:2000],
                                           rec='', status='approved', note='', added=now, own=True))
                elif a == 'todo_add' and str(r.get('text', '')).strip():
                    d['todo'].append(dict(id=f'todo-{time.time_ns()}', who=r.get('who') if r.get('who') in ('you', 'me') else 'you', text=str(r['text'])[:500], done=False, added=now))
                elif a == 'todo_toggle':
                    for x in d['todo']:
                        if x['id'] == r.get('id'): x['done'] = not x.get('done'); x['done_at'] = now if x['done'] else None
                elif a == 'todo_del':
                    d['todo'] = [x for x in d['todo'] if x['id'] != r.get('id')]
                save_ideas(d); return self._send(200, d)
            if u.path == '/api/loop':   # Studio loops: switch / new / duplicate / rename / delete; arrangement edits
                if r_action_settles(body): learn_settled()
                r = json.loads(body); g = load_song(); act = r.get('action'); cur = g['current']
                def switch(to):
                    g['loops'][g['current']]['layers'] = load_track()['layers']
                    save_track(dict(bpm=g['bpm'], layers=g['loops'][to]['layers'])); g['current'] = to
                if act in ('new', 'duplicate'):
                    nid = next(c for c in LOOP_IDS if c not in g['loops'])
                    layers = json.loads(json.dumps(g['loops'][cur]['layers'])) if act == 'duplicate' else []
                    g['loops'][nid] = dict(name=r.get('name') or (f"{g['loops'][cur].get('name') or cur} (variation)" if act == 'duplicate' else f'Loop {nid}'), layers=layers)
                    g['order'].append(nid); g['song'].append(dict(loop=nid, times=2)); switch(nid)
                elif act == 'switch' and r.get('id') in g['loops']:
                    switch(r['id'])
                elif act == 'rename' and r.get('id') in g['loops']:
                    g['loops'][r['id']]['name'] = str(r.get('name') or '')[:40]
                elif act == 'delete' and r.get('id') in g['loops'] and len(g['loops']) > 1:
                    if g['current'] == r['id']: switch(next(k for k in g['order'] if k != r['id']))
                    del g['loops'][r['id']]; g['order'] = [k for k in g['order'] if k != r['id']]; g['song'] = [x for x in g['song'] if x.get('loop') != r['id']]
                elif act == 'song':
                    g['song'] = [dict(loop=x['loop'], times=max(1, min(64, int(x.get('times', 1))))) for x in r.get('song', []) if x.get('loop') in g['loops']]
                save_song(g); code, cyc, tl = song_code(g)
                return self._send(200, dict(current=g['current'], order=g['order'], song=g['song'], bpm=g['bpm'], code=code, cycles=cyc, timeline=tl,
                                            loops={k: dict(name=v.get('name') or f'Loop {k}', bars=loop_bars(v['layers']), layers=len(v['layers'])) for k, v in g['loops'].items()}))
            if u.path == '/api/song_render':   # the whole arrangement, once (+ tail)
                g = load_song(); code, cyc, tl = song_code(g)
                if not code: return self._send(200, dict(error='the song has no sections with sound'))
                bpm = float(g['bpm'])
                y = renderer().render([code], bpm / 240, 2.0, cycles=cyc)[0]
                if not len(y): return self._send(200, dict(error='render failed (see the code)', code=code))
                fn = f"song-{time.strftime('%Y%m%d-%H%M%S')}.wav"; norm_write(f'{LAB}/renders/{fn}', y)
                return self._send(200, dict(file=fn, code=code, cycles=cyc, timeline=tl, bpm=bpm, seconds=round(len(y) / 48000, 2)))
            if u.path == '/api/adjust':   # a take's option adjusted by words -> a new option (refit to the voice, or a code edit)
                r = json.loads(body); tid = r['id']; assert SAFE.match(tid)
                with LOCK:
                    res, n = adjust_take(tid, int(r.get('opt', 1)), r.get('words') or {}, bool(r.get('refit', True)))
                return self._send(200, dict(res, added=n))
            if u.path == '/api/layer_notes':   # Studio editors: a layer's own notes / hits (creative edits; the take is untouched)
                r = json.loads(body); t = load_track()
                l = next((x for x in t['layers'] if x['id'] == r.get('id')), None)
                if not l: return self._send(404, dict(error='no such layer'))
                tk = json.load(open(f"{LAB}/takes/{l['take']}.json")); bars = int(l.get('bars') or tk.get('bars') or 1)
                if r.get('reset'):
                    l.pop('edited', None); fresh = layer_from_take(l['take'], l.get('which'))
                    l['base_code'] = fresh['code']
                elif 'hits' in r:
                    hs = [dict(step=int(h['step']), cls=h['cls'], vel=float(h.get('vel', 0.9))) for h in r['hits'] if h.get('cls') in A.CLASSES and 0 <= int(h['step']) < bars * 16]
                    l['edited'] = dict(hits=hs); l['base_code'] = A.kit_code(hs, tk.get('bpm') or 90, bars)
                elif 'notes' in r:
                    ns = [dict(s0=int(n['s0']), s1=int(n['s1']), midi=int(n['midi'])) for n in r['notes'] if int(n['s1']) > int(n['s0']) >= 0]
                    ns.sort(key=lambda n: n['s0'])
                    for a_, b_ in zip(ns, ns[1:]):   # one voice: a note ends where the next one starts
                        if a_['s1'] > b_['s0']: a_['s1'] = b_['s0']
                    ns = [n for n in ns if n['s1'] > n['s0'] and n['s0'] < bars * 16]
                    if not ns: return self._send(400, dict(error='a line needs at least one note'))
                    l['base_code'] = edited_line_code(l, ns); l['edited'] = dict(notes=ns)
                l['code'] = apply_layer_edits(dict(l, code=l['base_code']))
                save_track(t); return self._send(200, dict(t, code=track_code(t)))
            if u.path == '/api/layer_adjust':   # Studio: words on one layer (my-sound layers refit; others: code edits kept on the layer)
                r = json.loads(body); t = load_track()
                l = next((x for x in t['layers'] if x['id'] == r.get('id')), None)
                if not l: return self._send(404, dict(error='no such layer'))
                words = clean_words(r.get('words') or {})
                if r.get('reset'):
                    l['adjust'] = []
                elif words and r.get('refit', True) and l.get('mode') == 'replicate':
                    with LOCK:
                        res, n = adjust_take(l['take'], int((l.get('which') or 'opt1')[3:] or 1), words, True)
                    new = layer_from_take(l['take'], f'opt{n}')
                    for k_ in ('gain', 'mute', 'solo', 'octave', 'artic', 'porta', 'label', 'octave_manual', 'line_takes'):
                        if k_ in l: new[k_] = l[k_]
                    new['base_code'] = new['code']; carry_edits(l, new); new['code'] = apply_layer_edits(dict(new, code=new['base_code']))
                    t['layers'] = [new if x is l else x for x in t['layers']]
                elif words:
                    l['adjust'] = (l.get('adjust') or []) + [words]
                l.setdefault('base_code', l['code'])
                for x in t['layers']:
                    if x is l or x.get('id') == l.get('id'): x['code'] = apply_layer_edits(dict(x, code=x.get('base_code', x['code'])))
                save_track(t); return self._send(200, dict(t, code=track_code(t)))
            if u.path == '/api/track_add':
                r = json.loads(body); assert SAFE.match(r['id'])
                t = load_track(); l = layer_from_take(r['id'], r.get('which'))
                if r.get('pick') and l['mode'] == 'instrument' and (r.get('which') or '').startswith('opt'): l['picked'] = True   # learned once it settles (learn_settled)
                if not t['layers']: t['bpm'] = json.load(open(f"{LAB}/takes/{r['id']}.json")).get('bpm') or t.get('bpm', 90)
                old_ = next((x for x in t['layers'] if x['id'] == r.get('replace')), None)
                if r.get('auto_octave') and l['kind'] == 'line' and not (old_ or {}).get('octave_manual'):
                    l['octave'] = auto_octave(l); l['octave_auto'] = True
                if old_:   # Studio: swap a layer's sound in place, keeping its volume, mute/solo, octave and glide
                    for k_ in ('gain', 'mute', 'solo', 'octave', 'artic', 'porta', 'label', 'octave_manual', 'others'):
                        if k_ in old_ and not (k_ == 'octave' and l.get('octave_auto')): l[k_] = old_[k_]
                    l['line_takes'] = list(dict.fromkeys((old_.get('line_takes') or [old_['take']]) + [l['take']]))
                    l['base_code'] = l['code']; carry_edits(old_, l); l['code'] = apply_layer_edits(dict(l, code=l['base_code']))
                    t['layers'] = [l if x is old_ else x for x in t['layers'] if x['id'] != l['id'] or x is old_]
                else:
                    l['base_code'] = l['code']; l['code'] = apply_layer_edits(l)
                    t['layers'] = [x for x in t['layers'] if x['id'] != l['id']] + [l]
                save_track(t)
                return self._send(200, dict(t, code=track_code(t), added=l['name'], layer=l['id']))
            if u.path == '/api/layer_edit':   # Studio: octave / glide / label of one layer (re-writes its code only)
                r = json.loads(body); t = load_track()
                l = next((x for x in t['layers'] if x['id'] == r.get('id')), None)
                if not l: return self._send(404, dict(error='no such layer'))
                for k_ in ('octave', 'artic', 'porta', 'label'):
                    if k_ in r: l[k_] = r[k_]
                if 'octave' in r: l['octave_manual'] = True   # the user's octave survives sound swaps
                l.setdefault('base_code', l['code'])
                l['code'] = apply_layer_edits(dict(l, code=l['base_code']))
                save_track(t); return self._send(200, dict(t, code=track_code(t)))
            if u.path == '/api/fit_sound':   # Studio: "fit my sound" = Replicate on a Line take's own recording (a new take)
                r = json.loads(body); src = r['id']; assert SAFE.match(src)
                sr_ = json.load(open(f'{LAB}/takes/{src}.json')); o_ = sr_.get('opts') or {}
                tid = time.strftime('%Y%m%d-%H%M%S') + '-replicate'
                import shutil; shutil.copy(f'{LAB}/takes/{src}.wav', f'{LAB}/takes/{tid}.wav')
                params = dict(o_.get('params') or {}); params.update(r.get('params') or {})
                opts = dict(bpm=o_.get('bpm'), bars=o_.get('bars'), countin=int(bool(o_.get('countin', True))), latency_ms=o_.get('latency_ms', default_latency_ms()),
                            params=params, profile=1)
                with LOCK:
                    res = run(tid, 'replicate', opts)
                res['fit_of'] = src; json.dump(res, open(f'{LAB}/takes/{tid}.json', 'w'), indent=1)
                return self._send(200, res)
            if u.path == '/api/track':   # save edits from the Track tab (volumes, mute/solo, order, removals, tempo)
                t = json.loads(body); t['layers'] = [l for l in t.get('layers', []) if isinstance(l, dict) and 'code' in l]
                save_track(t); return self._send(200, dict(t, code=track_code(t)))
            if u.path == '/api/track_render':
                t = load_track(); loops = max(1, min(8, int(q.get('loops', 2))))
                if q.get('loop'):   # another loop of the song (the new-loop count-in plays the end of the previous loop)
                    g = load_song(); lp = g['loops'].get(q['loop'])
                    if not lp: return self._send(404, dict(error='no such loop'))
                    t = dict(t, layers=lp['layers'])
                lay = [l for l in t['layers'] if not l.get('mute')]
                if not lay: return self._send(200, dict(error='no audible layers'))
                import math
                cyc = 1
                for l in lay: cyc = cyc * int(l.get('bars') or 1) // math.gcd(cyc, int(l.get('bars') or 1))
                code = track_code(t); bpm = float(t.get('bpm', 90))
                y = renderer().render([code], bpm / 240, 1.5, cycles=cyc * loops)[0]   # no LOCK: plays while a fit runs
                if not len(y): return self._send(200, dict(error='render failed (see the code)', code=code))
                fn = f"track-{time.strftime('%Y%m%d-%H%M%S')}.wav"; norm_write(f'{LAB}/renders/{fn}', y)
                return self._send(200, dict(file=fn, code=code, seconds=round(len(y) / 48000, 2), loop_cycles=cyc, loops=loops, bpm=bpm))
            if u.path == '/api/calib_record':  # the user's impression of a preset's three notes (instrument underneath)
                allp = {pp['name']: pp for pp in I.presets()}; pr = allp[q['name']]
                notes = I.calib_notes(pr['name'], pr['family'], voice_range())
                y, sr = sf.read(io.BytesIO(body), always_2d=True); x = y.mean(1)
                x48 = resample_poly(x, 48000, sr) if sr != 48000 else x
                lat = float(q.get('latency_ms', default_latency_ms())) / 1000
                os.makedirs(f'{LAB}/calib', exist_ok=True); os.makedirs(f'{LAB}/trash/calib', exist_ok=True)
                stamp = time.strftime('%Y%m%d-%H%M%S')
                old_ = I.load_calibrations(LAB).get(pr['name'])
                if old_:   # a redo replaces the previous take (kept in trash)
                    for f in (old_.get('file'), f"{pr['name']}.json"):
                        if f and os.path.exists(f'{LAB}/calib/{f}'): os.replace(f'{LAB}/calib/{f}', f'{LAB}/trash/calib/{stamp}-{f}')
                fn = f"{pr['name']}-{stamp}.wav"; sf.write(f'{LAB}/calib/{fn}', x48.astype(np.float32), 48000)
                with LOCK:
                    units = I.imitation_units(x48, notes, I.LEAD_CLICKS * I.CLICK_S + lat, scorer())
                rec = dict(name=pr['name'], label=pr['label'], category=pr['category'], notes=notes, units=units, latency_ms=round(lat * 1000),
                           file=fn, recorded_at=time.strftime('%Y-%m-%d %H:%M:%S'))
                if old_ and old_.get('pick_takes'):   # examples learned from picks stay (only the imitation is redone)
                    rec['units'] += [u_ for u_ in old_.get('units') or [] if u_ and u_.get('from_pick')]; rec['pick_takes'] = old_['pick_takes']
                json.dump(rec, open(I.calib_path(LAB, pr['name']), 'w'), indent=1, default=float)
                heard = [None if not uu else (round(uu['f0_midi'], 1) if uu.get('f0_midi') is not None else None) for uu in units]
                return self._send(200, dict(ok=True, file=fn, heard_midi=heard, notes=notes, calibrated=len(I.load_calibrations(LAB))))
            if u.path == '/api/profile':   # Studio: set fields (onboarded, headphones, name) or reset a guest
                r = json.loads(body or b'{}')
                if r.get('action') == 'reset':
                    if pid() == 'me': return self._send(400, dict(error="the owner's profile is never reset"))
                    import shutil
                    for f in os.listdir(f'{LAB}/takes'):   # the guest's takes and their renders go too
                        if f.endswith('.json'):
                            try: pr = json.load(open(f'{LAB}/takes/{f}')).get('profile')
                            except Exception: continue
                            if pr == pid():
                                t_ = f[:-5]
                                for sub in ('takes', 'renders'):
                                    for g_ in os.listdir(f'{LAB}/{sub}'):
                                        if g_.startswith(t_ + '.') or g_.startswith(t_ + '_'): os.remove(f'{LAB}/{sub}/{g_}')
                    shutil.rmtree(pdir(), ignore_errors=True); os.makedirs(pdir(), exist_ok=True)
                else:
                    d = studio_profile()
                    for k in ('onboarded', 'headphones', 'name'):
                        if k in r: d[k] = r[k]
                    json.dump(d, open(f'{pdir()}/profile.json', 'w'), indent=1)
                return self._send(200, studio_profile())
            if u.path == '/api/setup':   # first-use measurements: timing ("ta" on the clicks), range, voice colour
                what = q.get('what', ''); y, sr = sf.read(io.BytesIO(body), always_2d=True); x = y.mean(1)
                if what == 'timing':   # recording starts at the first click; the user says "ta" on clicks countin..clicks-1
                    bpm = float(q.get('bpm', 90)); beat = 60 / bpm; ci = int(q.get('countin', 4)); n = int(q.get('clicks', 12))
                    on = A.onsets_superflux(resample_poly(x, 22050, sr), wait_s=0.15)
                    offs = []
                    for k in range(ci, n):
                        c = [o - k * beat for o in on if -0.05 < o - k * beat < 0.6]
                        if c: offs.append(min(c))
                    if len(offs) < 5: return self._send(200, dict(error=f'heard {len(offs)} "ta"s on the clicks; try again a little louder'))
                    if np.std(offs) > 0.06: return self._send(200, dict(error=f'the "ta"s were uneven (±{round(float(np.std(offs)) * 1000)} ms); try again, right on each click'))
                    v = update_voice(timing=dict(offset_ms=round(float(np.median(offs)) * 1000), spread_ms=round(float(np.std(offs)) * 1000), n=len(offs)))
                    return self._send(200, dict(latency_ms=v['timing']['offset_ms'], spread_ms=v['timing']['spread_ms'], heard=len(offs)))
                if what in ('low', 'high'):
                    f0, vv = A.R.pyin_adaptive(resample_poly(x, 16000, sr))
                    m = 69 + 12 * np.log2(f0[~np.isnan(f0)] / 440) if np.any(~np.isnan(f0)) else np.array([])
                    if len(m) < 20: return self._send(200, dict(error='no steady note heard; hum a bit louder and longer'))
                    mid = float(np.median(m))
                    try: rg = list(json.load(open(voice_profile_path())).get('range_midi') or [None, None])
                    except Exception: rg = [None, None]
                    rg[0 if what == 'low' else 1] = round(mid, 2)
                    kw = dict(range_midi=rg)
                    if rg[0] is not None and rg[1] is not None: kw['comfort_midi'] = round((rg[0] + rg[1]) / 2, 2)
                    update_voice(**kw)
                    return self._send(200, dict(midi=round(mid, 1), note=A.note_name(int(round(mid)))))
                if what in ('ooh', 'ahh', 'eee', 'mmm', 'hhh'):
                    f = scorer().features(resample_poly(x, 24000, sr)); keep = f['pw'] > -30
                    if keep.sum() < 10: return self._send(200, dict(error='too quiet; try again a little louder'))
                    if what in ('mmm', 'hhh'): update_voice(log_flatness={what: round(float(np.nanmedian(f['lflat'][keep])), 3)})
                    else: update_voice(alpha_db={what: round(float(np.nanmedian(f['alpha'][keep])), 2)})
                    return self._send(200, dict(ok=True, what=what))
                return self._send(400, dict(error='unknown setup step'))
            if u.path == '/api/teach':  # record one drum sound a few times -> stored as labelled examples for the k-NN
                cls = q.get('cls', 'kick'); assert cls in A.CLASSES
                y, sr = sf.read(io.BytesIO(body), always_2d=True); x = y.mean(1)
                y22 = resample_poly(x, 22050, sr)
                on = list(A.onsets_superflux(y22, wait_s=0.18))  # isolated hits: long refractory window, no double triggers
                fs = A.D.features_for(y22, on)
                keep = [True] * len(fs)
                if fs:  # drop tails/breaths: keep hits within 18 dB of the loudest
                    top = max(A.D.level_db(f) for f in fs); keep = [A.D.level_db(f) > top - 18 for f in fs]
                # each teach session is a History entry (its audio + hit times): deleting it removes its examples
                tid = time.strftime('%Y%m%d-%H%M%S') + f'-teach-{cls}'
                sf.write(f'{LAB}/takes/{tid}.wav', x.astype(np.float32), sr)
                hits = [dict(t=round(float(t), 3), cls=cls) for t, k in zip(on, keep) if k]
                json.dump(dict(id=tid, mode='teach', cls=cls, hits=hits, opts={}, files={'orig': f'{tid}.wav'}, **({'profile': pid()} if pid() != 'me' else {})),
                          open(f'{LAB}/takes/{tid}.json', 'w'), indent=1)
                for f, k in zip(fs, keep):
                    if k: A.add_example([round(float(v), 5) for v in f], cls, src=tid)
                X, yl = A.load_examples()
                return self._send(200, dict(added=len(hits), cls=cls, id=tid, counts={c: yl.count(c) for c in A.CLASSES}, suspects=len(A.suspect_examples())))
            if u.path == '/api/clear_examples':  # start the drum-sound teaching over (the old file is kept as a backup)
                if os.path.exists(A.cal_path()): os.replace(A.cal_path(), A.cal_path() + time.strftime('.%Y%m%d-%H%M%S.bak'))
                return self._send(200, dict(counts={c: 0 for c in A.CLASSES}, suspects=0))
            if u.path == '/api/drop_suspects':  # remove taught sounds that look like another drum (to trash; not undoable per item)
                bad = {i for i, _, _ in A.suspect_examples()}
                if bad and os.path.exists(A.cal_path()):
                    lines = open(A.cal_path()).read().splitlines()
                    os.makedirs(f'{LAB}/trash', exist_ok=True)
                    with open(f'{LAB}/trash/rhythm_examples.jsonl', 'a') as fh: fh.write(''.join(lines[i] + '\n' for i in sorted(bad)))
                    open(A.cal_path(), 'w').write(''.join(l + '\n' for i, l in enumerate(lines) if i not in bad))
                X, yl = A.load_examples()
                return self._send(200, dict(removed=len(bad), counts={c: yl.count(c) for c in A.CLASSES}, suspects=len(A.suspect_examples())))
            if u.path in ('/api/delete', '/api/restore'):  # trash / un-trash a take: files + its feedback lines move to LAB/trash
                tid = json.loads(body)['id']; assert SAFE.match(tid)
                tr = f'{LAB}/trash'; os.makedirs(f'{tr}/takes', exist_ok=True); os.makedirs(f'{tr}/renders', exist_ok=True)
                src, dst = (LAB, tr) if u.path == '/api/delete' else (tr, LAB)
                moved = 0
                for sub in ('takes', 'renders'):
                    for f in os.listdir(f'{src}/{sub}'):
                        if f.startswith(tid + '.') or f.startswith(tid + '_'):
                            os.replace(f'{src}/{sub}/{f}', f'{dst}/{sub}/{f}'); moved += 1
                ex = A.move_examples(tid, A.cal_path(), f'{tr}/rhythm_examples.jsonl') if u.path == '/api/delete' else \
                    A.move_examples(tid, f'{tr}/rhythm_examples.jsonl', A.cal_path())   # taught / corrected drum sounds from this take
                fa, fb = f'{src}/feedback.jsonl', f'{dst}/feedback.jsonl'
                if os.path.exists(fa):
                    lines = open(fa).read().splitlines(); keep = [l for l in lines if f'"id": "{tid}"' not in l]
                    gone = [l for l in lines if f'"id": "{tid}"' in l]
                    if gone:
                        open(fa, 'w').write(''.join(l + '\n' for l in keep))
                        with open(fb, 'a') as fh: fh.write(''.join(l + '\n' for l in gone))
                return self._send(200, dict(ok=True, moved=moved, examples=ex))
            if u.path == '/api/feedback':
                r = json.loads(body); r['saved_at'] = time.strftime('%Y-%m-%d %H:%M:%S')
                if r.get('mode') == 'instrument' and str(r.get('verdict') or '').startswith('opt') and SAFE.match(str(r.get('id') or '')):
                    learn_pick(r['id'], int(r['verdict'][3:]))   # the owner's best-match pick becomes a calibration example
                with open(f'{LAB}/feedback.jsonl', 'a') as fh:
                    fh.write(json.dumps(r) + '\n')
                return self._send(200, {'ok': True})
            if u.path == '/api/edit_hits':   # the beat editor: added / removed / moved / re-classed hits -> answer key + kit
                r = json.loads(body); tid = r['id']; assert SAFE.match(tid)
                res = json.load(open(f'{LAB}/takes/{tid}.json'))
                if not res.get('grid'): return self._send(400, dict(error='the beat editor needs a take recorded with a tempo'))
                bpm, bars = float(res['bpm']), int(res['bars']); step = 60 / bpm / 4; N = bars * 16
                res.setdefault('hits_auto', [{k: v for k, v in h.items() if k != 'f'} for h in res['hits']])   # what the detector found
                seen, hits = set(), []
                for h in sorted(r['hits'], key=lambda h: (int(h['step']), str(h['cls']))):
                    s_, c_ = int(h['step']), h['cls']
                    if not (0 <= s_ < N) or c_ not in A.CLASSES or (s_, c_) in seen: continue
                    seen.add((s_, c_)); h2 = dict(h, step=s_, cls=c_); h2.setdefault('t', round(s_ * step, 3)); h2.setdefault('vel', 0.9)
                    if h2.get('f') and h2.get('cls_orig') and (c_ != h2['cls_orig'] or h2.get('learned')) and h2.get('learned') != c_:
                        A.set_example(h2['f'], c_, src=tid); h2['learned'] = c_   # a re-classed detected hit teaches the classifier
                    hits.append(h2)
                res['hits'] = hits; res['corrected_hits'] = [dict(step=h['step'], cls=h['cls']) for h in hits]
                res['codes']['kit'] = A.kit_code(hits, res['bpm'], bars)
                with LOCK:
                    y = renderer().render([res['codes']['kit']], bpm / 240, 1.0, cycles=bars)[0]
                if len(y):
                    norm_write(f'{LAB}/renders/{tid}_kit.wav', y); res.setdefault('files', {})['kit'] = f'{tid}_kit.wav'
                    if os.path.exists(f'{LAB}/renders/{tid}_orig.wav'):
                        xo, _ = sf.read(f'{LAB}/renders/{tid}_orig.wav'); n_ = min(len(xo), len(y))
                        mix = 0.5 * xo[:n_] / (np.max(np.abs(xo[:n_])) + 1e-9) + 0.5 * y[:n_] / (np.max(np.abs(y[:n_])) + 1e-9)
                        norm_write(f'{LAB}/renders/{tid}_kit_mix.wav', mix); res['files']['kit_mix'] = f'{tid}_kit_mix.wav'
                json.dump(res, open(f'{LAB}/takes/{tid}.json', 'w'), indent=1, default=float)
                return self._send(200, res)
            if u.path == '/api/correct_hit':
                r = json.loads(body); tid = r['id']; assert SAFE.match(tid)
                res = json.load(open(f'{LAB}/takes/{tid}.json'))
                h = res['hits'][int(r['index'])]; h['cls'] = r['cls']; h['how'] = 'user'
                A.set_example(h['f'], r['cls'], src=tid)   # re-clicking the same hit re-labels its example
                res['opts'].setdefault('params', {}).setdefault('overrides', []).append([h['t'], r['cls']])
                with LOCK:  # re-render the kit with the corrected classes (re-classifies other hits with what was learned)
                    return self._send(200, run(tid, 'rhythm', res['opts']))
        except Exception as ex:
            traceback.print_exc()
            return self._send(500, {'error': str(ex)})
        self._send(404, b'{}')

    def log_message(self, *a):
        pass


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8770
    renderer()
    print(f'Auralize Lab on http://127.0.0.1:{port}  (data in {LAB})', flush=True)
    ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
