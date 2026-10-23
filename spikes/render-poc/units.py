"""Step C: "sound unit" instrument matching (owner's idea, SESSION3_PROMPT §4 Step C).

Each preset's unit = one note at a few pitches, rendered once on real superdough and cached. A take's units = its
segmented notes/hits; the typical unit is the medoid. Presets are ranked by unit-to-unit distance on
voice-controllable features (attack, decay/sustain shape, brightness, noisiness, vibrato) at the nearest pitch,
with register as a separate compatibility cue. Optional per-user profile (L16) maps voice brightness/noisiness.

  python units.py cache        -> /mnt/data/Auralize/units/presets.json (+ WAVs for embeddings)
"""
import json, os, sys, time
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
import fastfit as F

UNITS = os.environ.get('UNITS_DIR', os.path.join(F.HOME, 'units'))
GM = json.load(open(os.path.join(F.HOME, 'soundfonts/gm_clean.json')))
PITCHES = [40, 52, 64, 76]          # E2 E3 E4 E5
NOTE_S, TAIL_S = 1.0, 1.0

# GM families (program groups of 8) by instrument name, for family-level evaluation
FAMILY_KEYS = [
    ('piano', ['piano', 'harpsichord', 'clavinet']), ('chromatic perc', ['celesta', 'glockenspiel', 'music_box', 'vibraphone', 'marimba', 'xylophone', 'tubular', 'dulcimer']),
    ('organ', ['organ', 'accordion', 'harmonica', 'bandoneon']), ('guitar', ['guitar']), ('bass', ['bass']),
    ('strings', ['violin', 'viola', 'cello', 'contrabass', 'tremolo_strings', 'pizzicato', 'harp', 'timpani', 'string']),
    ('brass', ['trumpet', 'trombone', 'tuba', 'horn', 'brass']), ('reed', ['sax', 'oboe', 'english_horn', 'bassoon', 'clarinet']),
    ('pipe', ['piccolo', 'flute', 'recorder', 'pan_flute', 'blown_bottle', 'shakuhachi', 'whistle', 'ocarina']),
    ('synth lead', ['lead']), ('synth pad', ['pad']), ('synth fx', ['fx_']), ('ethnic', ['sitar', 'banjo', 'shamisen', 'koto', 'kalimba', 'bagpipe', 'fiddle', 'shanai']),
    ('percussive', ['tinkle', 'agogo', 'steel_drum', 'woodblock', 'taiko', 'melodic_tom', 'synth_drum', 'reverse_cymbal']),
    ('sound fx', ['guitar_fret', 'breath', 'seashore', 'bird', 'telephone', 'helicopter', 'applause', 'gunshot']),
    ('ensemble', ['choir', 'voice', 'orchestra_hit', 'synth_strings', 'string_ensemble']),
]


def family(name):
    """GM family from the instrument name; specific keys first (bassoon is a reed, guitar fret noise is sound fx)."""
    n = name[3:]
    order = ['sound fx', 'synth fx', 'synth lead', 'synth pad', 'ensemble', 'reed', 'bass', 'piano', 'chromatic perc',
             'organ', 'guitar', 'strings', 'brass', 'pipe', 'ethnic', 'percussive']
    keys = dict(FAMILY_KEYS)
    for fam in order:
        if any(k in n for k in keys[fam]):
            return fam
    return 'other'


def unit_features(f, dur=NOTE_S, sr=24000):
    """Voice-controllable descriptors of one unit (in-page feature tracks), relative to the unit's own length dur
    (preset units: 1 s notes; voice units: the note's duration), measured from the ATTACK peak, not the global one."""
    loud = f['loud']; hop = 0.005
    o = int(np.argmax(loud > -30))                                   # note onset
    a_pk = o + int(np.argmax(loud[o:o + max(1, int(min(0.3, dur * 0.5) / hop))]))
    ref = loud[a_pk]
    def at(frac):                                                     # level at a fraction of the note, from onset
        return float(loud[min(len(loud) - 1, o + int(frac * dur / hop))] - ref)
    after = loud[a_pk:o + int(dur / hop)]
    i20 = np.where(after < ref - 20)[0]
    keep = f['pw'] > -30
    alpha = f['alpha'][keep & ~np.isnan(f['alpha'])] if 'alpha' in f else np.array([])
    fl = f['lflat'][keep] if keep.any() else f['lflat']
    c = f['f0c']; ok = ~np.isnan(c)
    vib = 0.0
    if ok.sum() > 12:
        st = c[ok] / 100; d = st - np.convolve(st, np.ones(7) / 7, mode='same'); vib = float(np.std(d[3:-3])) if len(d) > 8 else 0.0
    n_alpha = len(alpha)
    return dict(
        attack_ms=float(f['attack'] * 1000),
        t20_rel=float(((a_pk - o) + (i20[0] if len(i20) else len(after))) * hop / dur),   # ~1.0 = never fell 20 dB within the note
        sus40=at(0.4), sus90=at(0.9),
        alpha=float(np.median(alpha)) if n_alpha else -45.0,
        alpha_slope=float(np.median(alpha[-max(1, n_alpha // 3):]) - np.median(alpha[:max(1, n_alpha // 3)])) if n_alpha > 3 else 0.0,
        lflat=float(np.median(fl)) if len(fl) else -10.0,
        vib_st=vib,
        f0_midi=float(69 + np.median(c[ok]) / 100) if ok.sum() > 3 else None,
        voiced=float(ok.mean()) if len(c) else 0.0)


def cache():
    os.makedirs(f'{UNITS}/wav', exist_ok=True)
    names = [k for k, v in GM.items() if v.get('font')]
    S48 = F.ScoreServer(k=int(os.environ.get('K', 4)), sr=48000, nice=int(os.environ.get('NICE', 10)))
    S24 = F.ScoreServer(k=1, sr=24000, nice=int(os.environ.get('NICE', 10)))
    codes, keys = [], []
    for nm in names:
        for m in PITCHES:
            codes.append(f'note({m}).s("{nm}").n({GM[nm]["n"]})'); keys.append((nm, m))
    t0 = time.time(); ys = []
    for i in range(0, len(codes), 32):
        ys += S48.render(codes[i:i + 32], 1.0 / NOTE_S, TAIL_S)
    print(f'rendered {len(ys)} preset notes in {time.time() - t0:.1f} s', flush=True)
    out = {}
    for (nm, m), y in zip(keys, ys):
        pk = float(np.max(np.abs(y))) if len(y) else 0.0
        sf.write(f'{UNITS}/wav/{nm}_{m}.wav', (y / (pk + 1e-9) * 0.5).astype(np.float32), 48000)
        x24 = resample_poly(y, 1, 2)
        feats = unit_features(S24.features(x24)) if pk > 1e-4 else None
        # does the preset really sound at this pitch? (enough level and a pitch near the request, octave-tolerant)
        sounds = bool(pk > 1e-3 and feats and (feats['f0_midi'] is None or min(abs(feats['f0_midi'] - m - 12 * k) for k in (-1, 0, 1)) < 1.5))
        out.setdefault(nm, dict(family=family(nm), font=GM[nm]['font'], n=GM[nm]['n'], units={}))['units'][m] = dict(peak=pk, sounds=sounds, **(feats or {}))
    S48.close(); S24.close()
    json.dump(out, open(f'{UNITS}/presets.json', 'w'), indent=1)
    fams = {}
    for v in out.values(): fams[v['family']] = fams.get(v['family'], 0) + 1
    print(json.dumps(fams))


if __name__ == '__main__':
    if sys.argv[1] == 'cache':
        cache()
