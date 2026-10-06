"""Synthetic hums / sung lines with exact note labels: licence-clean training data for the note segmenter (D16).

Each clip: a random melody on a 16th grid at a random tempo, voiced in one style (closed-mouth hum "mmm", "da-da",
sung vowels "la/oo/ah", or a whistle), humanised (onset jitter, legato vs detached, scoops, glides between some
notes, vibrato, intonation error, drift), through formant filters, breath and background noise, a little room
reverb, a cheap-mic band limit, and sometimes click-track bleed. Labels are the intended notes: [onset s, offset s,
midi] (a glide between legato notes puts the boundary at the glide's middle).
"""
import numpy as np
from scipy.signal import lfilter, butter, sosfilt

SR = 16000
VOWELS = {   # formant frequencies (Hz) and bandwidths, rough adult averages
    'a': ([730, 1090, 2440], [90, 110, 160]), 'o': ([570, 840, 2410], [80, 100, 160]), 'u': ([300, 870, 2240], [70, 100, 160]),
    'e': ([530, 1840, 2480], [70, 110, 160]), 'i': ([270, 2290, 3010], [60, 120, 180]), 'm': ([250, 1150, 2500], [60, 300, 400]),
}
RANGES = dict(low=(38, 60), mid=(45, 69), high=(53, 79), whistle=(72, 96))


def resonator(x, f, bw):
    r = np.exp(-np.pi * bw / SR); th = 2 * np.pi * f / SR
    return lfilter([1 - r], [1, -2 * r * np.cos(th), r * r], x)


def melody(rng, dur_s):
    bpm = rng.uniform(60, 160); step = 60 / bpm / 4
    voice = rng.choice(['low', 'mid', 'high', 'whistle'], p=[0.3, 0.35, 0.25, 0.1])
    lo, hi = RANGES[voice]
    m = int(rng.integers(lo + 4, hi - 4)); t = rng.uniform(0.2, 0.8); notes = []
    while t < dur_s - 0.3:
        L = int(rng.choice([1, 2, 2, 3, 4, 4, 4, 6, 8, 8, 12, 16], p=None)) * step
        if rng.random() < 0.13 and notes: t += int(rng.choice([1, 2, 4])) * step; continue   # a rest
        r = rng.random()
        if r < 0.15: d = 0                                               # repeated note
        elif r < 0.75: d = int(rng.choice([-2, -1, 1, 2]))               # step
        elif r < 0.95: d = int(rng.choice([-5, -4, -3, 3, 4, 5, 7, -7]))  # skip / leap
        else: d = int(rng.choice([-12, 12, -9, 9]))
        m = int(np.clip(m + d, lo, hi))
        notes.append([t, min(dur_s - 0.05, t + L), m]); t += L
    return notes, step, voice


def render(rng, dur_s=6.0):
    notes, step, voice = melody(rng, dur_s)
    style = 'whistle' if voice == 'whistle' else str(rng.choice(['hum', 'da', 'sing'], p=[0.4, 0.3, 0.3]))
    n = int(dur_s * SR); t = np.arange(n) / SR
    f0 = np.zeros(n); amp = np.zeros(n); labels = []
    legato_p = {'hum': 0.6, 'da': 0.1, 'sing': 0.4, 'whistle': 0.4}[style]
    vib_rate, vib_depth = rng.uniform(4.5, 7), rng.choice([0, rng.uniform(0.1, 0.6)], p=[0.4, 0.6])   # semitones
    drift = np.cumsum(rng.normal(0, 0.0008, n)); drift -= drift.mean()                                  # slow pitch drift
    jit = rng.uniform(0.005, 0.03)
    prev_end, prev_m = -1, None
    for i, (a, b, m) in enumerate(notes):
        a = max(0.0, a + rng.normal(0, jit)); b = b + rng.normal(0, jit)
        legato = prev_m is not None and rng.random() < legato_p and abs(a - prev_end) < step * 1.5
        if not legato: b = b - rng.uniform(0.0, max(0.0, min(0.12, 0.4 * (b - a))))   # detached: a gap before the next note (jitter can make b < a)
        b = min(b, dur_s - 0.02)   # jitter can push the end past the clip
        if b - a < 0.06: continue
        ia, ib = int(a * SR), min(n, int(b * SR))
        pitch = m + rng.normal(0, 0.15)                                          # intonation error
        f0[ia:ib] = pitch
        if legato and prev_m is not None and prev_m != m:                      # glide over the boundary
            g = rng.uniform(0.02, 0.12); ga = max(0, int((a - g / 2) * SR)); gb = min(n, int((a + g / 2) * SR))
            f0[ga:gb] = np.linspace(prev_m, pitch, gb - ga)
        elif rng.random() < 0.35:                                               # a scoop up into the note
            sc = rng.uniform(0.3, 2.0); sd = int(rng.uniform(0.03, 0.12) * SR)
            f0[ia:ia + sd] = pitch - sc * (1 - np.linspace(0, 1, len(f0[ia:ia + sd])) ** 0.5)
        env = np.ones(ib - ia)
        att = int(rng.uniform(0.005, 0.05 if style != 'hum' else 0.08) * SR); rel = int(rng.uniform(0.02, 0.1) * SR)
        env[:att] = np.linspace(0, 1, len(env[:att])); env[-rel:] *= np.linspace(1, 0, len(env[-rel:]))
        if legato and style in ('hum', 'sing', 'whistle'): env[:att] = np.maximum(env[:att], 0.85 if prev_m != m else 0.35)  # no re-attack, but repeats dip
        if style == 'da': env[:int(0.03 * SR)] *= np.linspace(0.1, 1, len(env[:int(0.03 * SR)]))
        amp[ia:ib] = np.maximum(amp[ia:ib], env * rng.uniform(0.6, 1.0))
        labels.append([a, b, m]); prev_end, prev_m = b, m
    v = np.where(amp > 0, f0, np.nan)
    v = np.where(np.isnan(v), 0, v + vib_depth * np.sin(2 * np.pi * vib_rate * t) + drift)
    hz = np.where(v > 0, 440 * 2 ** ((v - 69) / 12), 0)
    ph = 2 * np.pi * np.cumsum(hz) / SR
    if style == 'whistle':
        src = np.sin(ph) + 0.03 * np.sin(2 * ph)
    else:
        tilt = rng.uniform(1.0, 2.0); K = int(np.clip(4000 / max(60, np.median(hz[hz > 0]) if np.any(hz > 0) else 200), 4, 40))
        src = sum(np.sin(k * ph + rng.uniform(0, 6.28)) / k ** tilt for k in range(1, K + 1))
        src *= 1 + rng.uniform(0, 0.08) * rng.normal(0, 1, n)                     # shimmer
        vowel = 'm' if style == 'hum' else str(rng.choice(['a', 'o', 'u', 'e', 'i'])) if style == 'sing' else 'a'
        F, B = VOWELS[vowel]
        src = sum(resonator(src, f * rng.uniform(0.9, 1.1), bw) * g for f, bw, g in zip(F, B, (1.0, 0.5, 0.25)))
    y = src * amp
    if style == 'da':   # a short "d" burst at each note start
        for a, b, m in labels:
            ia = int(a * SR); nb = rng.normal(0, 1, int(0.015 * SR)) * np.linspace(1, 0, int(0.015 * SR)) * 0.3
            y[ia:ia + len(nb)] += nb[:len(y[ia:ia + len(nb)])]
    y /= np.max(np.abs(y)) + 1e-9
    # breath, background noise, room, mic
    breath = lfilter(*butter(2, [800 / (SR / 2), 6000 / (SR / 2)], 'band'), rng.normal(0, 1, n)) * amp * rng.uniform(0, 0.08)
    y = y + breath + rng.normal(0, 1, n) * 10 ** (rng.uniform(-60, -28) / 20)
    if rng.random() < 0.3:   # click-track bleed on the beats
        beat = step * 4; c = np.sin(2 * np.pi * 1000 * np.arange(int(0.02 * SR)) / SR) * np.exp(-np.arange(int(0.02 * SR)) / 60) * 10 ** (rng.uniform(-40, -20) / 20)
        for tb in np.arange(rng.uniform(0, beat), dur_s, beat): y[int(tb * SR):int(tb * SR) + len(c)] += c[:len(y[int(tb * SR):int(tb * SR) + len(c)])]
    if rng.random() < 0.7:
        L = int(rng.uniform(0.05, 0.4) * SR); ir = rng.normal(0, 1, L) * np.exp(-np.arange(L) / (L / 5)); ir[0] = 1 / rng.uniform(0.1, 0.5)
        y = np.convolve(y, ir / np.abs(ir).sum() * 3)[:n]
    lo_c, hi_c = rng.uniform(60, 250), rng.uniform(3500, 7800)
    y = sosfilt(butter(2, [lo_c / (SR / 2), hi_c / (SR / 2)], 'band', output='sos'), y)
    y = y / (np.max(np.abs(y)) + 1e-9) * rng.uniform(0.1, 0.9)
    if rng.random() < 0.05: y = np.clip(y * 2, -0.9, 0.9)
    return y.astype(np.float32), labels, dict(style=style, voice=voice, bpm=round(60 / step / 4, 1))


if __name__ == '__main__':
    import soundfile as sf, sys   # python synth.py OUT_DIR [seed]: four example clips to listen to
    rng = np.random.default_rng(int(sys.argv[2]) if len(sys.argv) > 2 else 0)
    for i in range(4):
        y, lab, meta = render(rng); sf.write(f'{sys.argv[1]}/synth_{i}.wav', y, SR); print(meta, len(lab), lab[:3])
