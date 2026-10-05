#!/usr/bin/env python3
"""Quick sanity analysis / comparison of rendered WAV files.

usage: analyze.py a.wav [b.wav]
  - prints duration, peak, RMS, detected onsets and the dominant frequency after each onset
  - with two files: sample-exact comparison (max abs diff, SNR, bit-identical?)
"""
import sys
import numpy as np
from scipy.io import wavfile


def load(p):
    sr, x = wavfile.read(p)
    if x.dtype == np.int16:
        x = x.astype(np.float32) / 32768.0
    x = x.astype(np.float64)
    if x.ndim == 1:
        x = x[:, None]
    return sr, x


def describe(p):
    sr, x = load(p)
    mono = x.mean(axis=1)
    hop = int(0.01 * sr)
    frames = len(mono) // hop
    rms = np.array([np.sqrt(np.mean(mono[i * hop:(i + 1) * hop] ** 2)) for i in range(frames)])
    onsets = []
    for i in range(1, frames):
        if rms[i] > 0.01 and rms[i] > 2.5 * (rms[i - 1] + 1e-6) and (not onsets or i - onsets[-1] > 5):
            onsets.append(i)
    print(f"{p}: sr={sr} ch={x.shape[1]} dur={len(mono)/sr:.3f}s peak={np.abs(x).max():.4f} rms={np.sqrt(np.mean(mono**2)):.4f}")
    for o in onsets:
        seg = mono[o * hop: o * hop + int(0.15 * sr)]
        if len(seg) < 1024:
            continue
        w = seg * np.hanning(len(seg))
        spec = np.abs(np.fft.rfft(w, 1 << 16))
        freqs = np.fft.rfftfreq(1 << 16, 1 / sr)
        band = (freqs > 40) & (freqs < 5000)
        f0 = freqs[band][np.argmax(spec[band])]
        print(f"   onset {o*hop/sr:6.3f}s  peak-bin {f0:8.2f} Hz  frame-rms {rms[o]:.3f}")
    return sr, x


def compare(a, b):
    sra, xa = load(a)
    srb, xb = load(b)
    n = min(len(xa), len(xb))
    d = xa[:n] - xb[:n]
    sig = np.sqrt(np.mean(xa[:n] ** 2))
    err = np.sqrt(np.mean(d ** 2))
    snr = 20 * np.log10(sig / err) if err > 0 else float('inf')
    print(f"compare: len {len(xa)} vs {len(xb)}  max|diff|={np.abs(d).max():.3e}  rms diff={err:.3e}  SNR={snr:.1f} dB  identical={bool(np.all(d == 0)) and len(xa) == len(xb)}")


if __name__ == '__main__':
    describe(sys.argv[1])
    if len(sys.argv) > 2:
        describe(sys.argv[2])
        compare(sys.argv[1], sys.argv[2])
