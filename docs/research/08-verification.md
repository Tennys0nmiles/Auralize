# 08: Verification of key claims (patents, licences, measured numbers)

_Started 2026-10-05 (session 2). Not legal advice. Tags: [V] read in a primary source this session; [D] derived; [R] recalled/unverified._

## 1. Patents

### US 11,978,473 B1, "Audio classification system" (Bace Technologies LLC)
Source read: USPTO full-text PDF (image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11978473), all 14 pages [V].
- Inventors: Christopher Samuels, Ghazaleh Jowkar, Mohammadbagher Fotouhi, Anita Garic, Ivan Vican. Assignee Bace Technologies LLC, Ferndale MI.
- Provisional 63/138,558 filed 2021-01-18; application 17/577,746 filed 2022-01-18; granted 2024-05-07; patent term adjustment +86 days [V].
- Expected expiry ≈ **2042-04-14** (20 years from 2022-01-18 plus 86 days), if maintenance fees are paid [D]. The handoff's "active to 2042" is correct.
- 14 claims; **two independent claims (1 = system, 8 = method)** with the same limitations [V]:
  1. receive an audio input representing a percussion performed by a user;
  2. classify it *at a trained neural network* as a particular musical type;
  3. **the network is a convolutional neural network**;
  4. **"a number of inputs within an input layer of the convolutional neural network is equal to a number of recorded sounds corresponding to the audio input"**, at least two, the first being audio representing a **kick** and the second a **snare**.
- Dependent claims add: mapping input sequences to target instrument sequences (2, 9); a dropout layer (3, 10); microphone input (4, 11); envelope detection before classification (5, 12); transforming audio into "images" (6, 13); MFCC feature-extraction layers (7, 14).
- The description's example: the user records a kick, a snare and an "exp", the input layer has 3 inputs; Hilbert envelope + moving average + mean-absolute threshold for segmentation; output can be MIDI to an instrument [V].

**Reading for Auralize [D, not legal advice]:** every claim requires a *CNN* classifier whose *input layer is sized to the number of user-recorded sounds* (kick + snare at least). The obvious low-risk designs fall outside the literal claim language:
- per-user calibration by **k-NN / prototype matching on embeddings or hand-crafted features** (no CNN trained on the user's sounds);
- a generic pretrained embedding model (CED, EfficientAT, etc.) used as a frozen feature extractor plus a non-CNN classifier;
- logistic regression / GBM / SVM on features.

Avoid: training a per-user CNN whose input layer takes one input per recorded reference sound (a siamese-like or multi-input CNN keyed to the user's kick/snare recordings). Have a lawyer look before any commercial release; the patent is US-only.

### WO 2023/172194 A2 → **US 12,437,735 B2**, "Beatboxing transcription" (Lemon Inc. = ByteDance)
Sources: USPTO Official Gazette entry for US 12,437,735 (patentsgazette.uspto.gov, week 40 of 2025) [V]; Google Patents search metadata saved by the last session (family status) [V-secondary]; search result pointing to US 2023/0282188 A1 [V-snippet].
- Inventors: Bochen Li, Rodrigo Castellon, Daiyu Zhang, Jitong Chen. US application 17/688,382 filed 2022-03-07 (= the WO priority date); published as US 2023/0282188 A1; **granted 2025-10-07** with 20 claims [V].
- Family status per Google Patents metadata: WO not active (as expected for a PCT), **US active, CN active** [V-secondary].
- Expected US expiry ≈ 2042-03-07 plus any term adjustment (not shown in the Gazette) [D].
- **Claim 1** (method) [V]: receive audio with beatbox sounds → generate a spectrogram → **generate a beatbox-sound activation map with activation times by processing the spectrogram with a neural network trained on samples that include beatbox sounds** → decode the activation map into a beatbox transcript → output the transcript, which "includes instrumental music matching the beatbox sound activation map".
- A dependent claim (WO claim 14, seen as a search snippet) covers synthesising training samples by reversing or combining beatbox sounds [V-snippet].

**Reading for Auralize [D, not legal advice]:** this claim is broader in spirit than Bace's, because "beatbox → drum transcript → instrumental music" *is* Auralize's Perform-drums feature. Its limiting element is a **neural network trained on beatbox samples that outputs a frame-wise activation map (activation times)** from a spectrogram, i.e. an ADT-style end-to-end detector. Lower-risk designs:
- onsets from **DSP** (HFC / spectral flux / log-RMS), not from a network, then per-hit classification of the segments;
- per-hit classification by k-NN on user calibration examples or on features from a *generic* (not beatbox-trained) embedding model;
- if a learned onset/activation model is ever wanted, have the claims reviewed first.

Both patents are US (and, for ByteDance, CN) rights. Neither affects research or evaluation use, but both should go to a lawyer before a commercial release with Perform-drums.

## 2. Licences of the components the recommendation relies on

Checked 2026-10-05 via the GitHub, Hugging Face and Zenodo APIs (repo-level licence as GitHub detects it; [V] unless noted). "Ship" means usable inside a distributed AGPL-3.0 Auralize build, including commercially.

| Component | Role | Licence | Ship? | Note |
|---|---|---|---|---|
| Strudel / superdough (codeberg uzu/strudel) | engine, code-as-truth | AGPL-3.0-or-later (read in `LICENSE` and package.json, track 5) | Yes | Auralize must be AGPL; strudel.cc example tunes are separately licensed and must not be used to train models without permission (FAQ, track 2 Fork D) |
| Electron | desktop shell, Chromium Web Audio | MIT | Yes | |
| onnxruntime | model inference | MIT | Yes | |
| basic-pitch / basic-pitch-ts | note candidates | Apache-2.0 (code + weights) | Yes | |
| SwiftF0 (lars76/swift-f0) | f0 | MIT code; 135 KB ONNX | Yes, with caveat | partly trained on MDB-stem-synth (CC BY-NC 4.0); whether NC training data restricts weights is unsettled (track 2 §A) |
| torchcrepe | f0 | MIT | Yes, same caveat | |
| PESTO | f0 | LGPL-3.0 | Yes | |
| RMVPE | f0 | official code (Dream-High) Apache-2.0 but **no weights**; the commonly used `lj1995` weights add a "research use only" clause (track 2 §A) | **No** (research only) unless clean weights are trained | most noise-robust in our benchmark |
| FCPE (CNChTu) | f0 | code MIT; paper model CC BY-NC-SA 4.0; bundled `torchfcpe` model has no separate licence | Caution | most accurate on clean vocadito |
| pYIN (c4dm), Tony | f0 + note HMM | GPL-2.0 | Yes (as a reimplementation or GPL-compatible use) | |
| essentia / essentia.js | DSP | AGPL-3.0 | Yes (AGPL app) | |
| Meyda | JS audio features | MIT | Yes | |
| CMA-ES: pycma | prototype optimiser | BSD-3-Clause (LICENSE file; GitHub says NOASSERTION) | Yes | |
| CMA-ES: CyberAgentAILab/cmaes | alt. optimiser | MIT | Yes | a JS port is ~150 lines |
| CED-tiny/mini (mispeech) | embeddings | Apache-2.0 weights; GPL-3.0 training code | Yes | |
| EfficientAT | embeddings | MIT | Yes | |
| LAION-CLAP | text–audio | Apache-2.0 weights, CC0 code | Yes | |
| MERT, MuScriptor, SOME/GAME, ROSVOT, STARS, Sheet Sage, RAVE | various | CC BY-NC(-SA) weights | **No** (research only) | |
| VCSL | instruments | CC0-1.0 | Yes | |
| uzu-drumkit | drums | Unlicense | Yes | |
| webaudiofontdata (felixroos) | GM soundfonts as JS | MIT repo; per-bank provenance varies | Per bank | FluidR3 MIT and GeneralUser GS OK; Aspirin/JCLive/Chaos/SBAWE32 risky (track 3 §B5) |
| webaudiofont (surikov) player | | GPL-3.0 | Yes | |
| tidal-drum-machines, Dirt-Samples, dough-samples | default sample banks | **no licence detected** | **Unclear** | Strudel's README defers to dough-samples for licensing; treat as "use from CDN at the user's choice", don't redistribute (track 3 §B5) |
| Beatrice (beatbox app) | reference | MIT | Yes | |

### Datasets

| Dataset | Licence | Use |
|---|---|---|
| AVP (Zenodo 3250230) | CC BY 4.0 | train + eval, attribution |
| beatboxset1 | CC BY-SA 3.0 | eval (share-alike if redistributed) |
| LVT | no licence | eval only, ask the author |
| vocadito (Zenodo 5578807) | CC BY 4.0 | train + eval |
| HumTrans (HF dadinghh2/HumTrans) | CC BY-NC 4.0 | eval only |
| Molina 2014, MIR-QBSH, MIR-ST500 | see track 2 §3 | mostly eval only |

## 3. Key measured claims re-checked this session

| Claim (handoff / session 1) | Status |
|---|---|
| "Per-user beatbox classifiers: 0.90 vs 0.73 for a generic model (Delgado, SMC 2022)" | **Confirmed with nuance**: Table 3 gives .899 (best user-based k-NN on syllable-level embeddings) vs .725 (user-agnostic HMM ASR model). Different model families, so not a controlled ablation (track 1). |
| "Nothing turns mic input into Strudel" | **False** (track 6): ≥8 small 2026 repos do hum → `note()`. Still nothing for beatbox → Strudel drums, timbre Replicate, or idiomatic pattern code. |
| Bace patent "active to 2042" | **Confirmed**: filed 2022-01-18, +86 days PTA → ≈ 2042-04-14 (§1). |
| ByteDance WO2023172194 "beatbox transcription" | **Now a granted US patent**, US 12,437,735 B2 (2025-10-07); CN family active (§1). |
| supradough renders 1.2 s in 8–26 ms (track 4) | Not re-run; superseded by measurements on superdough itself (track 5): 1 s saw candidate 5.7 ms in-page, ~15 ms round trip. |
| Headless superdough rendering is deterministic | **Only after a fix**: `ended` callbacks during offline rendering made `vowel` renders non-deterministic (26–39 dB SNR); fixed in the renderer (track 5 §4.5). |
| Batching candidates into one context is slow (quadratic) | **Confirmed** and generalised: a dense 61 s pattern took 56 s in one context, 4.4 s chunked (track 5 §4.7). |

## Session 3 additions (2026-10-05)

| item | source | licence | use |
|---|---|---|---|
| VocalSketch v1.1.2 (Zenodo 1251982; 4.6 GB) | Cartwright & Pardo, Interactive Audio Lab | Zenodo lists "other-open"; the README has no licence text (it says the referent sounds are redistributable except the "everyday" set) | **evaluation only** until a licence text is found: Step C instrument-matching benchmark on the acoustic-instrument imitations |
| GM soundfont data used by Strudel (`webaudiofontdata`), vendored to `/mnt/data/Auralize/soundfonts` | felixroos/webaudiofontdata, converted from SF2 | only the **FluidR3_GM** (MIT) and **GeneralUser GS** (permissive custom licence) variants are used; JCLive/Aspirin/Chaos variants are skipped (provenance unclear) | Step C preset renders, 122 of Strudel's 125 `gm_*` instruments |
| llama.cpp b11413 (CPU build) | ggml-org/llama.cpp | MIT | D15 hint-parsing evaluation |
| Qwen3-1.7B (Q8_0), Qwen3-4B (Q4_K_M) | Qwen/Qwen3-*-GGUF | Apache-2.0 (HF model card) | D15 candidates |
| Phi-4-mini-instruct (Q4_K_M) | unsloth/Phi-4-mini-instruct-GGUF | MIT | D15 candidate |
| SmolLM3-3B (Q4_K_M) | ggml-org/SmolLM3-3B-GGUF | Apache-2.0 | D15 candidate |
| Granite-3.3-2B-instruct (Q4_K_M) | ibm-granite/granite-3.3-2b-instruct-GGUF | Apache-2.0 | D15 candidate |

Strudel's own `gm.mjs` has a typo for `gm_electric_bass_finger` (`0330_FluidR3_GM_sf2_fible`), so that entry cannot load in Strudel either; Auralize uses the GeneralUser GS variant (`n(3)`).

## Session 3 part 2 additions (2026-10-05)

| item | source | licence | use |
|---|---|---|---|
| SOME (Singing-Oriented MIDI Extractor), checkpoint `0119_continuous256_5spk` (release v1.0.0-baseline) | github.com/openvpi/SOME | code **MIT**; weights trained on singing corpora with non-commercial terms (already listed above as "CC BY-NC(-SA) weights") | **research Lab only** (L11): note boundaries for the Melody tab's transcriber A and the Replicate line pipeline; a shipped product needs a replacement (DECISIONS D16) |
| swift-f0 0.3.0 (pip) | lars76/swift-f0 | MIT | tested as a pitch tracker for notes (no gain over pYIN at the note level) |
| remotezip (pip) | | MIT | range-read 150 extra HumTrans test clips from the HF zip (no full 14.7 GB download) |
| HumTrans held-out set (150 test clips, `datasets/humtrans/heldout`) | HF dadinghh2/HumTrans | CC BY-NC 4.0 | evaluation only |
| Molina 2014 / ATIC singing DB (38 recordings + ground truth + 3 published systems' transcriptions) | ATIC group, Univ. Málaga | evaluation framework GPL-3.0; the dataset README points to "conditions of use" (research) | evaluation only |
| AVP-trained drum classifier `apps/lab/drums_model.json` (logistic regression on hand features) | trained here on AVP (Zenodo 3250230) | AVP CC BY 4.0, so commercial use is allowed **with attribution** (credit Delgado et al.) | shipped-able |

