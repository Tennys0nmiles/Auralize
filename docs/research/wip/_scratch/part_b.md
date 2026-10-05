### 5.5 Pilot: CMA-ES on supradough against synthetic voice targets — IN PROGRESS (TODO: final numbers)
Partial results so far [M] (scratchpad `bench/pilot2.py`; 3 band-passed saw layers + band-passed white-noise layer, shared ADSR + vibrato, 18 normalised parameters; loss = level-normalised 5-scale STFT (spectral convergence + log-magnitude L1); 2,000 renders per run; 8 Node workers; machine shared, load ~20):
- **In-domain** (target rendered by the same template, random hidden parameters), random init → CMA-ES: loss 2.339 → 1.680 (250 renders) → 1.402 (1,000) → **1.353 (2,000)**; parameter MAE 0.264 (best layer permutation) vs 0.268 (as ordered) on a 0–1 scale — i.e. **even in-domain, a naive 18-D search from random init does not recover the patch in 2,000 renders** (high-Q band-pass centres on a harmonic source behave like frequency parameters: rugged landscape). 78 s wall.
- **Synthetic voice, static /a/** (impulse-train glottal source with −12 dB/oct tilt, jitter, 5.5 Hz vibrato, aspiration noise, 4-formant cascade 700/1150/2600/3500 Hz): DSP analysis found f0 MIDI 49.32 (true 49.65 at start; target drifts +0.3 st), LPC formants 703/1142/2648 Hz. DSP-init alone: loss 4.697. Random init + CMA-ES: 4.659 → 2.240 (250) → 1.828 (1,000) → **1.724 (2,000)**, 104 s.
- TODO: DSP-init + CMA-ES (static), glide target runs (static template vs `bpenv` glide template vs two segments). Interpretation to be written when the run finishes.

---

