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
from home import HOME

UNITS = f'{HOME}/units/presets.json'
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


def mfcc_feats(seg, sr=48000):
    """Timbre of one imitated note: MFCC 1-19 mean and std over its loud frames (38 numbers). Voice-to-voice this is
    what tells instruments apart (owner's 49 calibrations, leave one note out: instrument top-1 0.375 vs 0.09 with the
    8 sound-unit features alone; with both 0.382, top-3 0.646; category top-1 0.597, top-3 0.868)."""
    import librosa
    from scipy.signal import resample_poly
    s22 = resample_poly(np.asarray(seg, float), 22050, sr)
    if len(s22) < 2048: s22 = np.pad(s22, (0, 2048 - len(s22)))
    mf = librosa.feature.mfcc(y=s22, sr=22050, n_mfcc=20, n_fft=1024, hop_length=256)
    rms = librosa.feature.rms(y=s22, frame_length=1024, hop_length=256)[0]; act = rms > rms.max() * 0.1
    n = min(mf.shape[1], len(act)); mfa = mf[:, :n][:, act[:n]] if act[:n].sum() > 3 else mf
    return [round(float(v), 4) for v in np.concatenate([mfa[1:].mean(1), mfa[1:].std(1)])]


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
        u['mfcc'] = mfcc_feats(x48[max(0, int((lead_s + a) * sr)):max(0, int((lead_s + b + 0.1) * sr))], sr)
        out.append({k: (float(v) if isinstance(v, (np.floating, float, int)) and v is not None else v) for k, v in u.items()})
    return out


def take_note_units(xw, notes, S, sr=48000):
    """The take's transcribed notes (t0/t1 in s from the start of xw), each described like a calibration note."""
    from scipy.signal import resample_poly
    import units as U
    out = []
    for n in notes:
        a, b = max(0.0, n['t0']), n['t1']
        if b - a < 0.15: continue
        seg = xw[int(a * sr):int((b + 0.05) * sr)]
        u = U.unit_features(S.features(resample_poly(seg, 1, 2)), dur=b - a)
        u['mfcc'] = mfcc_feats(xw[int(a * sr):int((b + 0.1) * sr)], sr)
        out.append(u)
    return out


def _feat(u):
    """MFCC (38) + the 8 sound-unit features (x3 weight), for voice-to-voice comparison."""
    import match as M
    if not u or not u.get('mfcc'): return None
    return np.concatenate([np.array(u['mfcc'], float), 3 * np.array([M._vec(u)[f] / M.SPREAD[f] for f in M.FEATS])])


def rank_calibrated(take_units, calibs, candidates):
    """Voice-to-voice: each note of the take vs every imitated note of this user's calibrations (features standardised
    over all calibration notes); a candidate's distance = mean over the take's notes of its nearest imitated note.
    take_units: [unit dict with 'mfcc'] for the take's notes. Returns [(distance, preset)] best first."""
    ref = [(name, _feat(u)) for name, c in calibs.items() for u in (c.get('units') or []) if _feat(u) is not None]
    q = [f for f in (_feat(u) for u in take_units) if f is not None]
    if not ref or not q: return []
    R_ = np.array([f for _, f in ref]); mu, sd = R_.mean(0), R_.std(0) + 1e-9
    Rz = (R_ - mu) / sd; names = [n for n, _ in ref]; out = {}
    for f in q:
        d = np.abs(Rz - (f - mu) / sd).sum(1)
        for n in set(names) & set(candidates):
            dn = min(d[i] for i, nm in enumerate(names) if nm == n)
            out.setdefault(n, []).append(dn)
    return sorted((float(np.mean(v)), n) for n, v in out.items())


_SCALE = None
PICK_WEIGHT = 0.5   # an example learned from a pick counts half an explicit imitation (picks are unsure: "I switched back and forth")
BASE_WEIGHT = 0.75   # the owner's Calibrate imitations, for a profile with no examples of its own for that preset


def calibrated_boosts(take_units, calibs, candidates, base=None):
    """How strongly examples vouch for each calibrated candidate: {preset: (boost 0..1, distance, 'own' | 'base')}.
    Distance = mean over the take's notes of the nearest example note, on a FIXED feature scale (calib_scale.json), so it
    means the same however many presets are calibrated. Closeness 1 at distance <= T1, 0 at >= T0 (an ordinary "some
    other sound" distance), linear between; boost = closeness x 1 for the profile's own imitations, PICK_WEIGHT for its
    picks.
    base: the owner's imitations, the baseline every other profile starts from (owner, 2026-10-07: "my impression
    recordings ... should be the baseline across all accounts ... the individualization still overrides that"). Used
    only for presets this profile has no examples of, at BASE_WEIGHT, and stepping aside as far as the profile's own
    examples recognise the take (x (1 - their best closeness)), so what a user taught wins over the owner's impressions.
    Measured on the owner's recordings pitch-shifted +-2 / +-4 semitones as other voices (bench_results/
    calib_baseline_2026-10-07.txt).
    Replaces rank fusion (owner's guest test, 2026-10-06: one pick of Tremolo strings put it first for every take after,
    whatever the sound, because a calibrated preset got the top slot of a one-entry ranking)."""
    global _SCALE
    if _SCALE is None: _SCALE = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'calib_scale.json')))
    mu, sd, T0, T1 = np.array(_SCALE['mu']), np.array(_SCALE['sd']), _SCALE['T0'], _SCALE['T1']
    q = [(f - mu) / sd for f in (_feat(u) for u in take_units) if f is not None]
    if not q: return {}

    def close(units):   # (closeness 0..1, distance) of the take to these example notes, None without usable notes
        R_ = [(f - mu) / sd for f in (_feat(u) for u in units) if f is not None]
        if not R_: return None
        R_ = np.array(R_); d = float(np.mean([np.abs(R_ - f).sum(1).min() for f in q]))
        return float(np.clip((T0 - d) / (T0 - T1), 0, 1)), d

    out, own_best = {}, 0.0
    for n, c in calibs.items():
        if n not in candidates: continue
        best = None
        for picks in (False, True):
            cd = close([u for u in c.get('units') or [] if bool(u and u.get('from_pick')) == picks])
            if cd is None: continue
            own_best = max(own_best, cd[0]); b = cd[0] * (PICK_WEIGHT if picks else 1.0)
            if best is None or b > best[0] or (b == best[0] and cd[1] < best[1]): best = (b, cd[1], 'own')
        if best: out[n] = best
    for n, c in (base or {}).items():
        if n not in candidates or n in calibs: continue
        cd = close([u for u in c.get('units') or [] if not (u and u.get('from_pick'))])
        if cd is not None: out[n] = (cd[0] * BASE_WEIGHT * (1 - own_best), cd[1], 'base')
    return out
