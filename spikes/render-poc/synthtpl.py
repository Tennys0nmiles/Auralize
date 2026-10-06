"""Session 3, Step B: synth-only Replicate templates (DECISIONS L8: the synth the voice imitated).

A Structure is a code shape with named continuous parameters, each mapped from u in [0,1]
(linear or log). Layers: a tone oscillator (wave choice is part of the structure), an optional noise
layer, an optional transient click, optional effects, and optionally 2 time segments for glides.
No vowel filters, no formant band-pass stacks.

Pitch contour per segment uses superdough's pitch envelope (helpers.mjs getPitchEnvelope):
start a, peak b, end c (semitones re the note) -> penv = b - a, panchor = -a / penv,
psustain = (c - a) / (b - a)  (superdough clamps psustain <= 1 only, so c may pass a).
"""
import numpy as np

WAVES = ['sine', 'triangle', 'sawtooth', 'square', 'supersaw']


class P:
    def __init__(self, name, lo, hi, scale='lin', init=None):
        self.name, self.lo, self.hi, self.scale = name, lo, hi, scale
        self.init = init

    def dec(self, u):
        u = min(1.0, max(0.0, float(u)))
        if self.scale == 'log':
            return float(np.exp(np.log(self.lo) + u * (np.log(self.hi) - np.log(self.lo))))
        return float(self.lo + u * (self.hi - self.lo))

    def enc(self, v):
        v = min(self.hi, max(self.lo, float(v)))
        if self.scale == 'log':
            return float((np.log(v) - np.log(self.lo)) / (np.log(self.hi) - np.log(self.lo)))
        return float((v - self.lo) / (self.hi - self.lo))


def wt(x):
    """A mini-notation @ weight as an integer in hundredths. Weights are relative, so this keeps the timing, and Strudel
    renders integer weights fast: float weights like 0.2 become huge binary fractions (288 ms vs 26 ms per render)."""
    return str(max(1, int(round(x * 100))))


def fmt(v, sig=3):
    if abs(v) >= 100:
        return f'{v:.0f}'
    s = f'{v:.{sig}g}'
    return s


AMP = [P('att', 0.001, 0.5, 'log'), P('dec', 0.005, 2.0, 'log'), P('sus', 0, 1), P('rel', 0.005, 1.0, 'log')]
TONE = [P('detune', -0.5, 0.5), P('pa', -24, 24), P('pb', -24, 24), P('pc', -1, 1),
        P('patt', 0.001, 1.0, 'log'), P('pdec', 0.001, 2.0, 'log'),
        P('vib', 0.5, 12, 'log'), P('vibmod', 0, 2),
        P('cut', 60, 18000, 'log'), P('lpq', 0, 15), P('lpenv', -4, 6), P('lpa', 0.001, 1.0, 'log'),
        P('lpd', 0.005, 2.0, 'log'), P('lps', 0, 1),
        P('fm', 0, 10), P('fmh', 0.25, 8, 'log'), P('fmd', 0.005, 2.0, 'log'), P('fms', 0, 1),
        P('nz', 0, 1)]
NOISE = [P('ng', 0, 1.5), P('nhp', 20, 8000, 'log'), P('nlp', 200, 18000, 'log'), P('nenv', -4, 6),
         P('nla', 0.001, 1.0, 'log'), P('nld', 0.005, 2.0, 'log'), P('nls', 0, 1),
         P('natt', 0.001, 0.5, 'log'), P('ndec', 0.005, 2.0, 'log'), P('nsus', 0, 1)]
CLICK = [P('kg', 0, 1.5), P('kdec', 0.003, 0.08, 'log'), P('khp', 200, 10000, 'log')]
# coarse is left out: it holds every Nth sample, so it sounds different at 24 and 48 kHz (and on 44.1 kHz playback)
FX = [P('dist', 0, 2), P('crush', 2, 16, 'log'), P('room', 0, 0.9),
      P('delay', 0, 0.7), P('dtime', 0.03, 0.5, 'log'), P('dfb', 0, 0.8)]
SEG2 = [P('split', 0.15, 0.85), P('pa2', -24, 24), P('pb2', -24, 24), P('pc2', -1, 1),
        P('patt2', 0.001, 1.0, 'log'), P('pdec2', 0.001, 2.0, 'log'), P('jump2', -24, 24)]


LINE_FMH = [0.5, 1, 2, 3, 4, 5, 6, 7, 8]   # whole-number FM ratios: harmonic sidebands (buzz without static)


class Structure:
    def __init__(self, wave='sawtooth', noise=True, click=False, fx=False, seg2=False, noise_type='white', tone=True,
                 ranges=None, notes=None, line=False):
        self.wave, self.noise, self.click, self.fx, self.seg2, self.noise_type, self.tone = wave, noise, click, fx, seg2, noise_type, tone
        # line: the patch plays a pitched line (owner review 2026-10-05: static/buzz on every note) -> each note's
        # sustained pitch sits on the note (the pitch envelope only shapes the attack) and FM ratios are whole numbers
        self.line = line
        self.ranges = dict(ranges or {})
        # notes: [(midi, start_frac, dur_frac), ...] from analysis; >= 2 notes -> one event per note, shared patch
        self.notes = notes if notes and len(notes) >= 2 else None
        params = (list(AMP) if tone else [AMP[3]]) + (list(TONE) if tone else []) + (list(NOISE) if noise else []) + \
            (list(CLICK) if click else []) + (list(FX) if fx else []) + (list(SEG2) if seg2 and tone and not self.notes else [])
        self.params = [P(p.name, *self.ranges[p.name], p.scale) if p.name in self.ranges else p for p in params]
        self.index = {p.name: i for i, p in enumerate(self.params)}

    def variant(self, **kw):
        a = dict(wave=self.wave, noise=self.noise, click=self.click, fx=self.fx, seg2=self.seg2, noise_type=self.noise_type,
                 tone=self.tone, ranges=self.ranges, notes=self.notes, line=self.line)
        a.update(kw)
        return Structure(**a)

    @property
    def name(self):
        bits = [self.wave if self.tone else 'notone']
        if self.noise: bits.append(f'+{self.noise_type}')
        if self.click: bits.append('+click')
        if self.seg2: bits.append('+seg2')
        if self.notes: bits.append(f'+{len(self.notes)}notes')
        if self.fx: bits.append('+fx')
        return ''.join(bits)

    @property
    def n(self):
        return len(self.params)

    def decode(self, u):
        return {p.name: p.dec(u[i]) for i, p in enumerate(self.params)}

    def encode(self, vals, base=None):
        u = np.full(self.n, 0.5) if base is None else np.array(base, float)
        for k, v in vals.items():
            if k in self.index:
                u[self.index[k]] = self.params[self.index[k]].enc(v)
        return u

    # ---- code generation ---------------------------------------------------------------
    @staticmethod
    def _pitch(a, b, c):
        pe = b - a
        if abs(pe) < 0.05:
            return None
        return pe, -a / pe, (c - a) / pe

    def code(self, u, midi):
        v = self.decode(u)
        layers = []
        if self.tone:
            amp = f'.attack({fmt(v["att"])}).decay({fmt(v["dec"])}).sustain({fmt(v["sus"])}).release({fmt(v["rel"])})'
            n1 = midi + v['detune']
            sus1 = 0.0 if self.line else v['pa'] + v['pc'] * (v['pb'] - v['pa'])
            segs = [(n1, v['pa'], v['pb'], sus1, v['patt'], v['pdec'])]
            weights = None
            if self.seg2:
                n2 = n1 + v['jump2']
                segs.append((n2, v['pa2'], v['pb2'], 0.0 if self.line else v['pa2'] + v['pc2'] * (v['pb2'] - v['pa2']), v['patt2'], v['pdec2']))
                weights = [v['split'], 1 - v['split']]

            def pat(vals, f=fmt):
                if weights is None:
                    return f(vals[0])
                return '"' + ' '.join(f'{f(x)}@{wt(w)}' for x, w in zip(vals, weights)) + '"'

            if self.notes:
                # one event per analysed note (rests as ~), all sharing the patch below
                items, t0 = [], 0.0
                for m, st0, du in self.notes:
                    if st0 - t0 > 0.01: items.append(f'~@{wt(st0 - t0)}')
                    items.append(f'{m + v["detune"]:.2f}@{wt(du)}'); t0 = st0 + du
                if 1 - t0 > 0.01: items.append(f'~@{wt(1 - t0)}')
                t = f'note("{" ".join(items)}").s("{self.wave}")' + amp
            else:
                notes = [s[0] for s in segs]
                t = f'note({pat(notes, lambda x: f"{x:.2f}")}).s("{self.wave}")' + amp
            pitch = [self._pitch(s[1], s[2], s[3]) for s in segs]
            if any(p is not None for p in pitch):
                pe = [p[0] if p else 0 for p in pitch]; an = [p[1] if p else 0 for p in pitch]; ps = [p[2] if p else 1 for p in pitch]
                t += f'.penv({pat(pe)}).panchor({pat(an)}).psustain({pat(ps)}).pattack({pat([s[4] for s in segs])}).pdecay({pat([s[5] for s in segs])})'
            if v['vibmod'] >= 0.02:
                t += f'.vib({fmt(v["vib"])}).vibmod({fmt(v["vibmod"])})'
            t += f'.lpf({fmt(v["cut"])})'
            if v['lpq'] >= 0.3:
                t += f'.lpq({fmt(v["lpq"])})'
            if abs(v['lpenv']) >= 0.05:
                t += f'.lpenv({fmt(v["lpenv"])}).lpattack({fmt(v["lpa"])}).lpdecay({fmt(v["lpd"])}).lpsustain({fmt(v["lps"])})'
            if v['fm'] >= 0.05:
                fmh = min(LINE_FMH, key=lambda r: abs(np.log(r) - np.log(v['fmh']))) if self.line else v['fmh']
                t += f'.fm({fmt(v["fm"])}).fmh({fmt(fmh)}).fmdecay({fmt(v["fmd"])}).fmsustain({fmt(v["fms"])})'
            if v['nz'] >= 0.02:
                t += f'.noise({fmt(v["nz"])})'
            layers.append(t)
        def rhythm(name):  # in notes mode, re-trigger a layer on every note ("da da": a sting per note)
            if not self.notes:
                return f'"{name}"'
            items, t0 = [], 0.0
            for _, st0, du in self.notes:
                if st0 - t0 > 0.01: items.append(f'~@{wt(st0 - t0)}')
                items.append(f'{name}@{wt(du)}'); t0 = st0 + du
            if 1 - t0 > 0.01: items.append(f'~@{wt(1 - t0)}')
            return '"' + ' '.join(items) + '"'

        if self.noise and (v['ng'] >= 0.005 or not self.tone):
            nl = (f's({rhythm(self.noise_type)}).gain({fmt(v["ng"])}).attack({fmt(v["natt"])}).decay({fmt(v["ndec"])})'
                  f'.sustain({fmt(v["nsus"])}).release({fmt(v["rel"])}).hpf({fmt(v["nhp"])}).lpf({fmt(v["nlp"])})')
            if abs(v['nenv']) >= 0.05:
                nl += f'.lpenv({fmt(v["nenv"])}).lpattack({fmt(v["nla"])}).lpdecay({fmt(v["nld"])}).lpsustain({fmt(v["nls"])})'
            layers.append(nl)
        if self.click and v['kg'] >= 0.005:
            layers.append(f's({rhythm("white")}).gain({fmt(v["kg"])}).attack(0.001).decay({fmt(v["kdec"])}).sustain(0).release(0.005).hpf({fmt(v["khp"])})')
        body = layers[0] if len(layers) == 1 else 'stack(\n  ' + ',\n  '.join(layers) + '\n)'
        if self.fx:
            if v['dist'] >= 0.05: body += f'.distort({fmt(v["dist"])})'
            if v['crush'] < 15: body += f'.crush({fmt(v["crush"])})'
            if v['room'] >= 0.02: body += f'.room({fmt(v["room"])})'
            if v['delay'] >= 0.02: body += f'.delay({fmt(v["delay"])}).delaytime({fmt(v["dtime"])}).delayfeedback({fmt(v["dfb"])})'
        return body


# ---- analysis -> structures + initial values ------------------------------------------------
def fit_contour(f0_st, t, base):
    """3-point contour (a, b, c relative to base, peak time, settle time) from an f0 track in semitones."""
    ok = ~np.isnan(f0_st)
    if ok.sum() < 3:
        return dict(pa=0, pb=0, pc=1, patt=0.01, pdec=0.1)
    d = f0_st[ok] - base; tt = t[ok]
    a = float(np.median(d[:2]))
    k = int(np.argmax(np.abs(d)))
    b = float(d[k]); tp = float(tt[k] - tt[0])
    c = float(np.median(d[-3:]))
    if abs(b - a) < 0.3:  # flat: no envelope
        return dict(pa=0, pb=0, pc=1, patt=0.01, pdec=0.1)
    if tp < 0.03:  # extreme at the start: jump to it, then glide to the end value
        a, tp = b * 0.98, 0.002
    pc = float(np.clip((c - a) / (b - a), -1, 1))
    settle = float(tt[-1] - tt[k]) if k < len(tt) - 1 else 0.05
    return dict(pa=a, pb=b, pc=pc, patt=max(0.001, tp), pdec=max(0.005, settle * 0.6))


def vibrato(f0_st, hop_s):
    ok = ~np.isnan(f0_st)
    if ok.sum() < 20:
        return 5.0, 0.0
    d = f0_st[ok] - np.convolve(f0_st[ok], np.ones(9) / 9, mode='same')
    d = d[4:-4]
    if len(d) < 16:
        return 5.0, 0.0
    sp = np.abs(np.fft.rfft(d * np.hanning(len(d)))) ** 2; fr = np.fft.rfftfreq(len(d), hop_s)
    band = (fr >= 3.5) & (fr <= 9)
    if not band.any():
        return 5.0, 0.0
    k = np.argmax(np.where(band, sp, 0)); rate = float(fr[k])
    rest = sp[(fr > 1) & ~((fr > fr[k] - 1.5) & (fr < fr[k] + 1.5))]
    # vibrato only if the 3.5-9 Hz peak clearly dominates (periodic wobble, not jitter) and is deep enough
    prominent = len(rest) == 0 or sp[k] > 4 * np.median(rest)
    depth = float(np.sqrt(2 * sp[k] / max(1e-12, sp.sum())) * np.std(d) * np.sqrt(2))
    return rate, depth if (prominent and depth > 0.12) else 0.0


def octave_fix(st, max_run=8):
    """Fold short runs (< max_run frames) that jump ~12 semitones away from a longer neighbour back
    (same rule as octaveFix in score.mjs). st: semitone track with NaN for unvoiced."""
    st = st.copy(); n = len(st)
    for _ in range(3):
        runs, i = [], 0
        while i < n:
            if np.isnan(st[i]): i += 1; continue
            j = i
            while j + 1 < n and not np.isnan(st[j + 1]) and abs(st[j + 1] - st[j]) <= 6: j += 1
            runs.append([i, j]); i = j + 1
        changed = False
        for r, (a, b) in enumerate(runs):
            if b - a + 1 >= max_run: continue
            refs, lens = [], []
            if r > 0 and a - runs[r - 1][1] <= 3: refs.append(st[a] - st[runs[r - 1][1]]); lens.append(runs[r - 1][1] - runs[r - 1][0])
            if r + 1 < len(runs) and runs[r + 1][0] - b <= 3: refs.append(st[b] - st[runs[r + 1][0]]); lens.append(runs[r + 1][1] - runs[r + 1][0])
            if not refs or max(lens) < b - a: continue
            d = float(np.mean(refs)); k = round(d / 12)
            if k and abs(d - 12 * k) <= 3.5:
                st[a:b + 1] -= 12 * k; changed = True
        if not changed: break
    return st


def segment_notes(f0_st, voiced, t, env_db, env_t, tol=0.6, min_plateau=0.08, min_step=1.0, max_trans=0.12):
    """Notes = stable pitch plateaus (within +-tol semitones for >= min_plateau s). Consecutive plateaus become
    separate notes if they differ by >= min_step semitones and the change between them is quicker than
    max_trans (a step, not a glide), or if the voice re-articulates in between (unvoiced gap > 50 ms or a
    loudness dip > 9 dB). Glides and bends stay inside one note. Returns [(midi, t0, t1)] or [] (one event)."""
    from scipy.signal import medfilt
    st = octave_fix(np.where(voiced, f0_st, np.nan))
    ok = ~np.isnan(st)
    if ok.sum() < 6:
        return []
    sm = st.copy(); sm[ok] = medfilt(st[ok], 5)
    dt = t[1] - t[0] if len(t) > 1 else 0.016
    plats, i = [], 0
    while i < len(sm):
        if np.isnan(sm[i]): i += 1; continue
        j = i; vals = [sm[i]]
        while j + 1 < len(sm) and not np.isnan(sm[j + 1]) and abs(sm[j + 1] - np.median(vals)) <= tol:
            j += 1; vals.append(sm[j])
        if (j - i + 1) * dt >= min_plateau:
            plats.append([i, j, float(np.median(vals))])
        i = j + 1
    # a plateau that contains a deep loudness dip (re-articulated "da da" on one pitch) is split at the dip
    split = []
    for a, b, m in plats:
        ta, tb = t[a], t[b] + dt
        sel = (env_t >= ta) & (env_t <= tb); e = env_db[sel]; et = env_t[sel]
        cuts = []
        for k in range(2, len(e) - 2):
            if e[k] <= e[k - 1] and e[k] <= e[k + 1] and e[:k].max() - e[k] > 12 and e[k:].max() - e[k] > 12:
                if not cuts or et[k] - cuts[-1] > min_plateau:
                    cuts.append(et[k])
        bounds = [a] + [int(np.searchsorted(t, c)) for c in cuts] + [b + 1]
        for i0, i1 in zip(bounds[:-1], bounds[1:]):
            if (i1 - i0) * dt >= min_plateau * 0.75:
                v = sm[i0:i1]; v = v[~np.isnan(v)]
                if len(v): split.append([i0, i1 - 1, float(np.median(v)), True])
    plats = [[a, b, m] for a, b, m, _ in split] if split else plats
    if len(plats) < 2:
        return []

    def dip(t0, t1):
        m = (env_t >= t0) & (env_t <= t1)
        if m.sum() < 3: return False
        e = env_db[m]; k = int(np.argmin(e))
        return e[:k + 1].max() - e[k] > 9 and e[k:].max() - e[k] > 9

    notes = [[plats[0][2], t[plats[0][0]], t[plats[0][1]] + dt]]
    for (a0, b0, m0), (a1, b1, m1) in zip(plats[:-1], plats[1:]):
        trans = (a1 - b0) * dt
        gap = np.any(np.isnan(st[b0 + 1:a1])) and np.sum(np.isnan(st[b0 + 1:a1])) * dt > 0.05
        step = abs(m1 - m0) >= min_step and trans <= max_trans
        if step or gap or dip(t[(a0 + b0) // 2], t[(a1 + b1) // 2]):  # look from mid-plateau to mid-plateau
            notes[-1][2] = (t[b0] + dt + t[a1]) / 2 if not gap else t[b0] + dt
            notes.append([m1, (t[b0] + dt + t[a1]) / 2 if not gap else t[a1], t[b1] + dt])
        else:  # same note (drift or glide): extend
            notes[-1][2] = t[b1] + dt
    # where neighbouring notes are separated by a quiet gap (> 15 dB below both), end/start the notes at
    # the gap edges so the pattern gets a rest there instead of playing through
    for i in range(len(notes) - 1):
        c = notes[i][2]
        sel = (env_t >= c - 0.08) & (env_t <= c + 0.08)
        e, et = env_db[sel], env_t[sel]
        if len(e) < 5: continue
        k = int(np.argmin(e)); lo = e[k]
        if e[:k + 1].max() - lo > 15 and e[k:].max() - lo > 15:
            q = e < lo + 0.5 * (min(e[:k + 1].max(), e[k:].max()) - lo)
            g0 = k
            while g0 > 0 and q[g0 - 1]: g0 -= 1
            g1 = k
            while g1 < len(e) - 1 and q[g1 + 1]: g1 += 1
            if et[g1] - et[g0] > 0.015:
                notes[i][2] = float(et[g0]); notes[i + 1][1] = float(et[g1])
    return [tuple(n) for n in notes] if len(notes) >= 2 else []


def plan(x, sr, info, yin):
    """Pick candidate structures and initial values from the analysis of the (onset-aligned) take."""
    import librosa
    hop = 256
    seg = x[: int((info['off'] - info['on']) * sr) + 1]
    y16 = __import__('scipy.signal', fromlist=['resample_poly']).resample_poly(seg, 1, 3)
    f0, voiced = yin(y16, sr // 3)
    f0_st = octave_fix(12 * np.log2(np.where(voiced, f0, np.nan) / 440) + 69)
    t = np.arange(len(f0)) * hop / (sr // 3)
    vfrac = float(voiced.mean()) if len(voiced) else 0.0
    pitched = vfrac > 0.3
    dur = info['off'] - info['on']
    base = float(np.nanmedian(f0_st[len(f0_st) // 3:])) if pitched and np.any(voiced[len(f0_st) // 3:]) else info['midi']
    cont = fit_contour(f0_st, t, base) if pitched else dict(pa=0, pb=0, pc=1, patt=0.01, pdec=0.1)
    vr, vd = vibrato(f0_st, hop / (sr // 3)) if pitched else (5.0, 0.0)
    rms = librosa.feature.rms(y=seg, frame_length=1024, hop_length=240)[0] + 1e-9
    pk = int(np.argmax(rms)); env = rms / rms[pk]
    # attack as in the page's features: 20 ms frames, 5 ms hop, first > -30 dB to first > -3 dB re peak
    fl, lh = int(0.02 * sr), int(0.005 * sr)
    e = np.array([np.mean(seg[i:i + fl] ** 2) for i in range(0, max(1, len(seg) - fl), lh)]) + 1e-12
    ldb = 10 * np.log10(e / e.max())
    att = max(0.001, (int(np.argmax(ldb > -3)) - int(np.argmax(ldb > -30))) * lh / sr)
    sus = float(np.median(env[int(len(env) * 0.6):int(len(env) * 0.8) + 1])) if len(env) > 5 else 0.5
    below = np.where(env[pk:] < max(sus * 1.1, 0.05))[0]
    dec = max(0.01, (below[0] if len(below) else len(env) - pk) * 240 / sr)
    S = np.abs(librosa.stft(seg, n_fft=1024, hop_length=256)) ** 2
    cent = float(np.sum(librosa.feature.spectral_centroid(S=np.sqrt(S), sr=sr)[0] * S.sum(0)) / (S.sum() + 1e-12))
    flat = float(np.median(librosa.feature.spectral_flatness(S=np.sqrt(S))))
    sharp = att < 0.02
    vals = dict(att=att, dec=dec, sus=float(np.clip(sus, 0, 1)), rel=0.05, detune=0.0, vib=vr, vibmod=vd, **cont,
                cut=float(np.clip(cent * 3, 200, 16000)), lpq=0.5, lpenv=0.0, lpa=0.01, lpd=0.2, lps=0.5,
                fm=0.0, fmh=1.0, fmd=0.2, fms=0.5, nz=0.0,
                ng=0.05 if pitched else 0.8, nhp=max(20, cent / 4), nlp=min(18000, cent * 4), nenv=0.0, nla=0.01, nld=0.2, nls=0.5,
                natt=att, ndec=dec, nsus=float(np.clip(sus, 0, 1)),
                kg=0.3 if sharp else 0.0, kdec=0.015, khp=2000,
                dist=0.0, crush=16, coarse=1, room=0.0, delay=0.0, dtime=0.12, dfb=0.3,
                split=0.5, pa2=0, pb2=0, pc2=1, patt2=0.01, pdec2=0.1, jump2=0)
    # notes: split at pitch steps / loudness dips; >= 2 notes -> one event per note, shared patch
    env_t = np.arange(len(ldb)) * lh / sr + fl / (2 * sr)
    # short percussive hits (a 'bumm' kick) are one event: their quick pitch drop is not two notes (owner, round 3)
    notes = segment_notes(f0_st, voiced, t, ldb, env_t) if pitched and not (dur < 0.5 and att < 0.03) else []
    note_rel = [(m, a / dur, (b - a) / dur) for m, a, b in notes] if len(notes) >= 2 else None
    # within-note pitch bend of the take (semitones), used to protect pitch envelopes in simplification
    if note_rel:
        bend = max((float(np.nanmax(f0_st[(t >= a) & (t < b)]) - np.nanmin(f0_st[(t >= a) & (t < b)]))
                    if np.any(~np.isnan(f0_st[(t >= a) & (t < b)])) else 0.0) for _, a, b in notes)
        vals.update(pa=0.0, pb=0.0, pc=1.0)
    else:
        sm = f0_st[~np.isnan(f0_st)]
        bend = float(np.percentile(sm, 95) - np.percentile(sm, 5)) if len(sm) > 4 else 0.0
    # vibrato depth is capped at 1.2x what the analysis measured (none detected -> at most 0.1 st)
    ranges = {'vibmod': (0.0, max(0.1, 1.2 * vd))}
    if vd > 0:  # and its rate stays near the measured rate
        ranges['vib'] = (max(0.5, vr - 1.5), vr + 1.5)
    structs = []
    if pitched:
        for w in ['sine', 'triangle', 'sawtooth', 'square']:
            structs.append(Structure(wave=w, noise=True, click=sharp and not note_rel, ranges=ranges, notes=note_rel))
        # no single-event fallback when clear notes were found: a slide scores almost as well on the pitch
        # term but sounds wrong (owner, listening round 1)
    else:
        structs.append(Structure(tone=False, noise=True, click=sharp, noise_type='white'))
        structs.append(Structure(tone=False, noise=True, click=sharp, noise_type='pink'))
        structs.append(Structure(wave='sine', noise=True, click=sharp))
        structs.append(Structure(wave='triangle', noise=True, click=sharp))
    return dict(structs=structs, vals=vals, midi=base, pitched=pitched, vfrac=vfrac, sharp=sharp, centroid=cent, flatness=flat, dur=dur,
                notes=notes, bend=bend, vib_depth=vd, vib_rate=vr)
