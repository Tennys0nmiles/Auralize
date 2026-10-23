"""Step C matchers: rank GM presets for a voice take.

  unit   : the take's typical unit (medoid of its segmented notes/hits) vs each preset's cached unit at the nearest
           pitch (octave shifts allowed, small penalty), on voice-controllable features. Brightness, noisiness and
           attack are compared RELATIVELY: the voice's position in a voice range (per-user profile if given, else a
           default voice range) is mapped to the same percentile of the presets' range at that pitch.
  embed  : cosine similarity of EfficientAT embeddings (voice clip vs preset unit), best over pitches.
  rules  : simple cue rules -> family scores (plucky / sustained / breathy / bright / vibrato / register).
"""
import json, os
import numpy as np
import units as U

P = json.load(open(f'{U.UNITS}/presets.json'))
NAMES = sorted(P)
_E = np.load(f'{U.UNITS}/preset_emb.npz')
EMB = {os.path.basename(p)[:-4]: e for p, e in zip(_E['paths'], _E['emb'])}
DEFAULT_VOICE = dict(alpha=(-27.0, -15.0), lflat=(-6.5, -3.0), attack_ms=(15.0, 250.0))  # default (no profile) voice range
FEATS = ['attack', 't20_rel', 'sus40', 'sus90', 'alpha', 'lflat', 'vib_st', 'alpha_slope']
W = dict(attack=1.0, t20_rel=1.0, sus40=0.7, sus90=1.0, alpha=1.0, lflat=0.6, vib_st=0.4, alpha_slope=0.3)


def _units_at(m):
    return [(nm, P[nm]['units'][str(m)]) for nm in NAMES if P[nm]['units'].get(str(m), {}).get('sounds')]


def _vec(u):
    return dict(attack=np.log10(max(u['attack_ms'], 5.0)), t20_rel=min(1.0, u['t20_rel']), sus40=max(-40, u['sus40']), sus90=max(-40, u['sus90']),
                alpha=u['alpha'], lflat=u['lflat'], vib_st=min(0.6, u['vib_st']), alpha_slope=float(np.clip(u['alpha_slope'], -15, 15)))


SPREAD = {k: float(np.std([_vec(u)[k] for nm in NAMES for m, u in P[nm]['units'].items() if u.get('sounds')]) + 1e-6) for k in FEATS}


MELODIC_EXCLUDE = {'sound fx', 'synth fx', 'percussive'}


def _centrality():
    """Mean normalised distance of each preset unit to all other units at the same pitch (hub detection)."""
    c = {}
    for m in U.PITCHES:
        us = [(nm, u) for nm in NAMES for k, u in P[nm]['units'].items() if k == str(m) and u.get('sounds')]
        if len(us) < 3: continue
        V = np.array([[_vec(u)[f] / SPREAD[f] * W[f] for f in FEATS] for _, u in us])
        D = np.abs(V[:, None, :] - V[None, :, :]).sum(-1).mean(1)
        for (nm, _), d in zip(us, D): c[(nm, m)] = float(d)
    return c


CENT = _centrality()
CENT_MEAN = float(np.mean(list(CENT.values())))
LOW_FAM, HIGH_FAM = {'bass', 'brass', 'strings', 'organ'}, {'pipe', 'chromatic perc', 'synth lead', 'reed'}


def _pct_map(v, lo, hi, values):
    """Position of v in [lo, hi] (the voice's range) mapped to that percentile (5..95) of values (the presets' range)."""
    p = float(np.clip((v - lo) / max(1e-6, hi - lo), 0, 1))
    return float(np.percentile(values, 5 + 90 * p))


def voice_range(profile=None):
    if not profile:
        return DEFAULT_VOICE
    a = profile.get('alpha_db', {}); f = profile.get('log_flatness', {}); at = profile.get('attack_ms', {})
    return dict(alpha=(a.get('ooh', -27.0), a.get('eee', -15.0)), lflat=(f.get('mmm', -6.5), f.get('hhh', -3.0)),
                attack_ms=(max(5.0, min(at.values()) * 0.5) if at else 15.0, max(at.values()) * 2.5 if at else 250.0))


def register_pos(m0, profile=None):
    """0 = bottom of the user's range, 1 = top (profile range; default E2..D4 male / A3..C6 would need gender, so a
    neutral default C3..C5 is used without a profile)."""
    lo, hi = (profile.get('range_midi') or [48, 72]) if profile else (48, 72)
    return None if m0 is None else float(np.clip((m0 - lo) / max(1, hi - lo), -0.5, 1.5))


def rank_unit(vu, profile=None, octave_pen=0.15, hub=0.5, reg=0.6, melodic=True, vref=None):
    """vu: voice unit features (units.unit_features). Returns [(score, preset, pitch, octave_shift)] best first.
    hub: penalty weight for presets that are close to everything; reg: register prior (low part of the user's range ->
    bass/brass/strings/organ, high part -> pipe/chromatic perc/lead/reed); melodic: drop sound-fx/synth-fx/percussive."""
    vr = voice_range(profile)
    m0 = vu.get('f0_midi')
    rp = register_pos(m0, profile)
    best = {}
    for m in U.PITCHES:
        us = _units_at(m)
        if not us: continue
        if m0 is not None:
            k = round((m - m0) / 12); off = abs(m - (m0 + 12 * k))
            if off > 6: continue  # only pitches that are an octave shift (+-6 st) of the voice
            pen = octave_pen * abs(k) + 0.05 * off
        else:
            k, pen = 0, 0.0
        alphas = [u['alpha'] for _, u in us]; flats = [u['lflat'] for _, u in us]; atts = [np.log10(max(u['attack_ms'], 5)) for _, u in us]
        v = _vec(vu)
        v['alpha'] = _pct_map(vu['alpha'], *vr['alpha'], alphas)
        v['lflat'] = _pct_map(vu['lflat'], *vr['lflat'], flats)
        v['attack'] = _pct_map(np.log10(max(vu['attack_ms'], 5)), np.log10(vr['attack_ms'][0]), np.log10(vr['attack_ms'][1]), atts)
        for nm, u in us:
            fam = P[nm]['family']
            if melodic and m0 is not None and fam in MELODIC_EXCLUDE: continue
            pu = _vec(u)
            d = sum(W[f] * abs(v[f] - pu[f]) / SPREAD[f] for f in FEATS) + pen
            if vref is None:
                d += hub * (CENT_MEAN - CENT.get((nm, m), CENT_MEAN)) / max(1e-6, CENT_MEAN) * 3
            else:  # voice-domain: presets close to every voice unit get pushed down
                vm = float(np.mean(list(vref.values())))
                d += hub * (vm - vref.get((nm, m), vm))
            if rp is not None:
                if rp < 0.33 and fam in LOW_FAM: d -= reg
                if rp > 0.66 and fam in HIGH_FAM: d -= reg
            if nm not in best or d < best[nm][0]:
                best[nm] = (d, m, k)
    return sorted([(d, nm, m, k) for nm, (d, m, k) in best.items()])


_KEYS = sorted(EMB); _M = np.array([EMB[k] for k in _KEYS]); _HUBE = dict(zip(_KEYS, (_M @ _M.T).mean(1)))


def rank_embed(e, m0=None, hub=1.0, melodic=True, hubref=None):
    """hubref: {preset_unit_key: mean similarity to a reference set of VOICE clips} (voice-domain hub correction)."""
    href = hubref or _HUBE; hmean = float(np.mean(list(href.values())))
    out = []
    for nm in NAMES:
        if melodic and m0 is not None and P[nm]['family'] in MELODIC_EXCLUDE: continue
        sims = []
        for m in U.PITCHES:
            if not P[nm]['units'].get(str(m), {}).get('sounds'): continue
            if m0 is not None and abs(m - (m0 + 12 * round((m - m0) / 12))) > 6: continue
            key = f'{nm}_{m}'
            if key in EMB: sims.append(float(e @ EMB[key]) - hub * (href.get(key, hmean) - hmean))
        if sims: out.append((-max(sims), nm))
    return sorted(out)


def rank_rules(vu):
    """Cue rules -> family scores, then presets within a family by register fit."""
    plucky = vu['attack_ms'] < 40 and vu['sus90'] < -12
    sustained = vu['sus90'] > -8
    breathy = vu['lflat'] > -4.5
    bright = vu['alpha'] > -20
    vib = vu['vib_st'] > 0.12
    low = vu.get('f0_midi') is not None and vu['f0_midi'] < 50
    fam = {f: 0.0 for f, _ in U.FAMILY_KEYS}
    if plucky: fam['guitar'] += 2; fam['piano'] += 2; fam['chromatic perc'] += 1.5; fam['strings'] += 0.5
    if sustained: fam['strings'] += 1; fam['brass'] += 1; fam['reed'] += 1; fam['pipe'] += 1; fam['organ'] += 1; fam['synth pad'] += 0.5
    if sustained and breathy: fam['pipe'] += 2
    if sustained and bright: fam['brass'] += 1.5; fam['reed'] += 1
    if sustained and not bright and not breathy: fam['organ'] += 0.5; fam['reed'] += 0.5
    if vib: fam['strings'] += 1.5; fam['reed'] += 0.5
    if low: fam['bass'] += 2; fam['brass'] += 0.5
    out = []
    for nm in NAMES:
        out.append((-fam.get(P[nm]['family'], 0.0), nm))
    return sorted(out)


def fuse(*rankings, weights=None):
    """Reciprocal-rank fusion of several [(score, name, ...)] rankings."""
    weights = weights or [1.0] * len(rankings)
    s = {}
    for w, r in zip(weights, rankings):
        for i, row in enumerate(r):
            s[row[1]] = s.get(row[1], 0.0) + w / (10 + i)
    return sorted([(-v, n) for n, v in s.items()])


def take_units(x48, S, sr=48000):
    """Segment a take into notes/hits, describe each as a unit; return (medoid unit, all units, spread)."""
    from scipy.signal import resample_poly
    import replicate_lines as R
    kind, events, vf = R.line_events(x48, sr, None, None, 0.0)
    units = []
    for e in events:
        a = int(max(0.0, e['t0'] - 0.01) * sr); b = int(min(len(x48) / sr, e['t1'] + 0.05) * sr)
        seg = x48[a:b]
        if len(seg) < int(0.06 * sr): continue
        u = U.unit_features(S.features(resample_poly(seg, 1, 2)), dur=max(0.08, e['t1'] - e['t0']))
        units.append(u)
    if not units:  # one sound: the whole active part is the unit
        e = np.array([np.mean(x48[i:i + 960] ** 2) for i in range(0, max(1, len(x48) - 960), 240)]) + 1e-12
        act = np.where(10 * np.log10(e / e.max()) > -30)[0]
        dur = max(0.1, (act[-1] - act[0]) * 240 / sr) if len(act) else len(x48) / sr
        units = [U.unit_features(S.features(resample_poly(x48, 1, 2)), dur=dur)]
    V = np.array([[_vec(u)[f] / SPREAD[f] for f in FEATS] for u in units])
    D = np.abs(V[:, None, :] - V[None, :, :]).sum(-1)
    k = int(np.argmin(D.sum(1)))
    return units[k], units, float(D[k].mean()) if len(units) > 1 else 0.0


def unit_vref(voice_units):
    """Mean normalised distance from each preset unit to a set of voice units (for rank_unit(vref=...))."""
    out = {}
    V = [_vec(u) for u in voice_units]
    for nm in NAMES:
        for k, u in P[nm]['units'].items():
            if not u.get('sounds'): continue
            pu = _vec(u)
            out[(nm, int(k))] = float(np.mean([sum(W[f] * abs(v[f] - pu[f]) / SPREAD[f] for f in FEATS) for v in V]))
    return out


def embed_hubref(voice_embs):
    M_ = np.array(voice_embs)
    return {k: float(np.mean(M_ @ EMB[k])) for k in EMB}
