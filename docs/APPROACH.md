# Approach: candidate methods per mode

_2026-10-05. Evidence for every claim is in [RESEARCH.md](RESEARCH.md) and [research/](research/). This document compares the options; [PROTOTYPE.md](PROTOTYPE.md) picks a direction and says how to test it._

## 0. Shared front end (both modes)

**Record, then convert.** The user records a take against the project tempo with a count-in; analysis runs offline on the take, and a few seconds of latency is fine.

| Step | Approach | Why |
|---|---|---|
| Capture | Electron `getUserMedia` with **echoCancellation, noiseSuppression and autoGainControl off**, raw PCM via AudioWorklet, 48 kHz | Those three filters wreck beatboxing and humming (they gate transients and pump levels) |
| Latency | One-time round-trip measurement (play a click, record it) + optional "say *ta* on the clicks" calibration | Grid accuracy needs the input/output offset; HumTrans' misaligned labels show what happens without it |
| Click | Through headphones | Keeps the click out of the take |
| Routing | The user picks the mode; an AudioSet tagger (CED-tiny / EfficientAT, ~1–3 ms) can suggest it (hum / whistle / beatbox / noise) | Auto-detection is a nice-to-have |

## 1. Replicate: the synth sound the voice imitates, as Strudel code

_Goal revised 2026-10-05 (DECISIONS L8): output should sound like a synth, not a voice. The loss compares imitation-relevant features rather than full spectral detail, and templates are synth-only. Sections below predate the change where they mention formants or voice colour._

### Candidate approaches

| # | Approach | How | Pros | Cons / failure cases |
|---|---|---|---|---|
| R0 | **Sample baseline** | Load the take as a sample: `s("take1")` | Perfect fidelity; trivial | Not "replicated"; not re-pitchable without artefacts; the upper bound only |
| R1 | **DSP mapping only** | Analyse f0, loudness envelope, LPC formants, noisiness, centroid; map directly to a fixed template | Instant, interpretable, deterministic | Coarse: measured log-mel error 8.6–18.8 dB on 10 real sounds |
| R2 | **Analysis-by-synthesis: DSP init + CMA-ES on the real renderer** | R1 as the start point, then CMA-ES over template parameters, scoring renders from superdough itself | Measured −29% loss on average, 73% of the gain within 250 renders (~6 s); works with any Strudel feature; no training | Template-limited; high-Q band-passes on a harmonic source make the landscape rugged; ~20–35 s per sound at 1,500 renders (Python loss; can be faster) |
| R3 | **Discrete structure + continuous search** | Outer loop over template variants (oscillator type per layer, number of layers, transient layer, 1–4 time segments); R2 inside | Addresses the main measured limit; picks the simplest adequate structure | Multiplies render cost by the number of structures (prune with R1 features) |
| R4 | **Amortised inverse network** | Train a network on synthetic (code → render) pairs to predict parameters; refine with R2 | Fast proposals; good starting points | Literature: networks trained on synth renders fail on voices (domain gap); needs Runpod training; only an initialiser |
| R5 | **Retrieval** | Pre-render a library of patches; nearest neighbour by embedding; refine with R2 | Cheap at query time; diverse starts | Library coverage; embedding mismatch for vocal sounds |
| R6 | **LLM-written code with render feedback** | LLM proposes structure; renderer + loss gives localised counterexamples; LLM revises | Can propose idiomatic structure | LLMs set numbers badly (literature); provider cost; non-deterministic; optional only |
| R7 | **Custom Auralize voice** (e.g. a formant/glottal oscillator registered in superdough) | Add a synth whose parameters match voices | Higher fidelity per parameter | Code no longer runs on plain strudel.cc; maintenance |

### Representation ("patch IR")
A small tree that maps 1:1 to readable Strudel: up to 3 layers (tonal source through band-pass "formants", filtered noise, transient), each with ADSR, optional pitch envelope and vibrato, plus up to 4 time segments. Pitch comes from analysis and is stored as `note(…)`, so a patch stays playable at other pitches. A simplification pass rounds values and drops inaudible layers; the user's detail slider picks a point on the loss-vs-code-size curve.

### Loss
Level-normalised multi-resolution STFT (search), plus f0 error in cents, loudness envelope and an embedding term (EfficientAT, ~1 ms) for final re-ranking. Weights are tuned with pairwise listening data. The measured spike showed the STFT loss and log-mel can disagree, so a listening test decides.

### Evaluation
Objective: STFT loss, log-mel L1, f0 cents, envelope correlation, code size, time to fit. Subjective: MUSHRA-style tests (take = hidden reference; low-passed take and 1-layer fit = anchors) and "which is closer?" pairs. Re-pitchability: render the fit ±1 octave and judge.

## 2. Perform: drums from beatboxing

| # | Approach | Pros | Cons / failure cases |
|---|---|---|---|
| D1 | **DSP onsets + hand-crafted features + rules** (low band = kick, noisy high = hat …) | Zero-shot, tiny | Amateur vocalisations vary a lot; fails on idiosyncratic sounds |
| D2 | **DSP onsets + per-user k-NN on features / generic embeddings** (5 examples per sound) | Best evidence (per-user beats generic); outside both patents' literal claims | Needs a calibration step; confusions snare vs open hat, "k" vs "t" |
| D3 | D2 with a **zero-shot prior** trained on AVP (CC BY 4.0), replaced as the user calibrates | Works before calibration | Prior is weak on unusual vocalisations |
| D4 | **End-to-end activation network** (ADT-style) | Single model | Real-drum ADT fails on voices (measured); a beatbox-trained activation network is what US 12,437,735 claims |
| D5 | **Per-user CNN classifier keyed to recorded sounds** | Strong in papers | Close to US 11,978,473's claims; avoid |

**Pipeline (D2 + D3):** HFC onsets refined with log-RMS (F = 0.95 at ±50 ms on AVP) → latency correction → per-hit hand-crafted features (MFCC/spectral/envelope; on AVP these beat generic embeddings: 0.82 vs ≤ 0.78 accuracy) → k-NN on the user's classes (0.80 with 5 examples per sound vs ~0.6 zero-shot) → grid quantisation (DP, §3) → `s("bd ~ sd ~, hh*8")` with velocity → kit chosen by similarity between the user's hits and each Strudel bank's samples.

**Failure cases:** rolls and flams (< 60 ms apart), hits under a hum or bass line, breath and handling noise, laptop-mic AGC flattening velocity.

**Evaluation:** onset F at ±25/±50 ms; per-class F; exact-slot accuracy after quantisation; corrections per bar; zero-shot vs 1/3/5-shot calibration curves on AVP and on the owner's recordings.

## 3. Perform: melody from humming, singing or whistling

| Stage | Options | Recommendation |
|---|---|---|
| f0 | pYIN (DSP), SwiftF0 / CREPE / PESTO / RMVPE (neural, ONNX) | SwiftF0 (MIT, 135 KB; best overall accuracy at its default voicing threshold on vocadito, RPA within 0.01 of the best neural trackers, robust to noise); pYIN as the DSP fallback. RMVPE is more noise-robust but its weights are research-only |
| Note segmentation | HMM on f0 (Tony-style) + energy/consonant onsets; basic-pitch onsets as a second opinion; learned segmenters (mostly NC) | HMM + energy onsets now (measured best on 50 HumTrans clips: onset F 0.83, onset+pitch 0.69 octave-invariant, vs basic-pitch 0.63 / 0.48); a small clean-data segmenter later |
| Tuning, key | global + drifting tuning offset; key from duration-weighted pitch-class profiles or the project key; soft snapping in a Viterbi | as listed; offer top-3 keys for short phrases |
| Rhythm | known tempo and count-in; DP/HMM over metrical slots (1/12 beat), metrical prior, per-beat duple-vs-triplet | DP or simple snapping: ~99% exact slots for straight rhythms at ≤ 20 ms jitter in simulation; mixed triplets at fast tempi are the hard case (81–89%), so let the user set the grid/feel per phrase |
| Expression | velocity, vibrato (`vib`/`vibmod`), scoops (`penv` + `pattack`), legato | emit only above thresholds; "tight" by default |
| Output | `note("c4 [d4 e4] ~ g4@2")` per bar, `.slow(n)` for ties across bars; `n().scale()` when a key is set | readable mini-notation |

**Failure cases:** octave errors on low male hums; repeated same-pitch notes merged; scoops at note starts split notes; key ambiguity in short phrases; drift against the click.

**Evaluation:** frame f0 (RPA/RCA/OA); notes (COn, COnP, COnPOff); grid (exact slots, exact bars); edits per phrase.

## 4. Perform: choosing the instrument

| # | Approach | Pros | Cons |
|---|---|---|---|
| I1 | **Rules from voice cues** (register, articulation, envelope, vibrato, source type: lip buzz → brass, whistle → flute, hum → pad/organ …) | Explainable, instant | Coarse |
| I2 | **Embedding similarity** between the take and each preset rendered with the transcribed notes | Data-driven; ~1 s for 128 presets (render + embed) | QBV evidence says imitations retrieve poorly (MRR 0.2–0.6) |
| I3 | **CLAP zero-shot text labels** | Text side for free | No published evaluation on imitations |
| I4 | **Learn from the user's choices** | Personal; improves with use | Cold start |

**Recommendation:** I1 + I2 combined into a top-3 suggestion list (default = top-1), with I4 re-weighting over time. Presets: Strudel GM soundfonts (clean banks first), VCSL, drum-machine banks loaded from their CDN, user packs. Evaluate with the VocalSketch name-stimulus imitations and a choice log.

## 5. Optional text hints for Replicate and instrument matching (owner request, L15)

The user can add a short description to a take, e.g. "drums", "techno synth", "heavy bass sound, low bit depth, crunchy". **Empty by default:** without a hint, everything works from the audio alone, as above.

**Principle: the hint narrows the search; the audio decides.** Measurements (timing, pitch, loudness, spectrum) are never overridden by text. The hint only changes *which* candidates are considered and where the search starts.

**How it works:**
1. **Parse the hint into a structured constraint object** (a fixed JSON schema, validated):
   ```json
   { "role": "bass", "families": ["synth bass"], "register": "low",
     "character": ["crunchy", "lo-fi"], "effects": {"crush": [3, 6], "distort": [0.3, 0.8]},
     "templates": ["saw+sub", "square+sub"], "exclude": ["pads", "acoustic"] }
   ```
2. **The hint is always interpreted by a language model. No keyword tables** (owner decision: it must be robust and flexible to any wording).
   - **Default: a small local LLM on the CPU**, so hints work with no API key and at $0. It is downloaded on first use and run with llama.cpp-style grammar-constrained decoding, so the output is always valid JSON for the schema. Candidates with licences that allow shipping, checked 2026-10-05 via the Hugging Face API:
     - **Qwen3-1.7B / Qwen3-4B**, Apache-2.0;
     - **Phi-4-mini-instruct** (3.8B), MIT;
     - **SmolLM3-3B**, Apache-2.0;
     - **Granite-3.3-2B-instruct**, Apache-2.0.

     Avoid Llama 3.2 and Gemma (custom licences) and Qwen2.5-3B ("other"). Expected cost on the target laptop at 4-bit: a ~1–2.5 GB download and a few seconds to ~20 s per hint [R, to be measured]. Pick the model with a small hint-parsing eval in the prototype.
   - **Optional: the user's own provider** (BYOK, a different local server, or the manual copy-paste mode) for better understanding of unusual descriptions. Same schema, same validation.
   - **Grounding, so any wording maps onto what Strudel can actually do:** the prompt contains the schema plus **Strudel's real vocabulary**, generated from the source (every control registered in `core/controls.mjs` with a one-line meaning and valid range; every sound and bank name in the user's loaded libraries, with family tags). The output is **validated against that registry**: unknown controls or out-of-range values are rejected and re-asked once, then dropped.
   - The model only fills the schema. It never writes code or final numbers that bypass the search.
   - **Complementary semantic score:** CLAP text–audio similarity (local ONNX, Apache-2.0, ~63 ms per 10 s) compares the hint text directly with rendered candidates, as an extra ranking term for the overall impression. It is an embedding model, not a word list. Descriptive words are still mapped to concrete controls by the LLM first. Example: **"airy"** (light, spacious, ethereal, breeze-like) → `room` 0.6–0.9 with a large `size`, soft `delay`/`delayfeedback`, slow `attack` (0.2–1 s) and long `release`, `sine`/`triangle` or gently detuned `supersaw`, slow `phaser` or light `vib`, a quiet high-passed `white`/`pink` noise layer, `hpf` ~150–300 Hz, and no `distort`/`crush`.
3. **Use the constraints:**

   | Where | Effect of a hint |
   |---|---|
   | Routing | "drums" forces the drum pipeline; "bass"/"lead" picks the melody pipeline and target register |
   | Replicate | Restricts the structure loop to matching templates; adds effect layers the analysis wouldn't propose (e.g. `.crush(4).distort(.5)` for "crunchy"); narrows parameter ranges for CMA-ES. The spectrogram score still picks the final values |
   | Instrument choice | Filters the candidate presets (families, banks, exclusions) before render-and-compare; adds a CLAP text-similarity term to the ranking |
   | Drum kit choice | "techno" / "808" / "acoustic" narrows the bank list |

4. **Conflicts:** if the hint and the audio disagree badly (e.g. "drums" on a sustained sung vowel), show both readings and let the user choose. Don't silently trust either.

**Strudel already has the vocabulary for many hints:** `crush` (bit depth), `coarse` (sample-rate reduction), `distort`, `shape`, `lpf`/`hpf` with envelopes, `room`, `delay`, `phaser`, `ftype("ladder")`, `supersaw`, drum-machine banks. So most hints map to existing controls.

**Evaluation:** the same takes with and without hints, measuring whether the hint raises the user's acceptance rate (top-1 / top-3 choice) and the listening score. Plus a hint-robustness check: vague or wrong hints must not make results worse than no hint.

## 6. Text and voice prompts (secondary)
Unchanged in spirit from the pre-pivot design: an optional, provider-agnostic LLM edits code through validated operations, with a manual copy-paste mode. Not part of the first prototype.
