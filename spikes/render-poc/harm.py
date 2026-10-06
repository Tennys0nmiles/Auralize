"""Harmonicity of a rendered line: harmonic-to-noise ratio and the fundamental's share, per frame, at the f0
actually sounding near each transcribed note. Used by the static audit and by Replicate's final cleanup."""
import numpy as np
SR = 24000


def hnr_track(y, midi_of_t, sr=SR, win=0.08, hop=0.02, both=False):
    """Per frame with a note: find the sounding f0 within +-1.2 st of the note (harmonic-comb search, 10-cent steps),
    then HNR = energy within max(30 cents, 15 Hz) of its harmonics vs the rest of 0.5*f0..8 kHz (dB), and the
    fundamental's share of that band (dB). Low HNR = noise / inharmonic buzz; low f0 share = upper partials dominate."""
    w, h = int(win * sr), int(hop * sr); H, F0s = [], []
    win_ = np.hanning(w); nf = 1 << int(np.ceil(np.log2(w * 4))); f = np.fft.rfftfreq(nf, 1 / sr)
    for i in range(0, len(y) - w, h):
        m = midi_of_t((i + w / 2) / sr)
        if m is None: continue
        fr = y[i:i + w] * win_
        if np.sqrt(np.mean(fr ** 2)) < 1e-4: continue
        S = np.abs(np.fft.rfft(fr, nf)) ** 2
        best = None
        for c in np.arange(-120, 121, 10):
            f0 = 440 * 2 ** ((m + c / 100 - 69) / 12)
            ks = np.arange(1, int(8000 / f0) + 1)
            idx = np.clip(np.round(ks * f0 / (sr / nf)).astype(int), 0, len(S) - 1)
            e = S[idx].sum()
            if best is None or e > best[0]: best = (e, f0)
        f0 = best[1]
        band = (f > 0.5 * f0) & (f < 8000)
        k = np.maximum(1, np.round(f / f0)); tol = np.maximum(k * f0 * (2 ** (30 / 1200) - 1), 15.0)
        harm = band & (np.abs(f - k * f0) < tol)
        fund = band & (np.abs(f - f0) < max(f0 * (2 ** (30 / 1200) - 1), 15.0))
        tot = S[band].sum() + 1e-12
        H.append(10 * np.log10(S[harm].sum() / (S[band & ~harm].sum() + 1e-12) + 1e-12)); F0s.append(10 * np.log10(S[fund].sum() / tot + 1e-12))
    return (np.array(H), np.array(F0s)) if both else np.array(H)


def note_lookup(r):
    step = 60 / r['bpm'] / 4
    ev = [((e['s0'] * step, e['s1'] * step) if 's0' in e else (e['t0'], e['t1']), e['midi']) for e in r['events'] if e.get('midi') is not None]
    def f(t):
        for (a, b), m in ev:
            if a + 0.03 <= t < b - 0.02: return m
        return None
    return f


