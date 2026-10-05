"""Apply text-hint constraints (L15; produced by the local LLM in spikes/hints, schema spikes/hints/schema.json) to
the deterministic search. Principle: the hint NARROWS the search space; the audio still decides the values.

  replicate_ranges(c, structs) -> (structs filtered by wave/route, parameter range overrides, fx on/off, library words)
  filter_presets(c, ranking)   -> ranking with presets outside the hinted families/role removed (never empties it)
"""
import json, os
import synthtpl as T

LIB = json.load(open(os.environ.get('AURALIZE_LIBRARY', '/home/xesun/projects/Auralize/spikes/descriptors/library.json')))['words']
WAVE = {'sine': 'sine', 'triangle': 'triangle', 'saw': 'sawtooth', 'square': 'square'}
LEVEL = {'light': 0.35, 'heavy': 0.8}
ROLE_FAMILIES = {'bass': {'bass', 'synth lead', 'brass', 'strings'}, 'pad': {'synth pad', 'ensemble', 'organ', 'strings', 'synth fx'},
                 'lead': {'synth lead', 'brass', 'reed', 'pipe', 'strings', 'guitar', 'organ'}, 'keys': {'piano', 'organ', 'chromatic perc'},
                 'pluck': {'guitar', 'piano', 'chromatic perc', 'strings', 'ethnic'}, 'chords': {'piano', 'organ', 'guitar', 'synth pad', 'ensemble', 'strings'},
                 'arp': {'synth lead', 'chromatic perc', 'piano', 'guitar'}}
SYNTH = {'synth lead', 'synth pad', 'synth fx'}


def replicate_ranges(c, structs):
    """Return (structs, ranges, fx, words): template choices and parameter ranges implied by the hint."""
    if not c:
        return structs, {}, None, []
    out = list(structs)
    w = WAVE.get(c.get('wave', 'any'))
    if w:
        keep = [s for s in out if s.tone and s.wave == w]
        out = keep or [s.variant(wave=w) for s in out[:1] if s.tone] or out
    if c.get('wave') == 'noise':
        out = [s for s in out if not s.tone] or out
    r = {}
    b = c.get('brightness', 'any')
    if b == 'dark': r['cut'] = (60, 1500)
    if b == 'bright': r['cut'] = (3000, 18000)
    a = c.get('attack', 'any')
    if a == 'soft': r['att'] = (0.05, 0.5)
    if a == 'sharp': r['att'] = (0.001, 0.012)
    sus = c.get('sustain', 'any')
    if sus == 'short': r['sus'] = (0.0, 0.3); r['dec'] = (0.005, 0.35)
    if sus == 'long': r['sus'] = (0.6, 1.0); r['rel'] = (0.1, 1.0)
    n = c.get('noisiness', 'any')
    if n == 'clean': r['ng'] = (0.0, 0.05); r['nz'] = (0.0, 0.02)
    if n == 'noisy': r['ng'] = (0.3, 1.5)
    eff = c.get('effects', {}) or {}
    fx = None
    lv = {k: eff.get(k, 'any') for k in ('crush', 'distort', 'room', 'delay', 'vibrato')}
    if any(v in ('light', 'heavy') for k, v in lv.items() if k != 'vibrato'):
        fx = True
        if lv['crush'] == 'light': r['crush'] = (7, 12)
        if lv['crush'] == 'heavy': r['crush'] = (2, 6)
        if lv['distort'] in LEVEL: r['dist'] = (0.2, 0.8) if lv['distort'] == 'light' else (0.8, 2.0)
        if lv['room'] in LEVEL: r['room'] = (0.15, 0.45) if lv['room'] == 'light' else (0.5, 0.9)
        if lv['delay'] in LEVEL: r['delay'] = (0.1, 0.35) if lv['delay'] == 'light' else (0.35, 0.7)
    if all(lv[k] == 'off' for k in ('crush', 'distort', 'room', 'delay')):
        fx = False
    if lv['vibrato'] == 'off': r['vibmod'] = (0.0, 0.001)
    if lv['vibrato'] == 'light': r['vibmod'] = (0.05, 0.3)
    if lv['vibrato'] == 'heavy': r['vibmod'] = (0.4, 2.0)
    out = [s.variant(ranges=dict(s.ranges, **{k: v for k, v in r.items() if k in s.index}), fx=(s.fx if fx is None else fx)) for s in out]
    return out, r, fx, [w for w in c.get('words', []) if w in LIB]


def library_codes(words, phrase):
    """Library patches for hinted words, re-targeted to the take's own note pattern (an extra option to offer)."""
    out = []
    for w in words:
        code = LIB[w]['code']
        out.append((w, code.replace('{P}', phrase)))
    return out


def filter_presets(c, ranking, family_of):
    """ranking: [(score, name, ...)]; keeps presets in the hinted families / role; never returns an empty list."""
    if not c:
        return ranking
    inc = set(c.get('families_include') or []); exc = set(c.get('families_exclude') or [])
    if 'synth' in inc: inc = (inc - {'synth'}) | SYNTH
    if 'synth' in exc: exc = (exc - {'synth'}) | SYNTH
    role = ROLE_FAMILIES.get(c.get('role', 'none'))
    def ok(nm):
        f = family_of(nm)
        if f in exc or ('acoustic' in exc and f not in SYNTH): return False
        if inc and f not in inc: return False
        if role and not inc and f not in role: return False
        return True
    kept = [r for r in ranking if ok(r[1])]
    return kept or ranking
