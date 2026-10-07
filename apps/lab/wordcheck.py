"""Did an adjust word change the sound enough to hear? The audio measures for the words (shared with bench_words.py)
and the check after a refit: the refit re-fits everything the word doesn't pin to the voice, and sometimes that undoes
the word (bench_words, 2026-10-06: "brighter" opened the cutoff 2.5x and the line came out exactly as bright, the
resonance and noise re-fitted to the voice's brightness). Such a word then gets its code edit (adjust.quick) on top.
"""
import numpy as np
from scipy.signal import resample_poly

SR = 48000


# ---- one audio measure per word (on the rendered line, 48 kHz mono); "more" should raise it
def _spec(y):
    import librosa
    S = np.abs(librosa.stft(y.astype(np.float32), n_fft=2048, hop_length=512)) ** 2
    rms = np.sqrt(S.mean(0)); act = rms > rms.max() * 0.05
    return S, act, librosa.fft_frequencies(sr=SR, n_fft=2048)


def centroid(y):   # energy-weighted over the whole line (a per-frame median follows the bright attacks of a dark sound)
    S, act, f = _spec(y)
    return float((S[:, act] * f[:, None]).sum() / (S[:, act].sum() + 1e-12)) if act.any() else 0.0


def contrast(y):   # spectral contrast (peaks over valleys) from 400 Hz to 6.4 kHz: a resonant filter adds a peak
    import librosa
    c = librosa.feature.spectral_contrast(y=y.astype(np.float32), sr=SR, n_fft=2048, hop_length=512, fmin=200.0, n_bands=5)
    return float(np.mean(c[1:5]))


def warmth(y):   # low-mid energy over high energy (dB)
    S, act, f = _spec(y); lo = S[(f > 80) & (f < 800)][:, act].sum(); hi = S[(f > 2500) & (f < 10000)][:, act].sum()
    return float(10 * np.log10((lo + 1e-12) / (hi + 1e-12)))


def onset_peak(y):   # how sharp the note starts are: top onset strength over the median
    import librosa
    env = librosa.onset.onset_strength(y=resample_poly(y, 1, 2).astype(np.float32), sr=24000, hop_length=256)
    return float(np.percentile(env, 97) / (np.median(env) + 1e-6))


def held(y):   # how much of its peak level the sound keeps on average (dB): longer, fuller notes -> higher
    import librosa
    r = librosa.feature.rms(y=y.astype(np.float32), frame_length=2048, hop_length=480)[0]
    return float(20 * np.log10((r.mean() + 1e-9) / (r.max() + 1e-9)))


def crest(y):   # spectral peakiness (a resonant filter makes a peak)
    S, act, f = _spec(y); sub = S[(f > 100) & (f < 8000)][:, act]
    return float(np.median(sub.max(0) / (sub.mean(0) + 1e-12))) if sub.size else 0.0


def flatness(y, lo=2000, hi=10000):   # noisiness of the top band (distortion, breath)
    S, act, f = _spec(y); sub = S[(f > lo) & (f < hi)][:, act] + 1e-12
    return float(np.median(np.exp(np.log(sub).mean(0)) / sub.mean(0))) if sub.size else 0.0


def hf_share(y, lo=4000):   # share of the energy above lo Hz (dB): distortion and crushing add upper harmonics
    S, act, f = _spec(y); hi = S[f > lo][:, act].sum(); tot = S[:, act].sum()
    return float(10 * np.log10((hi + 1e-12) / (tot + 1e-12)))


def rolloff(y):   # where 85% of the energy is below (harmonic richness)
    S, act, f = _spec(y); c = np.cumsum(S, 0) / (S.sum(0) + 1e-12)
    r = f[np.argmax(c >= 0.85, axis=0)]
    return float(np.median(r[act])) if act.any() else 0.0


def gap_energy(y):   # energy between notes and after them (reverb, echo): 20th percentile frame level over the 90th
    import librosa
    r = librosa.feature.rms(y=y.astype(np.float32), frame_length=2048, hop_length=480)[0]
    return float(20 * np.log10((np.percentile(r, 20) + 1e-6) / (np.percentile(r, 90) + 1e-6)))


def tail(y):   # the 0.3 s rendered after the loop's last cycle, relative to the loop (reverb and echo ring on)
    n = int(0.3 * SR); a, b = y[:-n], y[-n:]
    return float(10 * np.log10((np.mean(b ** 2) + 1e-12) / (np.mean(a ** 2) + 1e-12)))


def _f0(y):
    import replicate_lines as RL
    f0, v = RL.pyin_adaptive(resample_poly(y, 1, 3).astype(np.float32), hop=160)
    m = np.where(v & (f0 > 0), 12 * np.log2(np.maximum(f0, 1) / 440) + 69, np.nan)
    return m


def vibrato(y):   # pitch wobble inside notes: std of the f0 around its 150 ms running median (cents)
    m = _f0(y); out = []
    for i in range(7, len(m) - 7):
        w = m[i - 7:i + 8]
        if np.isfinite(w).all(): out.append(m[i] - np.median(w))
    return float(np.std(out) * 100) if out else 0.0


def pitch_motion(y):   # how much the pitch moves between frames inside voiced runs (scoops, glides), cents per 10 ms
    m = _f0(y); d = np.abs(np.diff(m)); d = d[np.isfinite(d) & (d < 3)]
    return float(d.mean() * 100) if len(d) else 0.0


MEASURE = dict(bright=centroid, warm=lambda y: -centroid(y), punch=onset_peak, sustain=held, squelch=contrast, grit=hf_share,
               buzz=rolloff, wobble=vibrato, space=tail, echo=tail, swoop=pitch_motion, air=lambda y: flatness(y, 3000, 11000),
               glide=pitch_motion)
UNIT = dict(bright='Hz', warm='-Hz', punch='x', sustain='dB', squelch='dB', grit='dB', buzz='Hz', wobble='c', space='dB', echo='dB',
            swoop='c', air='', glide='c')



# the smallest change one step should make (% for brightness / warmth / punch, else the measure's unit: dB, cents);
# resonance, buzz, scoop, breath and glide have no measure reliable enough to judge by, nor do reverb and echo (their
# tail measure drops when the same refit opens the filter; their amount is pinned directly: room >= +0.35, delay >= +0.25)
MIN_STEP = dict(bright=15.0, warm=15.0, punch=15.0, sustain=1.5, grit=1.5, wobble=10.0)
REL = {'bright', 'warm', 'punch'}


def moved(w, d, y0, y1):
    """How far the word's measure moved the asked way (+) from y0 to y1."""
    m0, m1 = MEASURE[w](y0), MEASURE[w](y1)
    return ((m1 - m0) / (abs(m0) + 1e-9) * 100 if w in REL else m1 - m0) * d


def top_up(code, words, y0, y1, render):
    """Words whose refit moved the sound less than MIN_STEP get their code edit on top (once).
    Returns (code, audio, [words topped up])."""
    import adjust as ADJ
    add = {}
    for w, d in words.items():
        if d and w in MIN_STEP and len(y0) and len(y1):
            try:
                if moved(w, d, y0, y1) < MIN_STEP[w]: add[w] = d
            except Exception:
                pass
    if not add: return code, y1, []
    c2, _ = ADJ.quick(code, add)
    if c2 == code: return code, y1, []
    y2 = render(c2)
    return (c2, y2, sorted(add)) if len(y2) else (code, y1, [])
