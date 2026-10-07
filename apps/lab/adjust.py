"""Adjectives for adjusting a fitted sound (owner, 2026-10-06: "needs more ___ / needs less ___ ... click refit").

Every word moves fixed aspects of the synth in a fixed direction, deterministically:
  quick  : a code edit (any layer, also instrument presets and older takes), e.g. brighter = filter cutoff x2
  refit  : the same words as limits on the fitted patch's parameters (brighter = cutoff >= 1.6x the fitted value);
           a short search then re-fits everything else to the voice inside those limits (replicate_lines.refit_excerpt)
"""
import re

# key, row label, "less" label, "more" label, what it changes (shown as a hint)
WORDS = [
    ('bright', 'Brightness', 'darker', 'brighter', 'filter cutoff, filter sweep'),
    ('warm', 'Warmth', 'colder / thinner', 'warmer', 'softer top end, less resonance and grit'),
    ('punch', 'Punch', 'softer attack', 'punchier', 'attack time, decay, filter snap'),
    ('sustain', 'Sustain', 'shorter / plucky', 'longer notes', 'sustain level, decay, release'),
    ('squelch', 'Squelch', 'less resonant', 'more resonant / wah', 'filter resonance and sweep'),
    ('grit', 'Grit', 'cleaner', 'grittier / crunchy', 'distortion, bit-crush'),
    ('buzz', 'Buzz', 'smoother', 'buzzier', 'wave shape (triangle / saw), FM'),
    ('wobble', 'Wobble', 'steadier', 'more vibrato', 'vibrato depth'),
    ('space', 'Space', 'drier', 'more reverb', 'reverb amount'),
    ('echo', 'Echo', 'less echo', 'more echo', 'delay amount and feedback'),
    ('swoop', 'Swoop', 'less scoop', 'more scoop', 'pitch envelope at the start of notes'),
    ('air', 'Air', 'less breath', 'more breath', 'noise in the tone'),
    ('glide', 'Glide', 'no glide', 'more glide', 'portamento between touching notes'),
]
WORD_KEYS = [w[0] for w in WORDS]
LIMITS = dict(lpf=(60, 18000), hpf=(20, 4000), coarse=(1, 16), roomsize=(0, 10), attack=(0.001, 2), decay=(0.005, 4), sustain=(0, 1), release=(0.005, 3),
              lpq=(0, 20), lpenv=(-8, 8), lpdecay=(0.005, 2), vib=(0.5, 12), vibmod=(0, 2), fm=(0, 10), noise=(0, 0.5),
              distort=(0, 3), crush=(2, 16), room=(0, 0.95), delay=(0, 0.9), delayfeedback=(0, 0.85), delaytime=(0.03, 1),
              penv=(-36, 36), pdecay=(0.001, 2))
NUM = re.compile(r'(?<![@\w.])-?\d+(?:\.\d+)?(?:e-?\d+)?')


def fmt(v):
    v = float(v)
    return f'{v:.0f}' if abs(v) >= 100 else f'{v:.3g}'


def _ctrl(name):
    return re.compile(r'\.' + name + r'\((?P<arg>"[^"]*"|[^()"]*)\)')


def get(code, name):
    m = _ctrl(name).search(code)
    if not m: return None
    a = m.group('arg')
    if a.startswith('"'):
        xs = [float(x) for x in NUM.findall(a)]
        return max(xs, key=abs) if xs else None
    try: return float(a)
    except ValueError: return None


def _clamp(name, x):
    lo, hi = LIMITS.get(name, (-1e9, 1e9))
    return min(hi, max(lo, x))


def scale(code, name, fn):
    """Apply fn to every number of every .name(...) argument (a number or a mini-notation pattern: weights after @ and
    note names are left alone)."""
    def rep(m):
        a = m.group('arg')
        if a.startswith('"'):
            a = NUM.sub(lambda n: fmt(_clamp(name, fn(float(n.group(0))))), a)
        else:
            try: a = fmt(_clamp(name, fn(float(a))))
            except ValueError: pass
        return f'.{name}({a})'
    return _ctrl(name).sub(rep, code)


def remove(code, *names):
    for n in names: code = _ctrl(n).sub('', code)
    return code


def _note_line(lines):
    """The tone line: the note pattern, else a sample line (an Audio layer's s("rec_..."))."""
    return next((i for i, l in enumerate(lines) if 'note(' in l), next((i for i, l in enumerate(lines) if '.s("' in l or l.lstrip().startswith('s("')), None))


def add_tone(code, chain):
    """Append controls to the tone (note) line's chain, before a trailing comma of a stack."""
    lines = code.split('\n'); i = _note_line(lines)
    if i is None: return code
    l = lines[i].rstrip(); comma = l.endswith(',')
    lines[i] = (l[:-1] if comma else l) + chain + (',' if comma else '')
    return '\n'.join(lines)


def add_end(code, chain):
    """Append to the whole expression (a stack or a single chain): effects."""
    return code.rstrip() + chain


def has(code, name):
    return bool(_ctrl(name).search(code))


def is_synth(code):
    return bool(re.search(r'\.s\("(sine|triangle|square|sawtooth)"\)', code))


def _bars(code):
    m = re.search(r'\.portamento\([^,()]*,\s*(\d+)\)', code)
    if m: return int(m.group(1))
    m = re.search(r'note\("<(.*?)>"\)', code)
    return max(1, len(re.findall(r'\[', m.group(1)))) if m else 1


OPEN_CUT = 9000   # a low-pass at or above this is open: opening it more is hardly heard


def beat_s(code):
    """One beat in seconds, from the code's setcps (an echo lands on the beat grid)."""
    m = re.search(r'setcps\(([0-9.]+)/60/4\)', code)
    if m: return 60.0 / float(m.group(1))
    m = re.search(r'setcps\(([0-9.]+)\)', code)
    return 1.0 / (4 * float(m.group(1))) if m else 0.5


def quick(code, words):
    """words: {key: +1 (more) / -1 (less)}. Returns (new code, [what changed]).
    One step is meant to be clearly audible (owner, 2026-10-06: "I dont hear much difference from the adjust buttons,
    make them do more"); a word can be applied again for more. Sample sounds (instruments, drums, plain recordings) get
    their own edits where a synth control doesn't exist. Sizes measured with bench_quick.py."""
    did = []
    synth = is_synth(code)
    for key in WORD_KEYS:
        d = words.get(key)
        if not d: continue
        before = code
        if key == 'bright':
            if d > 0:
                if has(code, 'lpf') and (get(code, 'lpf') or 0) < OPEN_CUT: code = scale(code, 'lpf', lambda x: x * 3.0)
                else: code = scale(code, 'hpf', lambda x: x * 1.8) if has(code, 'hpf') else add_tone(code, '.hpf(%d)' % (500 if 'note(' in code else 250))   # samples / an open filter: thin out the body (drums / recordings: keep the kick and the voice)
                if has(code, 'lpenv'): code = scale(code, 'lpenv', lambda x: x * 1.5 if x > 0 else x * 0.5)
            else:
                code = scale(code, 'lpf', lambda x: min(x / 3.0, 2500)) if has(code, 'lpf') else add_tone(code, '.lpf(1000)')
                code = scale(code, 'hpf', lambda x: x * 0.5)
                if has(code, 'lpenv'): code = scale(code, 'lpenv', lambda x: x * 0.5 if x > 0 else x)
        elif key == 'warm':
            if d > 0:
                code = scale(code, 'lpq', lambda x: x * 0.3); code = scale(code, 'distort', lambda x: x * 0.4); code = scale(code, 'hpf', lambda x: x * 0.5)
                code = scale(code, 'lpf', lambda x: min(x * 0.5, 3000)) if has(code, 'lpf') else add_tone(code, '.lpf(1400).lpq(0.3)')
                code = remove(code, 'crush', 'coarse'); code = scale(code, 'noise', lambda x: x * 0.4); code = scale(code, 'fm', lambda x: x * 0.5)
            else:
                if (get(code, 'lpf') or 0) < OPEN_CUT: code = scale(code, 'lpf', lambda x: x * 1.6)
                code = scale(code, 'hpf', lambda x: x * 2) if has(code, 'hpf') else add_tone(code, '.hpf(450).hpq(0)' if 'note(' in code else '.hpf(200)')   # (no resonance: its bump darkened)
        elif key == 'punch':
            if d > 0:
                code = scale(code, 'attack', lambda x: x * 0.3)
                if has(code, 'decay'): code = scale(code, 'decay', lambda x: x * 0.6); code = scale(code, 'sustain', lambda x: x * 0.7)
                elif not synth: code = add_tone(code, '.decay(0.2).sustain(0.4)')   # samples: a sharp accent, then the body drops
                if has(code, 'lpenv'): code = scale(code, 'lpenv', lambda x: max(2.0, x * 1.6))
                elif synth: code = add_tone(code, '.lpenv(2.5).lpattack(0.002).lpdecay(0.12).lpsustain(0.3)')
            else:
                code = scale(code, 'attack', lambda x: max(0.08, x * 3)) if has(code, 'attack') else add_tone(code, '.attack(0.08)')
                code = scale(code, 'lpenv', lambda x: x * 0.4)
        elif key == 'sustain':
            if d > 0:
                code = scale(code, 'sustain', lambda x: min(1.0, x * 1.5 + 0.25)); code = scale(code, 'decay', lambda x: x * 2)
                code = scale(code, 'release', lambda x: x * 2.5) if has(code, 'release') else add_tone(code, '.release(0.8)')
                if not synth: code = scale(code, 'clip', lambda x: x * 1.5) if has(code, 'clip') else add_tone(code, '.clip(1.5)')   # samples: notes held longer
            else:
                code = scale(code, 'decay', lambda x: x * 0.5); code = scale(code, 'release', lambda x: x * 0.4); code = scale(code, 'clip', lambda x: x * 0.6)
                code = scale(code, 'sustain', lambda x: x * 0.25) if has(code, 'sustain') else add_tone(code, '.decay(0.15).sustain(0)')
        elif key == 'squelch':
            if d > 0:   # a resonant peak where it is heard (a wah, not a 10 kHz whistle) swept by the filter envelope
                if has(code, 'lpf'): code = scale(code, 'lpf', lambda x: min(x, 2000))
                code = scale(code, 'lpq', lambda x: max(10.0, x * 2)) if has(code, 'lpq') else add_tone(code, '.lpq(12)' if has(code, 'lpf') else '.lpf(1000).lpq(14)')
                code = scale(code, 'lpenv', lambda x: max(2.0, abs(x) * 2)) if has(code, 'lpenv') else add_tone(code, '.lpenv(3).lpattack(0.005).lpdecay(0.25).lpsustain(0.15)')
            else:
                code = scale(code, 'lpq', lambda x: x * 0.25); code = scale(code, 'lpenv', lambda x: x * 0.4)
        elif key == 'grit':
            if d > 0:   # samples sit well below full scale, where distortion alone hardly bites: crushing does
                code = scale(code, 'distort', lambda x: max(1.0, x * 2)) if has(code, 'distort') else add_end(code, '.distort(%s)' % ('0.8' if synth else '1'))
                code = scale(code, 'crush', lambda x: max(4, x - 2)) if has(code, 'crush') else add_end(code, '.crush(%d)' % (10 if synth else 7))
            else:
                g = get(code, 'distort')
                code = remove(code, 'distort') if g is None or g * 0.2 < 0.05 else scale(code, 'distort', lambda x: x * 0.2)
                code = remove(code, 'crush', 'coarse', 'shape')
        elif key == 'buzz':
            if d > 0:
                if re.search(r'\.s\("(sine|triangle)"\)', code): code = re.sub(r'\.s\("(sine|triangle)"\)', '.s("sawtooth")', code)
                if has(code, 'fm'): code = scale(code, 'fm', lambda x: max(1.5, x * 2))
                elif synth: code = add_tone(code, '.fm(2.5).fmh(2).fmdecay(1).fmsustain(0.7)')
                else: code = scale(code, 'coarse', lambda x: min(16, x + 3)) if has(code, 'coarse') else add_tone(code, '.coarse(6)')   # samples: a lo-fi buzz
            else:
                if re.search(r'\.s\("(sawtooth|square)"\)', code): code = re.sub(r'\.s\("(sawtooth|square)"\)', '.s("triangle")', code)
                g = get(code, 'fm')
                if g is not None:
                    code = remove(code, 'fm', 'fmh', 'fmdecay', 'fmsustain', 'fmattack') if g * 0.3 < 0.05 else scale(code, 'fm', lambda x: x * 0.3)
                if not synth:
                    code = remove(code, 'coarse', 'shape')
                    code = scale(code, 'lpf', lambda x: x * 0.6) if has(code, 'lpf') else add_tone(code, '.lpf(2200).lpq(0.3)')   # (a plain lpf's slight peak raised the top)
        elif key == 'wobble':
            if d > 0:
                code = scale(code, 'vibmod', lambda x: max(0.5, x * 2.5)) if has(code, 'vibmod') else add_tone(code, '.vib(5.5).vibmod(0.6)')
            else:
                code = remove(code, 'vib', 'vibmod')
        elif key == 'space':
            if d > 0:
                code = scale(code, 'room', lambda x: x + 0.3) if has(code, 'room') else add_end(code, '.room(0.6)')
                code = scale(code, 'roomsize', lambda x: max(4.0, x * 1.5)) if has(code, 'roomsize') else add_end(code, '.roomsize(4)')
            else:
                g = get(code, 'room')
                if g is not None: code = remove(code, 'room', 'size', 'roomsize') if g * 0.3 < 0.03 else scale(code, 'room', lambda x: x * 0.3)
        elif key == 'echo':
            if d > 0:
                if has(code, 'delay'):
                    code = scale(code, 'delay', lambda x: x + 0.25); code = scale(code, 'delayfeedback', lambda x: x + 0.15)
                else: code = add_end(code, '.delay(0.45).delaytime(%s).delayfeedback(0.45)' % fmt(0.75 * beat_s(code)))   # a dotted eighth
            else:
                g = get(code, 'delay')
                if g is not None:
                    code = remove(code, 'delay', 'delaytime', 'delayfeedback') if g * 0.3 < 0.03 else scale(code, 'delay', lambda x: x * 0.3)
        elif key == 'swoop':
            if d > 0:
                code = scale(code, 'penv', lambda x: x * 2) if has(code, 'penv') else add_tone(code, '.penv(-7).panchor(0).psustain(0).pattack(0.002).pdecay(0.12)')
            else:
                g = get(code, 'penv')
                if g is not None:
                    code = remove(code, 'penv', 'panchor', 'psustain', 'pattack', 'pdecay') if abs(g) * 0.3 < 0.3 else scale(code, 'penv', lambda x: x * 0.3)
        elif key == 'air':
            if d > 0: code = scale(code, 'noise', lambda x: max(0.12, x * 2.5)) if has(code, 'noise') else (add_tone(code, '.noise(0.15)') if synth else code)
            else: code = remove(code, 'noise')
        elif key == 'glide':
            if d > 0:
                if has(code, 'portamento'):
                    code = re.sub(r'\.portamento\(([0-9.e-]+)', lambda m: f'.portamento({fmt(min(0.5, float(m.group(1)) * 2))}', code)
                elif synth:
                    code = re.sub(r'(note\("[^"]*"\))', lambda m: m.group(1) + f'.portamento(0.15, {_bars(code)})', code, count=1)
            else:
                code = re.sub(r'\.glide\("[^"]*"\)', '', code); code = re.sub(r'\.portamento\([^)]*\)', '', code)
        if code != before:
            w = WORDS[WORD_KEYS.index(key)]; did.append(w[3] if d > 0 else w[2])
    return code, did


def can(code):
    """{word: [less possible, more possible]} for a code edit (a sample has no oscillator noise to add, a dry sound no
    reverb to take away)."""
    return {k: [quick(code, {k: -1})[0] != code, quick(code, {k: 1})[0] != code] for k in WORD_KEYS}


def summary(words):
    """'brighter, less reverb' for labels."""
    out = []
    for key in WORD_KEYS:
        d = words.get(key)
        if d: w = WORDS[WORD_KEYS.index(key)]; out.append(w[3] if d > 0 else w[2])
    return ', '.join(out)


# ---- refit: the words as limits on the patch's parameters (synthtpl names) --------------------------------------
REFIT_POST = {'swoop', 'glide'}
FX_RANGE = dict(dist=(0, 2), crush=(2, 16), room=(0, 0.9), delay=(0, 0.7), dtime=(0.03, 0.5), dfb=(0, 0.8))   # synthtpl.FX   # not fit parameters in line mode: applied as a code edit after the refit


# natural ranges of the parameters a word may push past the fit's own caps (synthtpl: nz 0..1, vibmod, FX)
NATURAL = dict(FX_RANGE, nz=(0, 0.3), vibmod=(0, 2), fm=(0, 10), lpq=(0, 15))

def refit_limits(st, v, words):
    """Returns (structure changes, parameter ranges, simplification toggles to protect, words left for a code edit)."""
    kw, R, protect, post_more = {}, {}, [], {}
    def rng(name, lo, hi):
        """Limit a parameter to [lo, hi] inside its own range; a request beyond the range end pins it to that end.
        The fit's own caps (the anti-static noise cap, a clean option's distortion cap, the wet option's reverb floor,
        the voice's vibrato depth) don't bound an explicit request: the parameter's natural range does."""
        if name not in st.index and not (st.fx or kw.get('fx')): return
        lo0, hi0 = (st.ranges.get(name) or next(((p.lo, p.hi) for p in st.params if p.name == name), FX_RANGE.get(name, (lo, hi))))
        if name in NATURAL: lo0, hi0 = min(lo0, NATURAL[name][0]), max(hi0, NATURAL[name][1])
        lo, hi = min(max(lo0, lo), hi0), max(min(hi0, hi), lo0)
        if lo > hi: hi = lo   # a "more" request above its own cap: the lower bound wins
        span = 0.03 * (hi0 - lo0)
        if hi - lo < 1e-9:
            lo, hi = (hi0 - span, hi0) if lo >= hi0 else (lo0, lo0 + span) if hi <= lo0 else (lo, min(hi0, lo + span))
        R[name] = (lo, hi)
    g = lambda k, d=0.0: float(v.get(k, d))
    def keep(name, side):
        """An unrequested parameter that moves the same quality may not undo the request (bench_words.py: "darker"
        refits came out brighter, the filter envelope / FM / distortion re-fitted to the voice's brightness): a
        one-sided bound at its fitted value, inside the fit's own range."""
        if name in R or name not in st.index: return
        lo0, hi0 = st.ranges.get(name) or next(((p.lo, p.hi) for p in st.params if p.name == name), (None, None))
        if lo0 is None: return
        b = min(hi0, max(lo0, g(name, lo0))); span = 0.003 * (hi0 - lo0)
        R[name] = (lo0, max(b, lo0 + span)) if side < 0 else (min(b, hi0 - span), hi0) if side > 0 else (max(lo0, b - span), min(hi0, b + span))
    def brightness_allies(d):   # d > 0 brighter, d < 0 darker: nothing else may brighten / darken it back
        for q in ('lpenv', 'fm', 'fmh', 'dist', 'nz'): keep(q, d)
        for q in ('lpa', 'lpd', 'lps'): keep(q, 0)   # the filter envelope's shape stays as fitted (only its amount moves)
        if d < 0: keep('att', 1)   # a sharper attack would add a bright click
    cut_floor = (st.ranges.get('cut') or (60, 18000))[0]
    for key in WORD_KEYS:
        d = words.get(key)
        if not d or key in REFIT_POST: continue
        if key == 'bright':
            rng('cut', g('cut', 2000) * 2.5, 18000) if d > 0 else rng('cut', cut_floor, max(cut_floor * 1.05, min(2500, g('cut', 2000) / 2.5)))
            brightness_allies(d)
            if d > 0 and g('cut', 2000) >= OPEN_CUT: post_more['bright'] = 1   # the filter is already open: thin the body after the refit
        elif key == 'warm':
            if d > 0: rng('cut', cut_floor, max(cut_floor * 1.05, min(3000, g('cut', 2000) * 0.5))); rng('lpq', 0, g('lpq') * 0.3 + 0.01); rng('fm', 0, g('fm') * 0.4 + 0.01)
            else:
                rng('cut', g('cut', 2000) * 2.0, 18000)
                if g('cut', 2000) >= OPEN_CUT: post_more['warm'] = -1
            brightness_allies(-d)
        elif key == 'punch':
            if d > 0: rng('att', 0.001, max(0.0015, g('att', 0.01) * 0.3)); rng('lpenv', max(2.0, g('lpenv') * 1.5), 6); protect.append('no filter env')
            else: rng('att', max(0.05, g('att', 0.01) * 4), 0.5)
        elif key == 'sustain':
            if d > 0: rng('sus', min(0.95, g('sus', 0.5) + 0.3), 1); rng('rel', min(0.9, g('rel', 0.1) * 2.5), 1)
            else: rng('sus', 0, g('sus', 0.5) * 0.2 + 0.01); rng('dec', 0.005, max(0.01, g('dec', 0.2) * 0.4))
        elif key == 'squelch':
            if d > 0:   # the resonant peak sits at the cutoff: bring it down where it can be heard (a wah, not a 14 kHz whistle)
                rng('lpq', max(10.0, g('lpq') * 2), 15); rng('lpenv', max(2.0, g('lpenv') * 1.5), 6); protect += ['no resonance', 'no filter env']
                rng('cut', cut_floor, max(cut_floor * 1.5, min(g('cut', 2000), 2500)))
            else: rng('lpq', 0, g('lpq') * 0.25 + 0.01)
        elif key == 'grit':
            kw['fx'] = True
            if d > 0: rng('dist', max(0.8, g('dist') * 2), 2); protect.append('no distort')
            else: rng('dist', 0, g('dist') * 0.2 + 1e-3); rng('crush', 15, 16); keep('cut', -1); keep('fm', -1)   # cleaner, not brighter
        elif key == 'buzz':
            if d > 0:
                if st.wave in ('sine', 'triangle'): kw['wave'] = 'sawtooth'
                rng('fm', max(1.5, g('fm') * 2), 10); protect.append('no FM')
            else:
                if st.wave in ('sawtooth', 'square'): kw['wave'] = 'triangle'
                rng('fm', 0, g('fm') * 0.3 + 1e-3)
        elif key == 'wobble':
            if d > 0: rng('vibmod', max(0.5, g('vibmod') * 2.5), 2); rng('vib', 4, 7.5); protect.append('no vibrato')
            else: rng('vibmod', 0, g('vibmod') * 0.3 + 1e-3)
        elif key == 'space':
            kw['fx'] = True
            if d > 0: rng('room', max(0.6, g('room') + 0.35), 0.9); protect.append('no room')
            else: rng('room', 0, g('room') * 0.3 + 1e-3)
        elif key == 'echo':
            kw['fx'] = True
            if d > 0: rng('delay', max(0.45, g('delay') + 0.25), 0.7); rng('dfb', 0.35, 0.8); protect.append('no delay')
            else: rng('delay', 0, g('delay') * 0.3 + 1e-3)
        elif key == 'air':
            if d > 0: rng('nz', max(0.12, g('nz') * 2.5), 0.3); protect.append('no osc noise')
            else: rng('nz', 0, 1e-4)
    if kw.get('fx') and not st.fx:   # effects switched on for this refit: the ones nobody asked for stay off
        for name, off in (('dist', (0.0, 0.02)), ('crush', (15.5, 16.0)), ('room', (0.0, 0.01)), ('delay', (0.0, 0.01))):
            R.setdefault(name, off)
    post = dict({k: d for k, d in words.items() if k in REFIT_POST and d}, **post_more)
    return kw, R, protect, post
