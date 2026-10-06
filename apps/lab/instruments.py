"""Instrument matcher (Perform: "it sounded like a trumpet") and its per-user calibration (owner, 2026-10-06).

Categories narrow the 114 melodic GM presets (General MIDI soundfonts, sound-fx group left out); the user may also pick
specific instruments, or nothing. Calibration: for each preset the Lab plays its sound at three notes about a fifth
apart (placed for the user's voice) and records the user's impression with the instrument underneath. Each imitated
note becomes a "unit" (units.unit_features, the same descriptors as the preset units), so a new take can be matched
voice-to-voice against how this user imitates each instrument, instead of voice-to-instrument (VocalSketch, voice to
acoustic instrument directly: family top-1 only 0.18).
"""
import json, os, time
import numpy as np

UNITS = '/mnt/data/Auralize/units/presets.json'
CATEGORIES = [  # user-facing category -> GM families
    ('Keys & piano', ['piano', 'organ']), ('Mallets & bells', ['chromatic perc']), ('Guitar', ['guitar']), ('Bass', ['bass']),
    ('Strings', ['strings']), ('Choir & ensemble', ['ensemble']), ('Brass', ['brass']), ('Woodwind', ['reed', 'pipe']),
    ('Synth lead', ['synth lead']), ('Synth pad', ['synth pad']), ('Synth FX', ['synth fx']), ('World', ['ethnic']),
    ('Percussion', ['percussive']),
]
FAM2CAT = {f: c for c, fs in CATEGORIES for f in fs}
# playing ranges (MIDI) by family, with specific instruments overriding
FAMILY_RANGE = {'piano': (36, 96), 'organ': (36, 91), 'chromatic perc': (60, 96), 'guitar': (40, 83), 'bass': (28, 55),
                'strings': (43, 88), 'ensemble': (43, 81), 'brass': (40, 80), 'reed': (46, 84), 'pipe': (60, 96),
                'synth lead': (40, 84), 'synth pad': (36, 84), 'synth fx': (40, 84), 'ethnic': (48, 84), 'percussive': (40, 72)}
NAME_RANGE = {'violin': (55, 96), 'viola': (48, 84), 'cello': (36, 76), 'contrabass': (28, 55), 'harp': (36, 96), 'timpani': (40, 55),
              'trumpet': (54, 82), 'trombone': (40, 72), 'tuba': (28, 58), 'french_horn': (41, 77), 'soprano_sax': (56, 87),
              'alto_sax': (49, 80), 'tenor_sax': (44, 75), 'baritone_sax': (36, 68), 'oboe': (58, 91), 'english_horn': (52, 81),
              'bassoon': (34, 72), 'clarinet': (50, 91), 'piccolo': (74, 102), 'flute': (60, 96), 'recorder': (72, 98),
              'glockenspiel': (79, 105), 'xylophone': (65, 100), 'marimba': (45, 96), 'vibraphone': (53, 89), 'tubular': (60, 77),
              'celesta': (60, 100), 'choir': (48, 79), 'voice': (48, 79), 'taiko': (36, 60), 'melodic_tom': (40, 64), 'accordion': (53, 89),
              'harmonica': (60, 84), 'bagpipe': (55, 77), 'kalimba': (48, 79), 'whistle': (72, 96), 'ocarina': (60, 84)}
NOTE_S, PAUSE_S, LEAD_CLICKS, CLICK_S = 1.0, 0.5, 3, 0.5   # each note 1 s, 0.5 s apart; 3 lead-in clicks 0.5 s apart
NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']


def note_name(m):
    return NAMES[m % 12] + str(m // 12 - 1)


def presets():
    P = json.load(open(UNITS))
    out = []
    for name, p in sorted(P.items()):
        if p['family'] not in FAM2CAT: continue
        out.append(dict(name=name, label=name[3:].replace('_', ' ').capitalize(), family=p['family'], category=FAM2CAT[p['family']], n=p['n']))
    order = {c: i for i, (c, _) in enumerate(CATEGORIES)}
    return sorted(out, key=lambda p: (order[p['category']], p['label']))


def natural_range(name, family):
    for k, r in NAME_RANGE.items():
        if k in name: return r
    return FAMILY_RANGE.get(family, (40, 84))


def calib_notes(name, family, voice=(45, 64)):
    """Three notes about a fifth apart: centred on the voice where the instrument can play there, else in the middle of
    the instrument's own range (the user then imitates it an octave away)."""
    lo, hi = natural_range(name, family)
    vc = (voice[0] + voice[1]) / 2
    if hi - lo >= 14:
        c = int(round(min(max(vc, lo + 7), hi - 7)))
        return [c - 7, c, c + 7]
    c = (lo + hi) // 2; h = max(2, (hi - lo) // 2 - 1)
    return [c - h, c, c + h]


def unit_code(name, n, notes):
    """The three notes with pauses: slots of 0.5 s (cycle = 9 slots): note @2 (1 s), rest, note @2, rest, note @2, rest."""
    pat = ' ~ '.join(f'{note_name(m)}@2' for m in notes) + ' ~'
    cps = 1.0 / (len(notes) * (NOTE_S + PAUSE_S))
    return f'setcps({cps:.6f})\nnote("{pat}").s("{name}").n({n})', cps


def note_windows(notes):
    """(start, end) of each note in s from the first note's start."""
    return [(i * (NOTE_S + PAUSE_S), i * (NOTE_S + PAUSE_S) + NOTE_S) for i in range(len(notes))]


def calib_path(lab, name):
    return f'{lab}/calib/{name}.json'


def load_calibrations(lab):
    d = f'{lab}/calib'; out = {}
    if os.path.isdir(d):
        for f in os.listdir(d):
            if f.endswith('.json'):
                try:
                    c = json.load(open(f'{d}/{f}')); out[c['name']] = c
                except Exception:
                    pass
    return out


def imitation_units(x48, notes, lead_s, S, sr=48000):
    """Cut the user's recording into the three imitated notes (times known from the playback) and describe each."""
    from scipy.signal import resample_poly
    import units as U
    out = []
    for (a, b), m in zip(note_windows(notes), notes):
        i0, i1 = int((lead_s + a - 0.05) * sr), int((lead_s + b + 0.25) * sr)
        seg = x48[max(0, i0):max(0, i1)]
        if len(seg) < int(0.3 * sr):
            out.append(None); continue
        u = U.unit_features(S.features(resample_poly(seg, 1, 2)), dur=NOTE_S)
        u['target_midi'] = m
        out.append({k: (float(v) if isinstance(v, (np.floating, float, int)) and v is not None else v) for k, v in u.items()})
    return out


def rank_calibrated(vu, calibs, candidates):
    """Voice-to-voice: distance from a take's unit to this user's imitation units of each calibrated candidate (the
    imitated note nearest in pitch counts most). Returns [(distance, preset)] best first."""
    import match as M
    def vec(u): return np.array([M._vec(u)[f] / M.SPREAD[f] for f in M.FEATS])
    v = vec(vu); m0 = vu.get('f0_midi'); out = []
    for name in candidates:
        c = calibs.get(name)
        if not c: continue
        ds = []
        for u in c.get('units') or []:
            if not u: continue
            d = float(np.abs(vec(u) - v).sum())
            if m0 is not None and u.get('f0_midi') is not None:
                d += 0.15 * min(abs(u['f0_midi'] - m0), 24) / 12      # pitch distance: a small tie-breaker
            ds.append(d)
        if ds: out.append((min(ds), name))
    return sorted(out)
