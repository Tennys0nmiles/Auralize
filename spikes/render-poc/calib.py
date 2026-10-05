"""Build a per-user voice profile from a calibration session (DECISIONS L16).

The profile is an OPTIONAL input to the search: without one the fitter uses its default (absolute) behaviour.
One user's profile is never hard-wired; it tests personalisation and may at most seed a default baseline.
All features come from the same in-page feature code as the loss (score-server 'features' op), so the scales match.

Usage: python calib.py /mnt/data/Auralize/recordings/<session> [user]   -> <session>/profile.json
"""
import json, os, sys, time
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
import fastfit as F
import synthtpl as T

SR = 24000


def load24(path):
    y, sr = sf.read(path, always_2d=True); y = y.mean(1)
    return resample_poly(y, SR, sr) if sr != SR else y


def harmonic_brightness(f):
    """Per centroid frame: octaves of spectral centroid above f0 (pitched, energetic frames only)."""
    hb = []
    for i, c in enumerate(f['cent']):
        if np.isnan(c) or f['pw'][i] < -30: continue
        tc = (i * 256 + 512) / SR; j = int(round((tc * 8000 - 200) / 120))
        if 0 <= j < len(f['f0c']) and not np.isnan(f['f0c'][j]):
            hb.append(c - np.log2(440) - f['f0c'][j] / 1200)
    return float(np.median(hb)) if hb else None


def onsets(loud, hop=0.005, rise_db=-15, floor_db=-30, min_gap=0.15):
    on, armed, last = [], True, -1e9
    for i, v in enumerate(loud):
        if v < floor_db: armed = True
        if armed and v > rise_db and i * hop - last > min_gap:
            # back up to where the rise started (first frame above floor)
            k = i
            while k > 0 and loud[k - 1] > floor_db: k -= 1
            on.append(k * hop); last = i * hop; armed = False
    return on


def attack_ms(loud, t_on, hop=0.005):
    i0 = int(t_on / hop); seg = loud[i0:i0 + int(0.2 / hop)]
    if len(seg) < 3: return None
    pk = seg.max(); a = np.argmax(seg > pk - 27); b = np.argmax(seg > pk - 3)
    return float(max(0, b - a) * hop * 1000)


def main(session, user='owner'):
    meta = json.load(open(f'{session}/meta.json'))
    S = F.ScoreServer(k=1, sr=SR, nice=10)
    feats = {}
    for name in ['silence', 'ooh', 'eee', 'ahh', 'mmm', 'hhh', 'siren', 'steady', 'ta', 'ma']:
        p = f'{session}/{name}.wav'
        if os.path.exists(p):
            x = load24(p); feats[name] = (x, S.features(x))
    S.close()
    prof = dict(user=user, session=os.path.basename(session.rstrip('/')), created=time.strftime('%Y-%m-%d %H:%M'),
                note='Per-user calibration profile (L16). Optional input to the search; not a global default.')
    # noise floor (absolute dBFS of the silence take)
    if 'silence' in feats:
        x = feats['silence'][0]; prof['noise_floor_dbfs'] = round(float(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)), 1)
    # brightness scale: harmonic brightness of ooh (dark end), ahh, eee (bright end)
    prof['brightness_oct_above_f0'] = {v: (round(hb, 3) if hb is not None else None)
                                       for v in ('ooh', 'ahh', 'eee') if v in feats for hb in [harmonic_brightness(feats[v][1])]}
    # brightness scale used for mapping: upper-band energy ratio (alpha, dB), same in-page definition as the loss
    prof['alpha_db'] = {v: round(float(np.nanmedian(feats[v][1]['alpha'][feats[v][1]['pw'] > -30])), 2) for v in ('ooh', 'ahh', 'eee') if v in feats}
    # noisiness scale: median log flatness of mmm (tonal end) and hhh (noisy end)
    prof['log_flatness'] = {v: round(float(np.nanmedian(feats[v][1]['lflat'][feats[v][1]['pw'] > -30])), 3) for v in ('mmm', 'hhh') if v in feats}
    # pitch: comfortable pitch (vowels) and range (siren)
    def midi_track(f): return 69 + f['f0c'][~np.isnan(f['f0c'])] / 100
    vow = np.concatenate([midi_track(feats[v][1]) for v in ('ooh', 'ahh', 'eee') if v in feats]) if any(v in feats for v in ('ooh', 'ahh', 'eee')) else np.array([])
    if len(vow): prof['comfort_midi'] = round(float(np.median(vow)), 2)
    if 'siren' in feats:
        m = midi_track(feats['siren'][1])
        if len(m) > 5: prof['range_midi'] = [round(float(np.percentile(m, 5)), 2), round(float(np.percentile(m, 95)), 2)]
    # wobble baseline from the steady note: drift (linear trend), jitter (residual std), vibrato (periodic part)
    if 'steady' in feats:
        f = feats['steady'][1]; c = f['f0c']; ok = ~np.isnan(c); t = np.arange(len(c)) * 0.015
        if ok.sum() > 10:
            st = c[ok] / 100; tt = t[ok]; A = np.vstack([tt, np.ones_like(tt)]).T; k, b0 = np.linalg.lstsq(A, st, rcond=None)[0]
            resid = st - (k * tt + b0)
            vr, vd = T.vibrato(np.where(ok, c / 100, np.nan), 0.015)
            prof['wobble'] = dict(drift_st_per_s=round(float(k), 3), jitter_cents=round(float(np.std(resid) * 100), 1),
                                  vibrato_depth_st=round(float(vd), 3), vibrato_rate_hz=round(float(vr), 2) if vd > 0 else None)
    # timing and attack from ta / ma against the click (beats 5-8 are the user's; 1-4 are the count-in)
    tim = {}
    for syl in ('ta', 'ma'):
        if syl not in feats or syl not in meta.get('prompts', {}): continue
        clicks = meta['prompts'][syl].get('clickTimes') or []
        on = onsets(feats[syl][1]['loud'])
        user_beats = clicks[4:8]; count_in = clicks[:4]
        offs = []
        for bt in user_beats:
            near = [o - bt for o in on if abs(o - bt) < 0.25]
            if near: offs.append(min(near, key=abs))
        bleed = sum(1 for bt in count_in for o in on if abs(o - bt) < 0.06)
        atk = [a for o in on for a in [attack_ms(feats[syl][1]['loud'], o)] if a is not None and any(abs(o - bt) < 0.25 for bt in user_beats)]
        tim[syl] = dict(offsets_ms=[round(o * 1000) for o in offs], onsets_in_count_in=bleed, attack_ms=[round(a) for a in atk])
    if tim:
        allo = [o for v in tim.values() for o in v['offsets_ms']]
        prof['timing'] = dict(offset_ms=round(float(np.median(allo))) if allo else None, spread_ms=round(float(np.std(allo))) if len(allo) > 1 else None,
                              per_syllable=tim)
        prof['attack_ms'] = {s: (round(float(np.median(v['attack_ms']))) if v['attack_ms'] else None) for s, v in tim.items()}
    json.dump(prof, open(f'{session}/profile.json', 'w'), indent=1)
    print(json.dumps(prof, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'owner')
