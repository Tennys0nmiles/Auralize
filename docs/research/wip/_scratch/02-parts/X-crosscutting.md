# Cross-cutting: recording front-end, runtimes, metrics and calibration evidence (parent agent)

Tags: **[V]** = checked this session against the cited source. **[V-snippet]** = seen only in a search-result summary of the cited page; the page body was not fetched. **[R]** = recalled, unverified. **[D]** = derived or computed here.

## X.1 Recording front-end facts that matter for transcription

- **Turn browser voice processing off for analysis takes.** getUserMedia exposes `echoCancellation`, `autoGainControl` and `noiseSuppression` as boolean constraints [V][X7]. Chrome historically enables all three by default. A 2017 article, updated in 2026, also notes Chrome long ignored the AGC/NS constraints unless echoCancellation was off [V-secondary][X8].
  - AGC rescales loudness, which corrupts velocity-from-loudness. NS and AEC smear onsets and breathy hums.
  - Request `{echoCancellation:false, noiseSuppression:false, autoGainControl:false}` and confirm with `track.getSettings()`.
- **Browser AEC will not reliably cancel our own Strudel playback.** Chromium's echo canceller is built for voice calls. Reports say only the browser's official playback paths act as its reference, not arbitrary Web Audio graphs [V-snippet][X9b]. One Electron 37 report says `echoCancellation:true` "does nothing in Electron but works in Chrome"; it was closed as not planned [V][X9].
  - Practical rule: in Perform-mode takes, **click and backing go to headphones**.
  - When the user is on laptop speakers, keep the click quiet and treat known click times as "do not trust" windows for onset detection. Optionally subtract the known click waveform, since we have the exact reference signal [D].
- **Latency.** `AudioContext.outputLatency` estimates output-device latency and is Baseline 2025 [V][X5]. `MediaTrackSettings.latency` (input) has "limited availability" [V][X6]. Input latency is therefore not reliably observable, and Bluetooth output adds a large, device-specific delay [R].
  - Recommended approach [D]: capture raw PCM in an AudioWorklet, whose `currentFrame`/`currentTime` share the AudioContext clock with the scheduled click [V][X29]. Do not use MediaRecorder.
  - Then measure a single **total offset** with a 2-bar "say *ta* on each click" calibration. That one number absorbs output latency, input latency and the user's own anticipation.
- **Humans anticipate the click.** In tapping studies the negative mean asynchrony is "typically by tens of milliseconds" [V-snippet][X11].
- **The beat aligns with the vowel, not the consonant.** Accompanists most commonly synchronized with singers' **vowel onsets**, with expressive lead and lag that varied by song and tempo [V-snippet][X10]. For "da da da" input, the grid-relevant time is therefore the vowel or voicing onset, not the consonant burst. Detect both, and quantize the vowel onset after subtracting the calibrated offset [D].
- **Bluetooth headset mics are narrowband.** When the mic is open, classic HFP uses CVSD at 8 kHz [V-snippet][X30a], mSBC at 16 kHz, or LC3-SWB at 32 kHz (HFP 1.9) [V][X30].
  - At 8 kHz the Nyquist limit is 4 kHz, below many whistles.
  - Human whistles are "typically single frequency dominated" with fundamentals "typically located in the range of 500-5000 Hz" [V][X25]. An MRI study observed tones of about 500 Hz to about 2.5 kHz [V-snippet][X26].
  - Recommendation: wired or USB mics, or the laptop mic, for whistling. Detect and warn when `getSettings().sampleRate` ≤ 16 kHz [D].
- **Singing on a syllable helps amateurs.** 39 occasional singers had fewer pitch-interval and contour errors when singing familiar melodies on /la/ than with lyrics [V-snippet][X22]. This independently supports the vendors' "da-de-dum" coaching (Section 7).

## X.2 Inference and DSP runtimes (licences verified via GitHub/npm APIs, 2026-10-05)

| runtime / library | licence | latest | notes |
|---|---|---|---|
| ONNX Runtime (`onnxruntime-node`, `onnxruntime-web`) | MIT [V][X13] | 1.30.0 (npm), GitHub release v1.30.0 2026-09-10 [V] | Web EPs: wasm (CPU default), webgpu, webnn, webgl. WASM multithreading needs `crossOriginIsolated` [V][X12]. In Electron, `onnxruntime-node` (native CPU) avoids the COOP/COEP issue [D]. |
| TensorFlow.js `@tensorflow/tfjs` | Apache-2.0 [V][X14] | 4.22.0; repo last push 2026-06-23 | Needed only for basic-pitch-ts or ml5-CREPE-style TFJS models. |
| essentia.js | AGPL-3.0 [V][X15] | npm 0.1.3; repo last push 2025-12-10 | WASM build. Includes **PitchYinProbabilistic** (pYIN), PitchYinProbabilitiesHMM, PitchMelodia, **PitchContourSegmentation** (notes), **SuperFlux** onsets, OnsetDetection, **Key/KeyExtractor**, **TuningFrequency**, **Vibrato** and Loudness [V][X15b]. This is enough for a full DSP baseline in JS. |
| Essentia `PitchContourSegmentation` | (Essentia AGPL-3.0) | — | Pitch contour → notes (onset, duration, MIDI pitch). Defaults: minDuration 0.1 s, pitchDistanceThreshold 60 cents, rmsThreshold z = −2, tuningFrequency 440. Based on McNab et al. 1996 [V][X16]. |
| Essentia `Vibrato` | (AGPL-3.0) | — | Detects vibrato in an f0 contour. Defaults: 4–8 Hz, 50–250 cents extent. Ref. Salamon & Gómez 2012 [V][X17]. |
| Essentia `Key` | (AGPL-3.0) | — | Profiles: diatonic, krumhansl, temperley, shaath, tonictriad, noland, edmm, edma, bgate, braw (+ weichai, temperley2005). Outputs key, scale, strength [V][X18]. HPCP-based, so for symbolic notes use our own profile correlation (Section 5). |
| music21 | BSD-3-Clause [V][X31] | last push 2026-10-02 | Python key analysis (Krumhansl/Aarden/etc.), for prototyping and evaluation. |
| tonal (tonal.js) | MIT (npm 6.5.0) [V][X31] | last push 2026-09-29 | Scale, key and interval helpers in JS. |
| RNNoise (xiph) | BSD-3-Clause [V][X19] | last push 2025-02-22 | WASM ports: jitsi/rnnoise-wasm and shiguredo/rnnoise-wasm (Apache-2.0) [V]. Speech-tuned, so it may attenuate hums and whistles; evaluate before enabling [R]. |
| DeepFilterNet | code dual MIT / Apache-2.0 (README) [V][X20] | last push 2024-10-17 | ONNX models exist [R]. Speech-tuned, same caveat. |
| Silero VAD | MIT [V][X21] | last push 2026-09-29 | Speech VAD, not trained for humming or whistling [R]. Prefer pYIN voicing probability plus energy. |

## X.3 Metrics, verified definitions

- **mir_eval.melody** (frame-level) [V][X2]:
  - **RPA**: fraction of reference-voiced frames whose estimate is within `cent_tolerance`, default **50 cents**.
  - **RCA**: the same, but ignoring octave errors.
  - **VR / VFA**: voicing recall and false alarm.
  - **OA**: overall frame accuracy including unvoiced frames.
  - Continuous voicing is supported as a reward, and estimates are resampled to the reference timebase.
- **mir_eval.transcription** (note-level) [V][X1]:
  - A note is correct if its onset is within **±50 ms** and its pitch within **±50 cents**, using optimal bipartite matching.
  - "With offsets" (COnPOff-style) also requires the offset within **max(50 ms, 20% of reference duration)**.
  - Onset-only and offset-only variants exist, plus the average overlap ratio.
  - Defaults: `onset_tolerance=0.05`, `pitch_tolerance=50.0`, `offset_ratio=0.2`, `offset_min_tolerance=0.05`.
  - Molina's COn / COnP / COnPOff correspond to onset-only, onset+pitch and onset+pitch+offset matching (Section 2).
- **mir_eval.transcription_velocity** [V][X3]: after matching on onset, pitch and offset, velocities are rescaled to [0, 1] by a fitted global linear map. A note is velocity-correct if within **0.1**, following Onsets & Frames (Hawthorne et al., ISMIR 2018).
- **MV2H** (McLeod & Steedman, ISMIR 2018), **MIT**, Java, last push 2026-07-14 [V][X4]:
  - A joint score for **multi-pitch, voice, meter, note value and harmony**, which suits evaluating *quantized* output.
  - Accepts MIDI or MusicXML via converters.
  - Supports **non-time-aligned** transcriptions with `-a`, using DTW alignment.

## X.4 Grid-snapping arithmetic (derived)

Assume Gaussian onset jitter σ after the constant offset is removed. Naive nearest-grid snapping puts a note in the wrong slot with probability P = 2·(1 − Φ(Δ/2σ)), where Δ is the grid spacing [D]:

| tempo | grid | Δ (ms) | σ = 15 ms | σ = 25 ms | σ = 40 ms | σ = 60 ms |
|---|---|---|---|---|---|---|
| 100 | 1/8 | 300 | 0.0% | 0.0% | 0.0% | 1.2% |
| 100 | 1/16 | 150 | 0.0% | 0.3% | 6.1% | 21.1% |
| 100 | 1/16T | 100 | 0.1% | 4.6% | 21.1% | 40.5% |
| 120 | 1/8 | 250 | 0.0% | 0.0% | 0.2% | 3.7% |
| 120 | 1/8T | 166.7 | 0.0% | 0.1% | 3.7% | 16.5% |
| 120 | 1/16 | 125 | 0.0% | 1.2% | 11.8% | 29.8% |
| 120 | 1/16T | 83.3 | 0.5% | 9.6% | 29.8% | 48.7% |
| 140 | 1/16 | 107.1 | 0.0% | 3.2% | 18.0% | 37.2% |

How to read it:
- With offset compensation, an 1/8 grid is nearly error-free even for sloppy timing.
- 1/16 is fine only for steady singers (σ ≤ 25 ms).
- The union of straight 1/16 and 1/8-triplet positions has a minimum spacing of 1/12 beat (41.7 ms at 120 BPM). Choosing between straight and triplet readings therefore cannot be done by snapping alone. It needs a metrical or rhythm prior (an HMM/DP with position and complexity penalties) and a per-bar or per-phrase grid decision (Section 4) [D].
- σ itself should come from calibration (the spread of the "ta" taps) and from the user's corrections.

## X.5 Evidence on per-user adaptation (QBH literature)

- **Singer error models.** Meek & Birmingham (JAIR 2004) model sung-query errors with an HMM variant covering "cumulative and non-cumulative local errors, transposition, tempo and tempo changes, insertions, deletions and modulation" [V][X23]. Amateurs pick their own key and tempo, and make local interval errors.
- **Adaptation from ten queries.** Little, Raffensperger & Pardo (ISMIR 2007) tuned a 4-parameter note segmenter (threshold, plus pitch, harmonicity and amplitude weights) and a singer error model per user from **ten** feedback queries. On 10 singers and a 1001-melody database [V][X24]:
  - general parameters scored MRR 0.235
  - user-specific parameters alone scored 0.228, i.e. **no better**
  - using user-specific parameters only when they beat the general ones on the user's training queries by a margin scored **0.289** (p ≤ 0.024)
- **Lesson** [D]: per-user calibration should be **gated or shrunk toward population defaults**, not applied blindly. A handful of corrected takes is enough to tune a few segmentation and snapping parameters, but not to retrain a model.

## X.6 Noise and reverb material for robustness tests

- **MUSAN** (music, speech and noise): CC BY 4.0, 11 GB [V][X27].
- **DEMAND** (15 environments, 16-channel, 16/48 kHz): CC BY 4.0, about 7.4 GB, Zenodo record 1227121 (2013) [V][X28].
- Both permit mixing for robustness evaluation and training-time augmentation.
- **Symbolic priors.** The Lakh MIDI Dataset is distributed under CC BY 4.0: 176,581 files, 45,129 matched [V][X32]. It could train melodic-interval and metrical-position priors. Caveat: its files were web-collected, so treat provenance cautiously before shipping derived models [R].
- POP909's repository is MIT [V][X31b].

## X.7 References (parent, prefix X)

- [X1] mir_eval.transcription docs. https://mir-eval.readthedocs.io/latest/api/transcription.html
- [X2] mir_eval.melody docs. https://mir-eval.readthedocs.io/latest/api/melody.html
- [X3] mir_eval.transcription_velocity docs. https://mir-eval.readthedocs.io/latest/api/transcription_velocity.html
- [X4] MV2H (MIT; McLeod & Steedman, "Evaluating automatic polyphonic music transcription", ISMIR 2018). https://github.com/apmcleod/MV2H
- [X5] MDN, AudioContext.outputLatency. https://developer.mozilla.org/en-US/docs/Web/API/AudioContext/outputLatency
- [X6] MDN, MediaTrackSettings.latency. https://developer.mozilla.org/en-US/docs/Web/API/MediaTrackSettings/latency
- [X7] MDN, MediaTrackConstraints. https://developer.mozilla.org/en-US/docs/Web/API/MediaTrackConstraints
- [X8] addpipe, "getUserMedia() Audio Constraints" (2017, updated 2026; secondary). https://blog.addpipe.com/getusermedia-audio-constraints/
- [X9] Electron issue #47043, "echoCancellation does nothing in Electron but works in Chrome". https://github.com/electron/electron/issues/47043
- [X9b] Chromium issue 40445233, "Cancel echo from non-WebRTC output streams" (body not retrievable; search snippet). https://issues.chromium.org/issues/40445233
- [X10] Sundberg & Bauer-Huppmann, "When does a sung tone start?", J. Voice 21(3), 2007. https://pubmed.ncbi.nlm.nih.gov/16564674/ ; https://www.sciencedirect.com/science/article/abs/pii/S0892199706000051
- [X11] Repp, "Sensorimotor synchronization: a review of the tapping literature", Psychon. Bull. Rev. 12:969–992, 2005. https://pubmed.ncbi.nlm.nih.gov/16615317/ ; https://link.springer.com/article/10.3758/BF03206433
- [X12] ONNX Runtime Web, env flags and session options. https://onnxruntime.ai/docs/tutorials/web/env-flags-and-session-options.html
- [X13] microsoft/onnxruntime (MIT). https://github.com/microsoft/onnxruntime ; npm onnxruntime-web / onnxruntime-node 1.30.0 (MIT). https://www.npmjs.com/package/onnxruntime-web
- [X14] tensorflow/tfjs (Apache-2.0). https://github.com/tensorflow/tfjs
- [X15] MTG/essentia.js (AGPL-3.0). https://github.com/MTG/essentia.js
- [X15b] essentia.js included algorithms list. https://raw.githubusercontent.com/MTG/essentia.js/master/src/python/included_algos.md
- [X16] Essentia PitchContourSegmentation. https://essentia.upf.edu/reference/std_PitchContourSegmentation.html
- [X17] Essentia Vibrato. https://essentia.upf.edu/reference/std_Vibrato.html
- [X18] Essentia Key. https://essentia.upf.edu/reference/std_Key.html
- [X19] xiph/rnnoise (BSD-3-Clause) https://github.com/xiph/rnnoise ; jitsi/rnnoise-wasm (Apache-2.0) https://github.com/jitsi/rnnoise-wasm ; shiguredo/rnnoise-wasm (Apache-2.0) https://github.com/shiguredo/rnnoise-wasm
- [X20] Rikorose/DeepFilterNet (MIT or Apache-2.0). https://github.com/Rikorose/DeepFilterNet
- [X21] snakers4/silero-vad (MIT). https://github.com/snakers4/silero-vad
- [X22] Berkowska & Dalla Bella, "Reducing linguistic information enhances singing proficiency in occasional singers", Ann. N.Y. Acad. Sci. 1169:108–111, 2009, doi:10.1111/j.1749-6632.2009.04774.x. https://pubmed.ncbi.nlm.nih.gov/19673763/
- [X23] Meek & Birmingham, "A comprehensive trainable error model for sung music queries", JAIR 22:57–91, 2004. https://arxiv.org/abs/1107.0054
- [X24] Little, Raffensperger & Pardo, "A query by humming system that learns from experience", ISMIR 2007. https://interactiveaudiolab.github.io/assets/papers/ISMIR%202007%20v2.pdf
- [X25] Nilsson, Ström Bartůněk, Nordberg & Claesson, "Human Whistle Detection and Frequency Estimation" (BTH, c. 2008). https://www.diva-portal.org/smash/get/diva2:836227/FULLTEXT01.pdf
- [X26] Azola et al., "The physiology of oral whistling: a combined radiographic and MRI analysis", J. Appl. Physiol. 2018. https://journals.physiology.org/doi/full/10.1152/japplphysiol.00902.2016
- [X27] MUSAN, OpenSLR 17 (CC BY 4.0). https://www.openslr.org/17/
- [X28] DEMAND noise database, Zenodo 1227121 (CC BY 4.0). https://zenodo.org/records/1227121
- [X29] MDN, AudioWorkletGlobalScope (currentFrame/currentTime). https://developer.mozilla.org/en-US/docs/Web/API/AudioWorkletGlobalScope
- [X30] Espressif ESP-IDF HFP AG example README (mSBC 7.5 ms/240 B PCM = 16 kHz; LC3-SWB "extends sample rate to 32 kHz"). https://github.com/espressif/esp-idf/blob/master/examples/bluetooth/bluedroid/classic_bt/hfp_ag/README.md
- [X30a] Silicon Labs AN992, HFP/HSP application note (CVSD 8 kHz; search snippet). https://www.silabs.com/documents/public/application-notes/AN992.pdf
- [X31] cuthbertLab/music21 (BSD-3-Clause) https://github.com/cuthbertLab/music21 ; tonal (MIT, npm 6.5.0) https://github.com/tonaljs/tonal
- [X31b] music-x-lab/POP909-Dataset (MIT). https://github.com/music-x-lab/POP909-Dataset
- [X32] Lakh MIDI Dataset (CC BY 4.0). https://colinraffel.com/projects/lmd/
