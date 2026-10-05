# Research summary: mic noise → Strudel code

_2026-10-05. Summary of eight research notes in [research/](research/). Each claim here is traced, with evidence tags, in the note it links to. Nothing here is legal advice._

## 1. The question

Auralize records a take from the mic and puts it on a track as **Strudel code**:

- **Replicate:** code whose sound is as close as possible to the recording itself (voice colour, breath, noise included).
- **Perform:** the notes and rhythm the user voiced (beatbox, hum, whistle, sung syllables), played on the preset instrument they most plausibly meant.

Constraints: local CPU processing on a modest laptop, near-zero running cost, a provider-agnostic and optional LLM, AGPL-3.0 (Strudel), and assets that allow commercial use when shipped.

## 2. What already exists

| Area | State of the art | Gap Auralize fills | Note |
|---|---|---|---|
| **Hum → Strudel** | ≥ 8 tiny 2026 repos emit `note("…")` from the mic (strudel-tuner AGPL, melograph GPL, mujic AGPL, …). All melody-only, mostly unlicensed, none with a timeline | Grid-accurate transcription against a click, instrument choice, editable track | [06](research/06-prior-art-products-oss.md) §2.1 |
| **Beatbox → Strudel** | Nothing. Beatbox → MIDI exists commercially (Dubler 2, DubBox, Bace) and in OSS (Beatrice, MIT) | The whole feature | [06](research/06-prior-art-products-oss.md), [01](research/01-vocal-percussion.md) |
| **Recording → synth patch (Replicate)** | Engine-specific only: Synplant 2 Genopatch (search over its FM engine), Syntheon (Vital), research on Dexed/Surge/Massive. Nothing targets Strudel/superdough | The whole feature | [06](research/06-prior-art-products-oss.md) §1, [04](research/04-sound-matching.md) |
| **Audio/MIDI → readable Strudel** | Decomposer (2026; Apache-2.0 code and 8B model, CC BY dataset): MIDI → idiomatic Strudel with RL for readability. Audio input and timbre are its stated future work | Audio front-end + timbre | [06](research/06-prior-art-products-oss.md) §0 |
| **Vocal percussion research** | Segment-and-classify with per-user k-NN calibration (LVT 2018; Delgado et al. 2019–2022). Best user-based .899 vs user-agnostic .725 accuracy | Productising it, plus Strudel kit choice | [01](research/01-vocal-percussion.md) |
| **Singing/humming transcription** | pYIN + note HMM (Tony) is the permissive baseline; learned segmenters are better but nearly all non-commercial; humming is under-served | Known-tempo grid decoding, key/tuning clean-up, Strudel emission | [02](research/02-melody-transcription.md) |
| **Choosing an instrument from a voice** | Query-by-vocal-imitation retrieval: MRR ≈ 0.6 at best on coarse sets; 0.21–0.36 in the 2025 QVIM challenge | Rank-and-suggest with register/articulation cues and user choice | [03](research/03-instrument-choice-presets.md), [07](research/07-embeddings.md) |

**Positioning.** Strudel and Tidal maintainers are openly sceptical of LLM-written code. Auralize should present itself as a transcription and sound-design aid whose output is ordinary, readable Strudel, and should not send LLM-written code upstream ([06](research/06-prior-art-products-oss.md) §3).

## 3. Measured this week on the target laptop

| Measurement | Result | Note |
|---|---|---|
| Headless superdough render of a 1 s candidate (Chromium via Playwright) | 5.7 ms in-page, ~15 ms round trip; **~190 candidates/s on 8 pages**; supersaw + ladder 86/s | [05](research/05-strudel-audit.md) §4.4 |
| Determinism | Bit-identical across runs, pages and browsers **after a fix**: superdough's `ended` cleanup races offline rendering and made `vowel` non-deterministic | [05](research/05-strudel-audit.md) §4.5 |
| Long renders | One context: 61 s of dense music in 56 s (quadratic). Chunked + overlap-add: 4.4 s (14× real time) | [05](research/05-strudel-audit.md) §4.7 |
| Memory | Each render leaks ~2 MB in the page; recycle pages every 100 renders | [05](research/05-strudel-audit.md) §4.7b |
| **CMA-ES Replicate spike**, 10 real voice sounds, 21-parameter Strudel template | Loss −16…−40% (mean −29%) vs DSP init; 73% of the gain within 250 renders (~6 s); ~35 s per 1 s sound at 1,500 renders; pitch within 10–35 cents; **the template limits fidelity** (log-mel error still 6–12 dB) | [04](research/04-sound-matching.md) §5.6 |
| Beatbox onset detection on AVP | F = 0.92–0.95 at ±50 ms (HFC best; log-RMS most precise) | [01](research/01-vocal-percussion.md) §3.1 |
| Beatbox hit classification on AVP (4 classes, improvisations) | Hand-crafted features + k-NN: **0.82** calibrated, **0.80 with 5 examples per sound**, 0.56–0.63 zero-shot; generic embeddings worse (0.67–0.78) | [01](research/01-vocal-percussion.md) §3.3 |
| Real-drum transcription model (ADTOF) on beatbox | Fails (kick F 0.0005, snare 0.02 at default thresholds) | [01](research/01-vocal-percussion.md) §3.2 |
| f0 trackers on vocadito (40 tracks, CPU) | Neural trackers all reach RPA ≈ 0.98 clean (FCPE 0.988, RMVPE/CREPE-tiny 0.984, PESTO 0.982, SwiftF0 0.980; pYIN 0.968). RMVPE is the most noise-robust (0.973 at 0 dB SNR) but its usual weights are research-only; **SwiftF0 has the best overall accuracy at its default voicing threshold (OA 0.925)**, is MIT and 135 KB | [02](research/02-melody-transcription.md) §A.9 |
| Note transcription on 50 HumTrans clips | **pYIN + note HMM: onset F 0.83, onset+pitch 0.69** (octave-invariant; 0.83 on female clips); basic-pitch 0.63 / 0.48; male clips collapse because of the dataset's octave labelling | [02](research/02-melody-transcription.md) §2.y |
| Known-tempo rhythm quantisation (synthetic) | Straight 16ths: 99–100% exact slots at ≤ 20 ms jitter (80–140 BPM); with triplets mixed in, 98% at 80 BPM but 81–89% at 110–140 BPM; ~63–87% at 50 ms jitter | [02](research/02-melody-transcription.md) §D.1 |
| Embeddings on CPU | EfficientAT mn04 0.9 ms, CED-tiny 3 ms, CLAP q8 63 ms (per 1 s / 1 s / 10 s) | [07](research/07-embeddings.md) §2 |

## 4. Reuse table (what to build on, and under which licence)

Ship = usable in a distributed AGPL Auralize build, commercially. Full table: [08 §2](research/08-verification.md).

| Need | Use | Licence | Ship? |
|---|---|---|---|
| Engine, language, code as truth | Strudel / superdough (Codeberg uzu/strudel HEAD) | AGPL-3.0-or-later | Yes |
| Desktop shell, identical Web Audio for search and playback | Electron | MIT | Yes |
| Model runtime | onnxruntime | MIT | Yes |
| f0 | SwiftF0 ONNX (135 KB); pYIN; torchcrepe; PESTO | MIT; GPL-2.0/ISC; MIT; LGPL-3.0 | Yes (NC-training-data caveat for SwiftF0/CREPE); RMVPE and FCPE weights are research-only or unclear |
| Note candidates | basic-pitch (ONNX 230 KB) | Apache-2.0 | Yes |
| Note HMM reference | Tony / pYIN-notes | GPL-2.0 | Yes |
| Onsets, features | essentia.js; Meyda | AGPL-3.0; MIT | Yes |
| Embeddings | EfficientAT mn04/mn10; CED-tiny/mini; LAION-CLAP | MIT; Apache-2.0; Apache-2.0 | Yes |
| Optimiser | CMA-ES (pycma BSD-3; a ~150-line JS port) | BSD-3 / own | Yes |
| Sounds | VCSL (CC0), uzu-drumkit (Unlicense), FluidR3 GM (MIT), GeneralUser GS (v2.0 licence) | permissive | Yes |
| Sounds with unclear licences | tidal-drum-machines, Dirt-Samples, dough-samples; Aspirin/JCLive/Chaos/SBAWE32 GM banks | none / risky | Load from CDN at the user's choice; don't redistribute |
| Research only | MERT, MuScriptor, ROSVOT, SOME/GAME, STARS, Sheet Sage, RAVE, ADTOF weights, QBV checkpoints | CC BY-NC(-SA) or none | No |
| MIDI → readable Strudel (later) | Decomposer code, model, dataset | Apache-2.0 / CC BY 4.0 | Yes, but 8B parameters: an optional offline "tidy" pass |

## 5. Datasets

| Dataset | Content | Licence | Use |
|---|---|---|---|
| AVP | 28 amateurs, 9,780 beatbox hits, laptop mic | CC BY 4.0 | train + eval (drums) |
| beatboxset1 | expert beatboxing | CC BY-SA 3.0 | eval |
| LVT | 20 amateurs, 841 hits | none | eval with permission |
| vocadito | 40 solo singing tracks, f0 + notes | CC BY 4.0 | train + eval (melody, sung tones) |
| HumTrans | 56 h humming, score-aligned labels | CC BY-NC 4.0 | eval only |
| Molina 2014, MIR-QBSH, MIR-ST500 and others | singing / query-by-humming | various, mostly eval only | [02 §3](research/02-melody-transcription.md) |
| VocalSketch, VocalImitationSet, VimSketch | vocal imitations of instruments and everyday sounds | CC BY 4.0 (per-file Freesound licences for VIS references) | eval (instrument choice, Replicate) |
| **Owner's own recordings** | the target mic, voice and room | own | **primary test set** ([PROTOTYPE.md](PROTOTYPE.md) §4) |

## 6. Patents (US)

| Patent | Claims (independent) | Expires | Design consequence |
|---|---|---|---|
| **US 11,978,473 B1** (Bace) | A **CNN** classifies a user's percussion; its **input layer is sized to the number of user-recorded sounds** (kick + snare at least) | ≈ 2042-04 | Calibrate with k-NN / prototypes on embeddings or features, not a per-user CNN keyed to recorded sounds |
| **US 12,437,735 B2** (ByteDance; granted 2025-10-07; CN family active) | A **network trained on beatbox samples outputs an activation map with activation times** from a spectrogram, decoded into a transcript with instrumental music | ≈ 2042-03 | Onsets from DSP, per-hit classification with generic embeddings; no beatbox-trained activation network without legal review |
| SoundHound US 8,473,283 B2 | hum/sing transcription pitch selection | 2032 | Not analysed in depth (track 6) |

Get a lawyer's view before a commercial release of Perform-drums ([08 §1](research/08-verification.md)).

## 7. Gaps and open problems
1. **Replicate fidelity** is limited by what a compact Strudel template can express; richer templates (oscillator choice, transient layer, segments) come first, then smarter search ([04](research/04-sound-matching.md) §9).
2. **Humming transcription** lacks commercially clean training data; HumTrans is NC and its labels need re-alignment.
3. **Instrument choice from a voice** is weakly determined; rank and let the user choose, and learn from choices.
4. **Per-user adaptation** is where accuracy comes from (drums especially); the UI must make calibration and corrections cheap.
5. **No public evaluation set matches the product** (laptop mic, click track, mixed noises). The owner's recordings are the test set.
