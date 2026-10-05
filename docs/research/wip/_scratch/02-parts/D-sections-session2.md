
## D.1 Rhythm quantisation against a known tempo (Section 4)
_Session 2. Fork D's prose for Sections 4–6 was never written; this is rebuilt from its verified Strudel table above, its simulation scripts (`/mnt/data/Auralize/ext/forkD-sim/quant_sim*.py`, re-run this session) and the literature it had gathered._

**Setting.** Auralize records against a click at the project tempo, with a count-in, after latency calibration. That removes the hardest parts of rhythm transcription (tempo and downbeat estimation). What remains is assigning each performed onset to a grid slot.

**Approach (recommended):**
1. Correct onsets for the measured input latency and a per-take global offset (the singer's consistent anticipation or lag, estimated as the offset that best fits the grid).
2. Decode slots with a small **HMM / dynamic program over metrical positions** (Cemgil & Kappen 2003 and Nakamura et al. 2017 are the standard references [R]): states are positions within the beat at 1/12-beat resolution (covering 16ths and triplets); transition costs encode a **metrical prior** (beat > 8th > 16th > triplet) and the constraint that a beat is either duple or triplet, never both; emission costs are the timing deviation (σ ≈ 20–40 ms for amateurs).
3. Optionally track slow phase drift as a hidden state (singers drift against the click over long phrases).
4. Durations: note ends snap to the next onset or to a slot boundary; repeated same-pitch notes use `!` and holds use `_` or `@n` in mini-notation.
5. Present the result with a "simplicity" slider (coarser grid / fewer triplets) rather than a single answer, and make every correction a one-click edit.

**Simulation (synthetic, re-run in session 2)** [M]: see the table below (filled from `quant_sim3.py`). Nakamura's RT code (C++, `nakamura-RT/`) has **no licence**, so it is a reference only; the DP is small enough to write from scratch.

**Strudel output.** One cycle = one bar (`setcpm(bpm/4)` in 4/4, `setcpm(bpm/3)` in 3/4). A multi-bar phrase is a flat mini-notation string with `.slow(nBars)` so ties can cross bar lines, or `<[bar1] [bar2]>` when no tie crosses a bar (Fork D, verified). Swing: if off-beat 8ths land at fraction p of the beat, emit `.swingBy(2(p − 0.5), 4)`.

## D.2 Pitch clean-up: tuning, key and snapping (Section 5)
- **Tuning offset:** amateurs are often consistently sharp or flat by tens of cents. Estimate a global offset as the circular mean of (note pitch − nearest semitone), and allow slow drift across a take (a smoothed running offset).
- **Note pitch:** the median (or Hann-weighted median, as in Yong et al. 2023) of the f0 inside the note, after trimming the first ~50 ms (scoops) and the last ~30 ms.
- **Key:** use the project key if set. Otherwise score the 24 major/minor keys with duration-weighted pitch-class profiles (Krumhansl–Kessler / Temperley) [R]; short phrases are ambiguous, so keep the top-3 and let the user pick. Never let the key override a confidently sung chromatic note: snapping is a soft prior in the Viterbi pitch decoding, not a hard rule.
- **Strudel's own `.scale()` snapping is too naive** (nearest scale tone, ties upward; verified by Fork D), so snap in the analysis pipeline and emit exact `note()` names or `n().scale()` degrees.
- **Octave placement:** transpose to the chosen preset's comfortable range (track 3 range tables), not the singer's register.

## D.3 Expression → Strudel (Section 6)
| Performed feature | Detect | Emit (verified names, Fork D) | Default |
|---|---|---|---|
| Loudness per note | RMS / loudness peak per note, normalised per take | `.velocity("…")` (multiplied into gain) | quantise to 3–4 levels for readability |
| Vibrato | f0 modulation 4–8 Hz, depth in semitones | `.vib(rate).vibmod(depth)`, e.g. `.vib("5:0.3")` | only above ~0.15 st depth |
| Scoop / glide into a note | f0 trajectory over the first 50–150 ms | `.penv(-k).pattack(t)` (starts k st below) | only for clear scoops; there is no general portamento in superdough |
| Staccato / legato | note length vs inter-onset interval | `.legato(x)` / `.clip(x)` (patternable) | one value per phrase unless it varies a lot |
| Micro-timing (feel) | residuals after quantisation | `.late("…")` / `.early("…")`, or `.swingBy()` | off by default ("tight"), opt-in "humanise" |
| Breath / consonant noise | aperiodicity at onsets | not emitted in Perform mode (it belongs to Replicate) | |
