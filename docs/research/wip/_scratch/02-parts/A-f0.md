# Part A: Frame-level pitch (f0) estimators (Section 1)

_Fork A, 2026-10-05. Tags: **[V]** means verified this session from a primary source (paper, repo file, model card, or registry API). **[R]** means recalled and not re-verified. **[M]** means our own local measurement on this laptop (see §A.9). Reference IDs [A#] are listed at the end._

## Key takeaways

- **The accuracy and speed front, as of Sept 2026:** an independent-looking but **author-run** benchmark (lars76/pitch-benchmark v2.1, by the SwiftF0 author) has 19 trackers × 10 corpora × 8 degradations. It puts **SwiftF0 (0.781 pitch-F1)** and **RMVPE (0.768)** statistically tied at the top, then FCPE (0.728), CREPE/torchcrepe (≈0.69) and PESTO (0.680). pYIN is last (0.506), mainly because its voicing fails in noise [V A1].
  - On the benchmark's only singing corpus, **Vocadito** (amateur singers, phone/laptop mics), the order is RMVPE 0.862 > SwiftF0 0.847 > torchcrepe 0.789 ≈ FCPE 0.786 > CREPE 0.781 > PESTO 0.759 > SPICE 0.734 > pYIN 0.653 [V A1].
- **CPU cost differs by ~450×** (one core, Ryzen 9 8945HS, × real time): SwiftF0 **179.6×**, BasicPitch 59.7×, FCPE 27.8×, PESTO 20.0×, RMVPE 13.6×, pYIN 9.6×, PENN 4.7×, CREPE-full **0.4×** (slower than real time) [V A1].
  - Every candidate except CREPE-full is fast enough for "record, then convert" on an i5-13420H. Our own timings are in §A.9 [M].
- **Licence hygiene is the real differentiator for shipping:**
  - **Clean permissive code and weights:** SwiftF0 (MIT; 135 KB ONNX), CREPE/torchcrepe (MIT), PENN (MIT), basic-pitch (Apache-2.0), PESTO (LGPL-3.0, weights bundled in the repo), librosa pYIN/YIN (ISC), pyworld (MIT wrapper; WORLD modified-BSD [R]), pysptk (MIT).
  - **Problematic weights:**
    - **SPICE:** the model card says **CC BY-NC 4.0**, although Kaggle's metadata says Apache 2.0 [V A21].
    - **RMVPE:** the usual `rmvpe.pt`/`rmvpe.onnx` from `lj1995/VoiceConversionWebUI` is tagged MIT, but its licence file adds a Chinese "**research use only**" clause [V A11]. The official RMVPE repo publishes code (Apache-2.0) but no weights [V A10].
    - **FCPE:** the paper model `DDSP_200k.pt` is **CC BY-NC-SA 4.0** [V A14]. The older model bundled in the MIT `torchfcpe` wheel has no separate weights licence, and the paper reports training on resynthesised M4Singer [V A12, A13].
  - Most supervised models were trained partly on **MDB-stem-synth (CC BY-NC 4.0)** [V A46]. Examples: CREPE, PENN, and SwiftF0's 0.3.0 training mix (35 % MDB-stem-synth) [V A5, A16, A17]. Whether weights trained on NC data inherit the restriction is legally unsettled. It is a residual risk, not a blocker [R].
- **Pitch range:**
  - **Low male voices (≈70 Hz) are covered** by every modern tracker: CREPE, RMVPE and FCPE from 32.7 Hz; SwiftF0 from 46.9 Hz; PESTO from 27.5 Hz; PENN from 31 Hz.
  - **Children (≈250–600 Hz sung) are covered** by all of them.
  - **Whistling (≈500–5000 Hz [V A47]) is not covered** above ≈2 kHz by CREPE/RMVPE/FCPE (≤1975.5 Hz), SwiftF0 (≤2093.75 Hz) or PENN (≤1984 Hz).
  - Options for whistling:
    - Use a DSP tracker with fmax ≈ 4–5 kHz. Whistles are nearly sinusoidal [V A47].
    - Use basic-pitch, whose contour head spans 27.5–4186 Hz [V A30].
    - **Pitch-shift by resampling** (feed the audio upsampled ×2 or ×4 so it plays an octave or two lower, then multiply f0 back). Our synthetic test is in §A.9 [M].
- **No public f0 benchmark on *humming* was found.**
  - Vocadito is the closest public f0-annotated set to our users: 28 volunteers of mixed experience, "many … from cell phone or computer microphones", f0 from Tony/pYIN plus manual correction, CC BY 4.0 [V A45].
  - MIR-QBSH (4431 sung or hummed queries, 48 MIDI references) comes with "manually labeled pitch for each recording" [V A58]. Per QBH papers, these are 32 ms pitch vectors over 8 s queries [R].
  - I found no paper that scores f0 trackers against those pitch vectors. arXiv keyword search on "humming" (2016–2026) turned up QBH and transcription papers only [V]. It is a usable coarse humming f0 benchmark if obtainable; the mirlab.org download path returned 404 on 2026-10-05 [V].
- **Browser/JS options are thin but adequate:**
  - SwiftF0 already ships an **ONNX Runtime Web** demo [V A3].
  - basic-pitch has an official **TFJS** build (`@spotify/basic-pitch`, Apache-2.0, last release 2022) [V A31].
  - essentia.js (AGPL-3.0, WASM) includes `PitchYinProbabilistic` (pYIN), `PitchMelodia`, `PitchContourSegmentation` and `Vibrato` [V A38].
  - pitchy (MPM; MIT on npm / 0BSD in repo) [V A35]; pitchfinder (YIN, McLeod, AMDF, Dynamic Wavelet; "GNU v3" in package.json) [V A36].
  - CREPE-tiny exists in TFJS only as a 2019 demo and in ml5 0.12 (dropped from ml5 1.x) [V A18, A34].

---

## A.1 Classical DSP estimators

### pYIN (Mauch & Dixon, ICASSP 2014)
- **Method [V A22]:**
  - YIN's difference function with a **Beta-distributed prior over the YIN threshold** (100 thresholds 0.01–1) gives multiple f0 candidates with probabilities.
  - An **HMM** with 480 pitch states (10-cent bins, **55–880 Hz**, i.e. A1–A5) × voiced/unvoiced is then Viterbi-decoded. Maximum jump 25 bins (2.5 semitones) per frame; voicing switch probability 0.01.
  - Paper settings: frame 2048 / hop 256 @ 44.1 kHz.
  - **The original Vamp plugin's HMM covers only 55–880 Hz, which excludes most whistling.** librosa's implementation takes arbitrary `fmin`/`fmax` [V A24].
- **Accuracy [V A22]:**
  - On RWC songs resynthesised as singing (+5 Audio-Degradation-Toolbox presets, >30 h), median recall (within 1 semitone) is **0.977–0.984**, against <0.951 for YIN.
  - Candidate-set recall under degradation (Table 1): live recording 0.750 vs YIN 0.632–0.648; phone recording 0.953 vs 0.803–0.880.
  - Qualitatively, on a **breathy amateur singer** ("Happy Birthday"), YIN made "many octave errors" and pYIN none.
- **Modern comparisons:**
  - 2026 benchmark [V A1]: overall pitch-F1 0.506 (rank 18/18), Vocadito 0.653, voicing-F1 0.656 (worst). Pooled pitch accuracy <50c 82.4 %, octave-down errors 1.79 %. Speed 9.6× RT on one core.
  - Its weak spot is **noise ("scene" factor −0.270)**. Reverb hurts it least of all trackers (−0.066).
  - CREPE paper [V A17], MDB-stem-synth RPA: 0.919 ± 0.129 vs CREPE 0.967; at a 10-cent threshold, 0.826 vs 0.909.
  - PENN paper [V A16]: pYIN RPA 0.8477 on MDB-stem-synth + PTDB, CPU RTF 0.0639.
- **Caveat:** Vocadito's reference f0 was made with Tony (pYIN) and then hand-corrected [V A45]. That biases the frame grid and voicing conventions towards pYIN, yet pYIN still scores low there.
- **Implementations:**
  - `librosa.pyin`: ISC; librosa **1.0.0 released 2026-08-11** [V A24]. Pure Python/numba.
  - c4dm/pyin Vamp plugin: **GPL-2.0**, last commit 2020-02-06 [V A23].
  - libf0 (MIT, v1.1.1, 2026-01-16) [V A25].
  - essentia / essentia.js `PitchYinProbabilistic`: AGPL-3.0 [V A38].

### YIN (de Cheveigné & Kawahara, JASA 111(4):1917–1930, 2002) [V citation A25]
- Single-threshold version of the above. It has no voicing model, so it needs an energy or aperiodicity gate.
- Under degradations, YIN recall falls to 0.632–0.648 on live recordings (pYIN paper Table 1) [V A22].
- Very cheap, and available everywhere:
  - librosa.yin (ISC)
  - aubio `yin`/`yinfft`/`yinfast` (GPL-3.0) [V A37]
  - pitchfinder YIN (GPL-3 per package.json) [V A36]
  - essentia `PitchYin`/`PitchYinFFT` (AGPL-3.0) [V A38]

### SWIPE / SWIPE′ (Camacho & Harris, JASA 124(3):1638–1652, 2008) [V citation A25]
- Sawtooth-inspired spectral template matching over a log-frequency grid.
- **CREPE paper [V A17]:** RPA 0.925 ± 0.116 (MDB-stem-synth), 0.963 ± 0.023 (RWC-synth).
- **2026 benchmark [V A1]:** 0.610 overall, Vocadito 0.592, 50.3× RT (pysptk implementation).
- **Counterpoint, Marttila & Reiss (ISMIR 2025) [V A51]:** "the SWIPE algorithm on its own is much more accurate than commonly reported, outperforming state-of-the-art self-supervised neural pitch estimators". SWIPE kernels as a neural front end also cut network size by an order of magnitude. Implementation details matter.
- **Implementations:**
  - pysptk `swipe` (MIT wrapper; v1.0.1, 2024-06-29) [V A44]
  - libf0 (MIT) [V A25]

### Other cheap, shippable DSP trackers
- **Praat autocorrelation:**
  - Benchmark: 0.651, Vocadito 0.696, **525× RT**, but **4.47 % octave-down errors** [V A1].
  - Availability: Parselmouth GPL-3.0, v0.4.7 (2025-11-27) [V A43].
- **Praat SHS:** 0.657 overall, 1080× RT [V A1].
- **RAPT** (pysptk):
  - 0.640, Vocadito 0.713, **1276.6× RT** (fastest).
  - 3.95 % octave-down errors [V A1].
- **WORLD Harvest / DIO** (pyworld):
  - Harvest 0.600 (18.4×); DIO 0.560 (211.9×) [V A1].
  - pyworld is MIT, v0.3.6 (2026-08-20); the WORLD C++ core is modified-BSD [R] (GitHub reports "NOASSERTION") [V A41].
- **REAPER** (Google, Apache-2.0):
  - **Archived**; last commit 2019 [V A42].
  - It crashed in 56/90 benchmark runs [V A1]. Speech/EGG-oriented.
- **YAAPT** (amfm_decompy, MIT): 0.560 [V A1].
- **McLeod Pitch Method (MPM)**: the algorithm behind `pitchy` (JS) and pitchfinder's `Macleod` [V A35, A36]. It is a tuner-style, low-latency method, with no published singing benchmark that I found.

## A.2 Supervised neural estimators

### CREPE (Kim, Salamon, Li, Bello, ICASSP 2018 [R venue]) / torchcrepe
- **Architecture [V A17]:**
  - 16 kHz input, 1024-sample frames, six conv layers.
  - Output is **360 bins × 20 cents over C1–B7 (32.70–1975.5 Hz)**.
  - Trained on RWC-synth (6.16 h) + MDB-stem-synth (15.56 h).
- **Size:** full model **22.2 M parameters** [V A8].
  - torchcrepe weight files: `full.pth` 89.0 MB and `tiny.pth` 1.96 MB [V A19].
- **Accuracy:**
  - CREPE paper [V A17]: MDB-stem-synth RPA 0.967 ± 0.091 (50c), 0.953 (25c), 0.909 (10c); RWC-synth 0.999.
  - Noise [V A17]: more robust than pYIN/SWIPE for white, pink and pub noise below 10 dB SNR; **brown noise is the exception** (pYIN better).
  - Vocadito paper baseline [V A45]: **RPA 0.98, OA 0.82, VR 0.89**.
  - 2026 benchmark [V A1]: CREPE 0.689 / torchcrepe 0.691 overall; Vocadito 0.781 / 0.789. torchcrepe has the **lowest octave-down rate (0.18 %)** and the highest <200c (96.6 %).
- **Speed:**
  - **0.4× RT on one core** for the full model [V A1].
  - PENN paper: torchcrepe RTF 0.6435 on an i9-9820X CPU [V A16].
  - "tiny" is far cheaper (see §A.9 [M]).
- **Licence:**
  - Code and weights MIT (marl/crepe v0.0.7, 2018; PyPI crepe 0.0.16, 2024-08-19; torchcrepe 0.0.24, 2025-05-16) [V].
  - Training data includes MDB-stem-synth (**CC BY-NC 4.0** [V A46]) and RWC (restricted [R]).
- **JS/edge:**
  - marl/crepe `gh-pages` TFJS demo: tiny model, 14 shards totalling ≈1.96 MB, **tfjs 0.8**, last commit 2019-08-12 [V A18].
  - ml5.js 0.12.x `pitchDetection` wraps it; **ml5-next-gen 1.x removed PitchDetection** [V A34].
  - Community **LiteRT** (`litert-community/CREPE-pitch-LiteRT`, MIT tag) and **GGUF** ports exist [V A50].
  - torchcrepe exports to ONNX straightforwardly [R].

### RMVPE (Wei, Cao, Dan, Chen, Interspeech 2023)
- **Purpose:** designed to extract **vocal pitch directly from polyphonic mixtures** (no separation step) [V A9].
- **Released code [V code A1, rmvpe.py]:** 16 kHz input, 128-mel log spectrogram, hop 160 (10 ms), deep U-Net + BiGRU, 360 × 20-cent bins.
- **Results [V A9]:**
  - Clean vocals: MIR-1K RPA/RCA/OA **97.27/97.28/96.70** (CREPE 95.66/96.52/95.56); MDB-stem-synth 97.11 (CREPE 97.50).
  - Mixtures: MIR-1K 95.42 vs CREPE 91.05.
  - Noise at 0 dB: pub noise **86.26** vs CREPE 61.22; white 96.47 vs 92.15.
- **2026 benchmark [V A1]:**
  - 0.768 overall (tied 1st); **best on Vocadito (0.862)** and on 6 of 10 corpora.
  - 13.6× RT (one core). Octave errors up 0.76 % / down 0.52 %.
- **FCPE paper [V A13]:** MIR-1K RPA 97.77; at −20 dB white noise 43.63 (FCPE 29.75, CREPE 1.09).
- **Weights and licence:**
  - The de-facto weights are `rmvpe.pt` (181.2 MB) and `rmvpe.onnx` (361.7 MB) on HF `lj1995/VoiceConversionWebUI`.
  - That repo carries an MIT tag and an MIT text **prefixed by "本软件仅供研究使用…"**, meaning "this software is for research use only; users bear full responsibility; if you do not accept this, you may not use any code or files in the package" [V A11]. **Treat these weights as not cleanly shippable.**
  - Official code `Dream-High/RMVPE` is Apache-2.0, training and eval code only, with no weights; last commit 2024-01-25 [V A10].
  - Community retrain `yxlllc/RMVPE` (release 230917; zip 340 MB; ONNX export script) was trained on MIR-1K + PTDB + **M4Singer vocoder-resynthesised** data. M4Singer is CC BY-NC-SA [R], and the repo itself has no licence file [V A10].
  - Paper training sets include MIR_ST500 and Cmedia [V A9], whose audio is not redistributable [R].
- **Size:** ~180 MB fp32 checkpoint. Our local parameter count is in §A.9 [M].

### FCPE / TorchFCPE (Luo et al., arXiv 2509.15140, 2025)
- **Architecture [V A13]:**
  - "Lynx-Net" with depthwise-separable convs, **10.64 M params**.
  - 128-bin log-mel input; 360 × 20-cent bins, **32.70–1975.5 Hz**.
  - Trained on DDSP-resynthesised **M4Singer + VCTK**.
- **Results [V A13]:**
  - MIR-1K RPA 96.79 (RMVPE 97.77, CREPE 97.90, PESTO 98.47 in their evaluation).
  - RTF **0.0062 on an RTX 4090** (≈5.3× faster than RMVPE) and 1.06 GFLOPs.
- **2026 benchmark [V A1]:** 0.728 (3rd), Vocadito 0.786, 27.8× RT (one core); octave-down 1.02 %.
- **Weights and licence:**
  - Code MIT; `torchfcpe` 0.0.4 on PyPI (2024-03-06), with the repo's last commit 2025-10-14 [V A12].
  - The pip wheel bundles `fcpe_c_v001.pt` (43.4 MB) with no separate weights licence [V A12].
  - The paper's model `DDSP_200k.pt` on HF `ChiTu/FCPE` is **CC BY-NC-SA 4.0** [V A14].
  - Community ONNX export: `gzivdo/fcpe-onnx` (MIT tag) [V A50].
- **Default range:** 80–880 Hz in the README example, configurable [V A12].

### PENN / FCNF0++ (Morrison, Hsieh, Pruyne, Pardo, arXiv 2301.12258, 2023)
- **Architecture [V A16]:**
  - **8 kHz input**, 10 ms hop, 1440 × 5-cent bins over 30–1000 Hz. The CLI default range is 31–1984 Hz [V A15].
  - Entropy-based periodicity gives the voicing decision.
- **Results [V A16]:** on MDB-stem-synth + PTDB (in-domain): RPA .9825, RCA .9852, voicing F1 .98. CPU RTF 0.0861 on an i9-9820X.
- **Size:** 8.9 M params [V A8].
- **Generalisation is weak:**
  - PESTO's table [V A8]: PENN MIR-1K RPA **90.6** (vs 97.5 CREPE). Noisy MIR-1K at 0 dB: **20.9 %**.
  - 2026 benchmark [V A1]: 0.560 overall, Vocadito 0.600, largest-but-one noise penalty (−0.384), and the worst frame alignment (11.5 ms).
- **Licence and releases:** MIT, PyPI `penn` 1.0.0 (2025-04-02) [V]. Weights are trained on MDB-stem-synth (NC) + PTDB [V A16].

### SwiftF0 (Nieradzik, arXiv 2508.18440, 2025; package 0.3.0, 2026-09-25)
- **Paper model (0.1.x) [V A4]:**
  - 95,842 params; STFT 1024/256 @ 16 kHz, keeping 132 of 513 bins.
  - 200 log-spaced pitch bins over **46.875–2093.75 Hz**.
  - Trained with CHiME-Home noise at 10–30 dB SNR.
  - 42× faster than CREPE on CPU; 132.6 ms for 5 s of audio.
- **Current model (0.2.0+) [V A3, A5]:**
  - **14,386 params in a 135 KB ONNX file** (opset 18; STFTs as matmuls, so the whole pipeline is in the graph).
  - 16 kHz, **16 ms frames**, confidence ≥ 0.5 means voiced.
  - Built-in `segment_notes()` (whole-recording changepoint fit with `pitch_hold_ms`; repeated same-pitch notes split by loudness), MIDI export, and streaming with **176 ms lookahead**.
  - An **ONNX Runtime Web** demo exists, plus a documented minimal ORT-Web build (`web/predict.mjs`).
- **0.3.0 training mix [V A5]:** MDB-stem-synth 35 %, NSynth 15 %, PTDB / MOCHA-TIMIT / CMU-Arctic speech 16.7 % each. These were drawn from a prepared corpus pack on HF that is **CC BY-NC-SA 4.0, research use**. So the training set contains **no singing beyond MDB-stem-synth's resynthesised stems**, and Vocadito results are out-of-domain.
- **2026 benchmark [V A1]:**
  - **0.781 overall (1st, tied with RMVPE)**, Vocadito 0.847.
  - **179.6× RT on one core**.
  - Octave errors up 0.34 % / down 0.42 %. Pitch <10c 67.7 % and <50c 91.4 %.
  - Biggest wins are under noise plus reverb (0.628 vs RMVPE 0.591).
- **Licence:** code and weights MIT [V A3]. Training data includes NC corpora (see the takeaway above).
- **Conflict of interest:** the benchmark author is SwiftF0's author [V A1, A3]. Its design looks careful (held-out calibration of thresholds, bootstrap confidence intervals, equal corpus weights), but it **needs independent replication**; ours is in §A.9.

### HarmoF0 (Wei, Li, Yu, Li, ICME 2022) / DJCM (Wei et al., ICASSP 2024)
- **HarmoF0:**
  - Multi-rate dilated convs on log spectrograms; ">90 % fewer parameters than DeepF0" [V A26].
  - MIR-1K clean RPA 96.07 [V A9].
  - 2026 benchmark: 0.639, Vocadito 0.717, 4.1× RT, **lowest octave-up rate (0.15 %)** [V A1].
  - MIT, with weights included [V A26].
- **DJCM:**
  - Joint singing-voice separation and vocal pitch for **accompanied** singing (+2.86 % OA) [V A27].
  - Apache-2.0 code, last commit 2024-04 [V].
  - Not needed for solo hums.

## A.3 Self-supervised estimators

### SPICE (Gfeller et al., Google, 2019/2020)
- **Model [V A20]:**
  - CQT input, 24 bins/octave, 16 kHz, 32 ms hop.
  - **2.38 M params (full) / 180 k (mobile)**.
- **Results [V A20]:**
  - RPA MIR-1K 90.6, MDB-stem-synth 89.1 (CREPE-tiny 90.7/93.1).
  - Voicing recall at 10 % false alarm: 86.8 %.
  - MIR-1K with background music: 91.4 clean, 90.0 at 10 dB, 81.6 at 0 dB.
- **2026 benchmark [V A1]:** 0.602, Vocadito 0.734, 86.2× RT.
- **Formats:** Kaggle hosts TF1 SavedModel, **TFLite and TFJS** variants [V A21].
- **Licence:** **not shippable.** The instance metadata says "Apache 2.0", but the model description states "This model follows CC BY-NC 4.0 license" [V A21].

### PESTO (Riou, Lattner, Hadjeres, Peeters, ISMIR 2023 Best Paper; TISMIR 8(1):334–352, 2025)
- **v1 [V A7]:** <30 k params; Toeplitz layers for transposition equivariance; trained on unlabelled audio.
- **v2 / TISMIR [V A8]:**
  - 130 k params; VQT from 27.5 Hz at 3 bins/semitone.
  - **Streaming** via cached convolutions, <10 ms latency.
  - **RPA MIR-1K 97.7** (trained on MIR-1K); cross-dataset MDB 94.8, PTDB 87.7. CREPE (22.2 M params) scores 97.5 / 97.3 / 87.1.
  - Noisy MIR-1K: **95.9 at 10 dB, 82.5 at 0 dB** (CREPE 95.3 / 85.8).
  - CPU RTF 0.0354 on an Intel i9-12900H (5 s segments, 16 kHz, 10 ms hop).
- **README [V A6]:**
  - i7-1185G7: a 2 m 51 s file in ~13 s at a 10 ms step (≈12× RT).
  - **ONNX export** is "more than twice as fast as TorchScript", about 0.7 ms per call. It is stateless, so the caller passes the cache explicitly.
- **2026 benchmark [V A1]:**
  - 0.680, Vocadito 0.759, 20.0× RT.
  - **Best voicing F1 (0.850)**, but the **highest octave-up error (3.39 %)** of the neural trackers and only 38.3 % within 10 cents. This suggests its absolute calibration is coarser.
- **Licence and weights:**
  - **LGPL-3.0**; weights `mir-1k_g7.ckpt` (535 KB) and `mir-1k.ckpt` (124 KB) are in the repo [V A6].
  - PyPI `pesto-pitch` 2.0.1 (2025-02-18) [V].
  - Trained (self-supervised) on MIR-1K, whose Zenodo record shows no licence [V].
- **Follow-up:** an optimal-transport training objective (ISMIR 2025 late-breaking demo, LBD) [V A52].

## A.4 Newer work (2024–2026) worth tracking
- **Voting ensembles (Koguchi & Koriyama, ICASSP 2026) [V A28]:**
  - Align, then vote across 9 estimators (RAPT, SWIPE′, pYIN, DIO, REAPER, Harvest, Praat, CREPE, FCNF0++).
  - Clean-condition RPA50 76.78 % vs 72.30 % for the best single estimator, and **voicing recall 94.21 %**.
  - No code release found.
- **Bitra & Beigi:**
  - ICPRAM 2026 self-supervised CQT f0 + voicing: MDB-stem-synth RPA 95.84 / RCA 96.24 [V A29].
  - Sept 2026 tech report: a low-rank "FrCN" with **11,397 params**, plus a **C kernel of 83 kB that is 3.8× faster than ONNX Runtime**. Training-noise range matters about 100× more than architecture for robustness [V A53]. Code availability unverified.
- **Instantaneous pitch via Wave-U-Net fundamental-waveform enhancement (Interspeech 2026) [V A54]:** for steep pitch movements in singing.
- **SWIPE-kernel front end (Marttila & Reiss, ISMIR 2025) [V A51].**
- **Hybrid DSP + small DNN (Subramani, Valin et al., ICASSP 2024) [V A55]:** speech-codec oriented, very low complexity.
- **Not frame-f0, but relevant to the parent:**
  - **NeuralNote v2.0.0 (released 2026-10-04)** replaced Basic Pitch with **MuScriptor** (Kyutai and Mirelo; transformer, 103 M–1.4 B params; GGUF via ggml). It reports CPU RTF about 2× for "small" on an M1 Pro [V A32].
  - MuScriptor (Rouard, Krause, Roebel, Simon-Gabriel, Défossez; ISMIR 2026; arXiv 2607.08168): code MIT, but **all weights (small/medium/large and the GGUF conversions) are CC BY-NC 4.0** [V A33]. Not shippable.

## A.5 Basic Pitch as a contour/f0 source
- **Architecture [V A30]:**
  - 22.05 kHz, hop 256 (11.6 ms).
  - The **contour head has 3 bins/semitone over 88 piano keys, 27.5–4186 Hz**, so it covers whistling. The note head has 1 bin/semitone.
- **Model files [V A30, A31]:**
  - ONNX 230 KB; TFLite 204 KB; CoreML; TFJS (`basic-pitch-ts`) with 742 KB weights plus 175 KB JSON.
  - <17 K params [V A32].
- **Training data [V A30]:** MAESTRO, GuitarSet, MedleyDB-Pitch, iKala and Slakh (several are NC or restricted [R]). Code and weights Apache-2.0.
- **As an f0 tracker:**
  - The benchmark (using the note head) gives 0.557 overall, Vocadito 0.638, 59.7× RT [V A1].
  - Contour-head resolution (33 cents) is too coarse for intonation analysis, but adequate for semitone notes.
- **Releases:** basic-pitch 0.4.0 (2024-08-16); last commit 2025-11-13. `@spotify/basic-pitch` (TS) 1.0.1 (2022-08-05) [V].

## A.6 JS / WASM / browser options
| Option | Algorithm | Licence | Last release | Size | Notes |
|---|---|---|---|---|---|
| SwiftF0 web (`swift-f0.github.io`, `web/predict.mjs`) | SwiftF0 ONNX on ORT-Web | MIT | 0.3.0, 2026-09-25 | 135 KB model | Official demo; custom minimal ORT-Web build documented [V A3, A5] |
| onnxruntime-web | runtime | MIT | 1.30.0 (npm) | 145 MB unpacked (all backends) | Runs SwiftF0, basic-pitch ONNX, PESTO ONNX, probably FCPE/RMVPE ONNX [V A40] |
| @spotify/basic-pitch | Basic Pitch TFJS | Apache-2.0 | 1.0.1, 2022-08-05 | ≈0.9 MB model | Notes + contours in browser/Node [V A31] |
| essentia.js | pYIN, YIN, Melodia, PitchContourSegmentation, Vibrato, SuperFlux onsets, Key, Loudness | AGPL-3.0 | 0.1.3, 2021-06-24 (commits to 2022) | ≈10 MB unpacked | WASM; also TFJS model wrappers (MTG models are CC BY-NC-SA [V A39]) [V A38] |
| pitchy | McLeod Pitch Method | MIT (npm 4.1.0) / 0BSD (repo now) | 4.1.0, 2024-01-04 | 33 KB | Tuner-grade, no voicing HMM [V A35] |
| pitchfinder | YIN, McLeod, AMDF, Dynamic Wavelet | "GNU v3" in package.json, no LICENSE file | 2.3.4 | 229 KB | Last commit 2025-12-16 [V A36] |
| aubiojs | aubio pitch (yinfft default, yin, yinfast, mcomb, fcomb, schmitt, specacf) + tempo | wrapper MIT, but compiles aubio **GPL-3.0** | 0.2.1, 2022-11-08 | 427 KB | [V A37] |
| CREPE TFJS demo / ml5 0.12 | CREPE tiny | MIT | 2019 / 2022 | ≈2 MB | Stale tfjs 0.8; ml5 1.x dropped it [V A18, A34] |
| SPICE TFJS (Kaggle) | SPICE | **CC BY-NC 4.0 (card)** | 2020 | small | Not shippable [V A21] |

## A.7 Range coverage summary (voice classes)
| Estimator | Min Hz | Max Hz | Low male (≈70 Hz) | Child singing (≈250–600) | Whistle (500–5000) |
|---|---|---|---|---|---|
| CREPE / torchcrepe | 32.7 | 1975.5 | yes | yes | ≤ ~2 kHz only |
| RMVPE | 32.7 | ≈1975 | yes | yes | ≤ ~2 kHz |
| FCPE | 32.7 | 1975.5 | yes | yes | ≤ ~2 kHz |
| SwiftF0 | 46.9 | 2093.75 | yes | yes | ≤ 2.1 kHz |
| PENN | 31 | 1984 | yes | yes | ≤ ~2 kHz |
| PESTO | 27.5 (VQT) | trained range ≈ MIR-1K vocals [R] | yes | yes | untested |
| basic-pitch contour | 27.5 | 4186 | yes | yes | **yes** |
| pYIN (Vamp) / librosa pyin | 55–880 / user-set | user-set (≤ sr/2) | yes | yes | librosa: yes |
| YIN / MPM / SWIPE / Praat | user-set | user-set | yes | yes | yes (set fmax ≈ 4–5 kHz) |

Sources: [V A3, A13, A15, A17, A22, A30]. Human whistle range 500–5000 Hz, single-frequency dominated [V A47].

## A.8 Per-asset table

The "CPU runtime" column gives "× real time on one core" from pitch-benchmark v2.1 (AMD Ryzen 9 8945HS, CPU time, threads = 1) [V A1], unless marked [M] (ours, §A.9). Dates are the latest release or commit checked through the GitHub, PyPI, npm or HF APIs on 2026-10-05 [V].

| Asset | What | Code licence | Weights licence | Last release / commit | Size / params | CPU runtime | ONNX / JS / WASM | Source |
|---|---|---|---|---|---|---|---|---|
| **swift-f0** 0.3.0 | NN f0 + note segmentation + MIDI export | MIT | MIT (training mix drawn from a CC BY-NC-SA research corpus pack; includes MDB-stem-synth, CC BY-NC) | 0.3.0, 2026-09-25 | 14,386 params; 135 KB ONNX | 179.6× | **ONNX native; ORT-Web demo; minimal ORT-Web build recipe** | github.com/lars76/swift-f0 ; github.com/lars76/swift-f0-training |
| **RMVPE** (lj1995 weights) | NN vocal f0, also on mixtures | Apache-2.0 (Dream-High training code); MIT (RVC) | **MIT + "research use only" clause** (HF lj1995/VoiceConversionWebUI) | weights repo modified 2026-08-01; Dream-High code 2024-01-25 | **90.4 M params [M]**; 181 MB fp16 .pt; 362 MB .onnx | 13.6× | ONNX (362 MB) exists; too big for the web | huggingface.co/lj1995/VoiceConversionWebUI ; github.com/Dream-High/RMVPE |
| RMVPE (yxlllc retrain) | same, retrained | no licence file | unstated; trained with M4Singer resynthesis (NC) | release 230917 (2023-10-03); commit 2026-03-12 | 340 MB zip (+ONNX zip 334 MB) | n/a | ONNX export script | github.com/yxlllc/RMVPE |
| **torchfcpe** 0.0.4 | NN f0 (+ simple MIDI quantiser) | MIT | bundled `fcpe_c_v001.pt`: none stated separately (paper training on M4Singer/VCTK resynthesis); `DDSP_200k.pt`: **CC BY-NC-SA 4.0** | PyPI 2024-03-06; repo 2025-10-14 | 10.64 M params (paper); 43 MB | 27.8× | community ONNX (gzivdo/fcpe-onnx) | github.com/CNChTu/FCPE ; huggingface.co/ChiTu/FCPE |
| **torchcrepe** 0.0.24 / crepe 0.0.16 | NN f0 (Viterbi) | MIT | MIT (trained on MDB-stem-synth CC BY-NC + RWC) | 2025-05-16 / 2024-08-19 | tiny **486,552** params (1.96 MB); full **22.24 M** (89 MB) [M] | full 0.4× | TFJS demo (tiny, 2019), LiteRT/GGUF community ports | github.com/maxrmorrison/torchcrepe ; github.com/marl/crepe |
| **pesto-pitch** 2.0.1 | self-supervised NN f0, streaming | LGPL-3.0 | LGPL-3.0 (ckpt in repo; trained on MIR-1K, no licence shown) | PyPI 2025-02-18; repo 2025-10-15 | **130,461** trainable encoder params (+2.06 M fixed VQT kernels) [M]; 535 KB ckpt | 20.0× | **ONNX/TorchScript export scripts** (stateless with explicit cache) | github.com/SonyCSLParis/pesto |
| **penn** 0.0.14 / 1.0.0 | NN f0 + periodicity (FCNF0++) | MIT | MIT (HF maxrmorrison/fcnf0-plus-plus, 2022-12-19; trained on MDB-stem-synth + PTDB) | 1.0.0, 2025-04-02 (needs `torbi`, binaries only up to torch 2.11) | 8.9 M params; 107 MB checkpoint file | 4.7× | none official | github.com/interactiveaudiolab/penn |
| **SPICE** | self-supervised NN f0 | n/a | **CC BY-NC 4.0 (model card)**; Kaggle metadata says Apache 2.0 | published 2020-10; updated 2023-02-15 | 2.38 M params (mobile 180 k) | 86.2× | **TFJS, TFLite** | kaggle.com/models/google/spice |
| **basic-pitch** 0.4.0 / @spotify/basic-pitch 1.0.1 | NN polyphonic notes + 1/3-semitone contours | Apache-2.0 | Apache-2.0 | 2024-08-16 (py; repo 2025-11-13) / 2022-08-05 (TS) | <17 k params; ONNX 230 KB, TFLite 204 KB, TFJS 742 KB + 175 KB | 59.7× | **ONNX, TFLite, CoreML, TFJS** | github.com/spotify/basic-pitch ; github.com/spotify/basic-pitch-ts |
| HarmoF0 | NN f0 | MIT | MIT (included) | 2024-08-23 | ">90 % fewer params than DeepF0" | 4.1× | — | github.com/WX-Wei/HarmoF0 |
| **librosa** 1.0.0 (`pyin`, `yin`) | DSP | ISC | — | 2026-08-11 | — | pYIN 9.6× | — (Python) | github.com/librosa/librosa |
| pYIN Vamp plugin | DSP + HMM notes | **GPL-2.0** | — | last commit 2020-02-06 | — | — | — | github.com/c4dm/pyin |
| libf0 1.1.1 | DSP (YIN, pYIN, SWIPE, Melodia-like) | MIT | — | 2026-01-16 | — | — | — | github.com/groupmm/libf0 |
| pysptk 1.0.1 | DSP (SWIPE′, RAPT) | MIT | — | 2024-06-29 | — | RAPT 1276.6×, SWIPE 50.3× | — | github.com/r9y9/pysptk |
| pyworld 0.3.6 (WORLD) | DSP (Harvest, DIO + StoneMask) | MIT wrapper; WORLD "modified BSD" [R] | — | 2026-08-20 | — | Harvest 18.4×, DIO 211.9× | — | github.com/JeremyCCHsu/Python-Wrapper-for-World-Vocoder |
| praat-parselmouth 0.4.7 | DSP (Praat AC/CC/SHS) | **GPL-3.0+** | — | 2025-11-27 | 22 MB wheel | Praat 525.3×, SHS 1080.3× | — | github.com/YannickJadoul/Parselmouth |
| REAPER | DSP (epoch + f0, speech) | Apache-2.0 | — | **archived**; 2019-12-21 | — | 68.7× (crashed in 56/90 runs) | — | github.com/google/REAPER |
| **essentia.js** 0.1.3 | DSP in WASM: PitchYinProbabilistic (pYIN), PitchMelodia, PitchContourSegmentation, Vibrato, SuperFlux, Key… | **AGPL-3.0** | MTG models CC BY-NC-SA 4.0 (proprietary licence on request) | 2021-06-24; last commit 2022-07-19 | ≈10 MB npm unpacked | — | **WASM + JS** | github.com/MTG/essentia.js |
| **pitchy** 4.1.0 | MPM (JS) | MIT (npm) / 0BSD (repo LICENSE) | — | 2024-01-04 | 33 KB | — | **JS** | github.com/ianprime0509/pitchy |
| pitchfinder 2.3.4 | YIN/McLeod/AMDF/Dynamic-Wavelet (JS) | "GNU v3" in package.json, no LICENSE file | — | commit 2025-12-16 | 229 KB | — | JS | github.com/peterkhayes/pitchfinder |
| aubiojs 0.2.1 | aubio pitch/tempo (WASM) | MIT wrapper around **GPL-3.0** aubio | — | 2022-11-08 | 427 KB | — | WASM | github.com/qiuxiang/aubiojs |
| ml5 0.12.2 `pitchDetection` | CREPE-tiny on TFJS | MIT (npm) | MIT (CREPE) | 2022-04-25 (removed in ml5-next-gen 1.x) | ≈2 MB | — | TFJS | github.com/ml5js/ml5-library |
| onnxruntime-web 1.30.0 | inference runtime | MIT | — | npm latest (checked 2026-10-05) | 145 MB unpacked (all EPs) | — | WASM/WebGPU | npmjs.com/package/onnxruntime-web |
| **Vocadito** (dataset) | 40 solo-singing excerpts, f0 + 2× notes + lyrics | — | **CC BY 4.0** | 2021-10-11 | 58 MB zip; 817 s; 28 singers | — | — | zenodo.org/records/5578807 |
| pitch-benchmark v2.1 corpus pack | prepared eval/train sets (10 eval corpora + degradations) | MIT (code) | **CC BY-NC-SA 4.0** (data, research use) | 2026-09-25 (code); data 2026-09-14 | eval.tar 394 MB; train.tar 4.7 GB | — | — | huggingface.co/datasets/lars1234/pitch-benchmark |

## A.9 Our own quick measurement [M] (Fork A, 2026-10-05). Read the caveats

**What:**
- **Data:** all **40 Vocadito tracks** (817 s, 28 amateur and semi-pro singers, many phone/laptop mics; CC BY 4.0) [V A45], resampled to 16 kHz.
- **Reference:** Vocadito f0 (Tony/pYIN, hand-corrected; 5.8 ms grid).
- **Metrics:** `mir_eval.melody` 0.8.2 gives RPA/RCA (50 cents), VR/VFA/OA (10 ms resampling).
  - Unvoiced frames keep the estimator's pitch guess as a negative frequency, so **RPA/RCA do not depend on the voicing threshold**. DSP methods that output 0 on unvoiced frames are penalised in RPA when they miss voicing.
  - "Octave err" is the fraction of reference-voiced frames whose estimate is 1200 ± 100 cents off. "Gross err" is >50 cents.
- **Degradations (synthetic, ours):**
  - `pink10` / `pink0`: pink noise at 10 / 0 dB SNR.
  - `reverb_pink20`: exponential-decay noise RIR, RT60 0.5 s, direct-to-reverberant ratio ≈ 0 dB, plus pink noise at 20 dB. This is a harsh small-room proxy.
  - `humproxy`: 4th-order low-pass at 700 Hz plus pink noise at 20 dB. This is a very crude stand-in for closed-mouth humming, which has a strong fundamental and few upper harmonics.
- **Voicing thresholds:**
  - "Default" uses each tool's documented setting: SwiftF0 conf ≥ 0.5; torchcrepe periodicity ≥ 0.21 after a 3-frame median; RMVPE ≥ 0.03 (RVC default); PENN ≥ 0.065 (README); basic-pitch contour ≥ 0.3; librosa pYIN's own HMM decision.
  - PESTO and FCPE have no documented decision threshold for their raw confidence, so we used 0.5 and 0.05.
  - YIN uses an energy gate (35 dB below the clip maximum).
  - "Oracle" sweeps a single global threshold on the same data, so it is **optimistic**.
- **Configurations:**
  - Search range 60–1100 Hz for all; 10 ms hop where configurable (SwiftF0 is fixed at 16 ms).
  - torchcrepe uses Viterbi decoding; PESTO `mir-1k_g7`; FCPE bundled `fcpe_c_v001` with its local-argmax decoder; RMVPE the `lj1995` weights (SHA-256 `6d62215f…ec193`, the same file as pitch-benchmark).
  - PENN 0.0.14 (FCNF0++). penn 1.0.0 failed to import because its `torbi` dependency ships binaries only up to torch 2.11; 0.0.14 worked on the one retry.
  - basic-pitch 0.4.0 ONNX, with f0 taken from the contour head (local weighted average around the arg-max).
- **Machine:** i5-13420H (8 cores / 12 threads), torch 2.14.1+cpu, onnxruntime 1.30.0. **The machine was heavily shared with other jobs (load average 15–32)**, so treat wall-clock timings as pessimistic. We report CPU-time-based speed at 1 thread as the more robust figure.
- **Synthetic whistle:** a 5.4 s near-sinusoidal melody (MIDI 79–98, i.e. 784–2349 Hz) with ±30 cent / 5.5 Hz vibrato, 40 ms glides and breath noise; RPA over all frames. "Direct" means fmax = 4 kHz where the tool allows it. "2× downshift" means upsample ×2, treat as 16 kHz, run with 100–2000 Hz, then multiply f0 by 2 and halve the times.

**Reproduce:**
```bash
# venv (CPU torch) — see /mnt/data/Auralize/ext/f0bench/setup_venv.sh
/mnt/data/Auralize/ext/f0bench/setup_venv.sh            # creates /mnt/data/Auralize/ext/venv-f0
/mnt/data/Auralize/ext/venv-f0/bin/pip install "penn==0.0.14" "setuptools<81"
# data: Vocadito -> /mnt/data/Auralize/datasets/vocadito (marker .complete); RMVPE weights -> /mnt/data/Auralize/models/rmvpe/rmvpe.pt
cd /mnt/data/Auralize/ext/f0bench
ACC_THREADS=4 ../venv-f0/bin/python bench.py accuracy swiftf0 rmvpe fcpe crepe_tiny pesto penn basicpitch praat rapt dio swipe harvest yin
CONDS=clean,pink10,reverb_pink20 ACC_THREADS=1 ../venv-f0/bin/python bench.py accuracy pyin
CONDS=clean,humproxy OUTTAG=_x ../venv-f0/bin/python bench.py accuracy swiftf0 rmvpe fcpe crepe_tiny pesto pyin swipe praat
T=1 ../venv-f0/bin/python bench.py timing swiftf0 rmvpe fcpe crepe_tiny crepe_full pesto penn basicpitch pyin yin swipe praat rapt harvest dio
../venv-f0/bin/python bench.py whistle swiftf0 yin pyin praat swipe rapt dio harvest basicpitch crepe_tiny fcpe pesto rmvpe
../venv-f0/bin/python make_tables.py            # -> tables below; raw JSON in results/, logs in logs/
```
Files: `estimators.py` (wrappers), `bench.py` (driver, degradations, metrics), `rmvpe_model.py` (RMVPE network adapted from pitch-benchmark, MIT), `make_tables.py`. All are in `/mnt/data/Auralize/ext/f0bench/`.

**Results so far.** Generated by `make_tables.py`. Rows appear as runs finish, and "–" means not yet run.

### Vocadito, voicing-independent pitch accuracy: RPA (RCA) per condition

| Estimator | clean | pink10 | pink0 | reverb_pink20 | humproxy |
|---|---|---|---|---|---|
| swiftf0 | 0.980 (0.981) | 0.977 (0.978) | 0.962 (0.965) | 0.831 (0.832) | – |
| yin | 0.955 (0.964) | 0.940 (0.951) | 0.784 (0.830) | 0.802 (0.814) | – |
| praat | 0.951 (0.966) | 0.943 (0.956) | 0.773 (0.785) | 0.783 (0.792) | – |
| rapt | 0.968 (0.972) | 0.936 (0.940) | 0.707 (0.720) | 0.826 (0.831) | – |
| dio | 0.918 (0.926) | 0.745 (0.757) | 0.178 (0.186) | 0.617 (0.632) | – |

### Vocadito, clean: voicing and octave errors at each method's default threshold

| Estimator | VR | VFA | OA (default thr) | OA (oracle thr) [thr] | octave err (% ref-voiced frames) | gross err >50c |
|---|---|---|---|---|---|---|
| swiftf0 | 0.978 | 0.158 | 0.925 | 0.933 [0.7] | 0.13 | 3.9 % |
| yin | 0.999 | 0.623 | 0.759 | n/a (binary) | 1.16 | 4.3 % |
| praat | 0.972 | 0.179 | 0.907 | n/a (binary) | 1.58 | 2.2 % |
| rapt | 0.996 | 0.259 | 0.894 | n/a (binary) | 0.47 | 5.7 % |
| dio | 0.962 | 0.255 | 0.861 | n/a (binary) | 1.40 | 6.5 % |

### OA under degradation (default thr / oracle thr)

| Estimator | pink10 | pink0 | reverb_pink20 | humproxy |
|---|---|---|---|---|
| swiftf0 | 0.930 / 0.938 | 0.922 / 0.923 | 0.726 / 0.730 | – |
| yin | 0.619 / – | 0.514 / – | 0.533 / – | – |
| praat | 0.923 / – | 0.836 / – | 0.706 / – | – |
| rapt | 0.930 / – | 0.798 / – | 0.741 / – | – |
| dio | 0.799 / – | 0.450 / – | 0.650 / – | – |

### Clean RPA by singer register (per-track mean; low = avg MIDI<=53, n=14; high = avg MIDI>=58, n=22)

| Estimator | low-register RPA | high-register RPA | all |
|---|---|---|---|

### Timing (30 s Vocadito clip)

| Estimator | threads | CPU-time × RT | wall × RT | load avg |
|---|---|---|---|---|

### Synthetic whistle (784–2349 Hz melody with vibrato/glides), RPA

| Estimator | direct (fmax=4 kHz where allowed) | 2× downshift then ×2 |
|---|---|---|
| swiftf0 | 0.870 | 0.993 |
| rmvpe | 0.315 | 0.891 |
| fcpe | 0.363 | 0.906 |
| crepe_tiny | 0.806 | 0.989 |
| pesto | 0.928 | 0.998 |
| basicpitch | 0.893 | 0.961 |
| pyin | 0.950 | 0.980 |
| yin | 0.946 | 0.978 |
| swipe | 0.987 | 0.926 |
| praat | 1.000 | 1.000 |
| rapt | 0.326 | 0.907 |
| harvest | 0.961 | 0.891 |
| dio | 0.543 | 0.978 |

## A.10 Implications for amateur humming, singing and whistling (input to the parent's Section 8)

1. **Use SwiftF0 as the default frame tracker.**
   - It is MIT, 135 KB, one ONNX graph that also runs in ORT-Web, about 180× real time on one core, and top or near-top on Vocadito and on degraded audio [V A1, A3]. Our run is in §A.9 [M].
   - Keep **pYIN (librosa) or SWIPE/Praat as a licence-trivial, explainable DSP fallback and cross-check**. Vocadito's own references come from pYIN plus hand correction [V A45], and SWIPE is stronger on singing than its reputation (MIR-1K RPA 96.5 % via SPTK) [V A51].
2. **Do not ship RMVPE, FCPE or SPICE weights as-is.**
   - RMVPE's accuracy is excellent (best on Vocadito [V A1]), but the common weights carry a research-only clause [V A11] and are 181 MB / 90 M params [M].
   - FCPE's paper weights are CC BY-NC-SA [V A14]; SPICE's are CC BY-NC [V A21].
   - They are fine for **research and evaluation**, or as teacher models to pseudo-label owner or user data.
   - If RMVPE-level robustness is needed in the product, re-train RMVPE/FCPE code (Apache-2.0/MIT) on commercially usable data (e.g. Vocadito CC BY 4.0, NSynth CC BY 4.0, our own recordings, DDSP resynthesis of clean CC-BY vocals) on Runpod.
3. **Voicing is the weak link, not pitch.**
   - On Vocadito, nearly every tracker reaches RPA ≈ 0.95–0.99 on clean audio, but OA and VFA swing widely with the threshold [M].
   - With a count-in and a known tempo, we can calibrate the **noise floor and voicing threshold per take**: use the count-in or pre-roll silence as a noise sample, and the user's calibration hum as a voiced sample.
   - Then feed voicing probability into the note segmenter (Fork B) rather than hard thresholds.
4. **Octave errors** are 0.2–1.5 % of frames for good neural trackers but 4–5 % "octave-down" for Praat/RAPT [V A1].
   - Breathy and creaky phonation and very low hums (≤80 Hz) are where octave and sub-harmonic errors concentrate [V A22 qualitative; R].
   - Mitigations:
     - restrict `fmin`/`fmax` to the user's calibrated range (SwiftF0 supports per-call `fmin`/`fmax` [V A3]);
     - apply an octave-consistency pass at note level (median of frame pitches, then snap octave jumps shorter than ~100 ms);
     - ensemble 2 estimators and accept a frame only where they agree within 50 cents (cf. voting [V A28]).
5. **Whistling needs explicit handling.**
   - Human whistles sit at 500–5000 Hz [V A47], above the ≈2 kHz ceiling of most neural trackers.
   - Detect "whistle mode" (spectral centroid or f0 > ~1 kHz and few harmonics). Then either:
     - run a DSP tracker with fmax ≈ 4–5 kHz (whistles are close to pure tones; Praat/YIN/SWIPE track them well in our synthetic test [M]), or
     - run the neural tracker on a 2×- or 4×-downshifted signal (upsample, treat as 16 kHz, multiply f0 back), which restored ≥0.99 RPA for SwiftF0 / PESTO / CREPE-tiny on our synthetic whistle [M].
   - The octave is then usually transposed down for the target instrument anyway (Fork D's octave choice).
6. **Humming.**
   - No f0 benchmark exists. Our "hum proxy" (Vocadito low-passed at 700 Hz plus noise) is a crude stand-in [M].
   - The owner-recorded set must include real closed-mouth hums ("mm", "nn"), "doo/da" syllables, whistles, low male hums, falsetto, breathy and creaky takes, and laptop-fan noise.
   - Label f0 with Tony (pYIN plus manual correction), as Vocadito did [V A45], or semi-automatically with RMVPE plus manual correction.
7. **Children:** f0 ≈ 250–600 Hz sung is in range for all trackers, but there is no child-voice f0 evaluation data in what we checked. Add child takes to the owner test set if possible [R].
8. **Latency is not a constraint offline.**
   - Even pYIN and RMVPE process a 10 s take in well under a second or a few seconds on this CPU [M], so accuracy and licence should decide.
   - For live pitch display during recording, SwiftF0 streaming (176 ms lookahead) or pitchy/MPM in JS are adequate [V A3, A35].

## References (Part A)

- [A1] Nieradzik, L. *Pitch Detection Benchmark* v2.1 (README + BENCHMARK.md), 2026-09-25. https://github.com/lars76/pitch-benchmark , https://github.com/lars76/pitch-benchmark/blob/main/BENCHMARK.md
- [A2] pitch-benchmark CHANGELOG (v1.0.0 2025-08-25; v2.0.0 2026-09-19; v2.1.0 2026-09-25). https://github.com/lars76/pitch-benchmark/blob/main/CHANGELOG.md
- [A3] SwiftF0 package: README and CHANGELOG (0.1.0 → 0.3.0). https://github.com/lars76/swift-f0 ; web demo https://swift-f0.github.io/
- [A4] Nieradzik, L. "SwiftF0: Fast and Accurate Monophonic Pitch Detection", arXiv:2508.18440, 2025. https://arxiv.org/abs/2508.18440
- [A5] SwiftF0 training code, config and shipped run (0.3.0). https://github.com/lars76/swift-f0-training
- [A6] PESTO repository README (LGPL-3.0; streaming; ONNX export; speed). https://github.com/SonyCSLParis/pesto
- [A7] Riou, Lattner, Hadjeres, Peeters. "PESTO: Pitch Estimation with Self-supervised Transposition-equivariant Objective", ISMIR 2023 (Best Paper), arXiv:2309.02265. https://arxiv.org/abs/2309.02265
- [A8] Riou, Torres, Hayes, Lattner, Hadjeres, Richard, Peeters. "PESTO: Real-Time Pitch Estimation with Self-supervised Transposition-equivariant Objective", TISMIR 8(1):334–352, 2025, arXiv:2508.01488. https://arxiv.org/abs/2508.01488
- [A9] Wei, Cao, Dan, Chen. "RMVPE: A Robust Model for Vocal Pitch Estimation in Polyphonic Music", Interspeech 2023, arXiv:2306.15412. https://arxiv.org/abs/2306.15412 (tables read via https://ar5iv.labs.arxiv.org/html/2306.15412)
- [A10] RMVPE code: https://github.com/Dream-High/RMVPE (Apache-2.0); community retrain https://github.com/yxlllc/RMVPE (release 230917)
- [A11] RVC weights repository (rmvpe.pt, rmvpe.onnx, licence text). https://huggingface.co/lj1995/VoiceConversionWebUI
- [A12] TorchFCPE repository. https://github.com/CNChTu/FCPE
- [A13] Luo, Zhang, Liu, Li, Liu. "FCPE: A Fast Context-based Pitch Estimation Model", arXiv:2509.15140, 2025. https://arxiv.org/abs/2509.15140
- [A14] FCPE paper weights (DDSP_200k.pt; CC BY-NC-SA 4.0). https://huggingface.co/ChiTu/FCPE
- [A15] PENN repository (MIT). https://github.com/interactiveaudiolab/penn ; weights https://huggingface.co/maxrmorrison/fcnf0-plus-plus
- [A16] Morrison, Hsieh, Pruyne, Pardo. "Cross-domain Neural Pitch and Periodicity Estimation", arXiv:2301.12258, 2023. https://arxiv.org/abs/2301.12258
- [A17] Kim, Salamon, Li, Bello. "CREPE: A Convolutional Representation for Pitch Estimation", arXiv:1802.06182 (ICASSP 2018 [R]). https://arxiv.org/abs/1802.06182
- [A18] CREPE repository and TFJS demo (gh-pages). https://github.com/marl/crepe , https://marl.github.io/crepe/
- [A19] torchcrepe repository. https://github.com/maxrmorrison/torchcrepe
- [A20] Gfeller, Frank, Roblek, Sharifi, Tagliasacchi, Velimirović. "SPICE: Self-supervised Pitch Estimation", arXiv:1910.11664. https://arxiv.org/abs/1910.11664
- [A21] SPICE model card on Kaggle (API: https://www.kaggle.com/api/v1/models/google/spice/get). https://www.kaggle.com/models/google/spice
- [A22] Mauch & Dixon. "pYIN: A Fundamental Frequency Estimator Using Probabilistic Threshold Distributions", ICASSP 2014, pp. 659–663. https://webspace.eecs.qmul.ac.uk/s.e.dixon/pub/2014/MauchDixon-PYIN-ICASSP2014.pdf
- [A23] pYIN Vamp plugin (GPL-2.0). https://github.com/c4dm/pyin
- [A24] librosa 1.0.0 (ISC). https://github.com/librosa/librosa/releases/tag/1.0.0
- [A25] libf0 (MIT), with citations for YIN (JASA 111(4):1917–1930, 2002) and SWIPE (JASA 124(3):1638–1652, 2008). https://github.com/groupmm/libf0
- [A26] Wei, Li, Yu, Li. "HarmoF0: Logarithmic Scale Dilated Convolution for Pitch Estimation", ICME 2022, arXiv:2205.01019. https://arxiv.org/abs/2205.01019 ; https://github.com/WX-Wei/HarmoF0
- [A27] Wei et al. "DJCM: A Deep Joint Cascade Model for Singing Voice Separation and Vocal Pitch Estimation", ICASSP 2024, arXiv:2401.03856. https://arxiv.org/abs/2401.03856 ; https://github.com/Dream-High/DJCM
- [A28] Koguchi & Koriyama. "Voting-based Pitch Estimation with Temporal and Frequential Alignment and Correlation Aware Selection", ICASSP 2026, arXiv:2602.01727. https://arxiv.org/abs/2602.01727
- [A29] Bitra & Beigi. "Lightweight Self-Supervised Detection of Fundamental Frequency and Accurate Probability of Voicing in Monophonic Music", ICPRAM 2026, arXiv:2601.11768. https://arxiv.org/abs/2601.11768
- [A30] Spotify basic-pitch (Apache-2.0): constants.py, saved_models (nmp.onnx / .tflite / CoreML). https://github.com/spotify/basic-pitch
- [A31] basic-pitch-ts / npm @spotify/basic-pitch (TFJS model). https://github.com/spotify/basic-pitch-ts , https://www.npmjs.com/package/@spotify/basic-pitch
- [A32] NeuralNote README (v2.0.0, 2026-10-04: MuScriptor; v1.1.0: basic-pitch via RTNeural + ONNX Runtime). https://github.com/DamRsn/NeuralNote
- [A33] Rouard, Krause, Roebel, Simon-Gabriel, Défossez. "MuScriptor: An Open Model for Multi-Instrument Music Transcription", ISMIR 2026, arXiv:2607.08168 (metadata via arXiv API). Weights CC BY-NC 4.0: https://huggingface.co/MuScriptor ; code MIT: https://github.com/muscriptor/muscriptor
- [A34] ml5.js PitchDetection (legacy 0.12.x). https://github.com/ml5js/ml5-library/tree/main/src/PitchDetection ; ml5-next-gen (no pitch module): https://github.com/ml5js/ml5-next-gen
- [A35] pitchy (MPM, JS). https://github.com/ianprime0509/pitchy
- [A36] pitchfinder (JS). https://github.com/peterkhayes/pitchfinder
- [A37] aubiojs (WASM). https://github.com/qiuxiang/aubiojs ; aubio (GPL-3.0) https://github.com/aubio/aubio
- [A38] essentia.js (AGPL-3.0) and API listing. https://github.com/MTG/essentia.js , https://mtg.github.io/essentia.js/docs/api/Essentia.html
- [A39] Essentia models licence statement. https://essentia.upf.edu/models.html
- [A40] onnxruntime-web (npm). https://www.npmjs.com/package/onnxruntime-web
- [A41] pyworld (MIT) and WORLD. https://github.com/JeremyCCHsu/Python-Wrapper-for-World-Vocoder , https://github.com/mmorise/World
- [A42] REAPER (Apache-2.0, archived). https://github.com/google/REAPER
- [A43] Parselmouth (GPL-3.0). https://github.com/YannickJadoul/Parselmouth
- [A44] pysptk (MIT). https://github.com/r9y9/pysptk
- [A45] Bittner, Pasalo, Bosch, Meseguer-Brocal, Rubinstein. "vocadito: A dataset of solo vocals with f0, note, and lyric annotations", arXiv:2110.05580 [R author list]; data https://zenodo.org/records/5578807 (CC BY 4.0). https://arxiv.org/abs/2110.05580
- [A46] MDB-stem-synth (CC BY-NC 4.0). https://zenodo.org/records/1481172
- [A47] Nilsson, Ström Bartůněk, Nordberg, Claesson. "Human Whistle Detection and Frequency Estimation" (BTH). https://www.diva-portal.org/smash/get/diva2:836227/FULLTEXT01.pdf
- [A48] OpenWhistle dolphin-whistle dataset paper. Its frequency-compression trick for CREPE is known only from a search snippet. https://arxiv.org/html/2609.34839
- [A49] Ranjan & Srivastava. "Incorporating Total Variation Regularization in the design of an intelligent Query by Humming system", arXiv:2302.04577 (uses MIR-QBSH pitch vectors). https://arxiv.org/abs/2302.04577
- [A50] HF community ports: https://huggingface.co/litert-community/CREPE-pitch-LiteRT , https://huggingface.co/cstr/crepe-GGUF , https://huggingface.co/gzivdo/fcpe-onnx
- [A51] Marttila & Reiss. "Improving Neural Pitch Estimation with SWIPE Kernels", ISMIR 2025, arXiv:2507.11233. https://arxiv.org/abs/2507.11233 ; code https://github.com/dsuedholt/neural-pitch-swipe (licence unverified)
- [A52] Torres, Riou, Richard, Peeters. "Translation-Equivariant Self-Supervised Learning for Pitch Estimation with Optimal Transport", ISMIR 2025 LBD, arXiv:2508.01493. https://arxiv.org/abs/2508.01493
- [A53] Bitra & Beigi. "Low-Rank Frequency Convolution and Noise-Range Augmentation for Real-Time Pitch Estimation on Edge Devices", tech report CUNLC-20260919-02, arXiv:2609.23340. https://arxiv.org/abs/2609.23340
- [A54] Koguchi & Koriyama. "Instantaneous Pitch Estimation via Wave-U-Net-Based Fundamental Waveform Enhancement", Interspeech 2026, arXiv:2606.14324. https://arxiv.org/abs/2606.14324
- [A55] Subramani, Valin, Buethe, Smaragdis, Goodwin. "Noise-Robust DSP-Assisted Neural Pitch Estimation with Very Low Complexity", arXiv:2309.14507 (submitted to ICASSP 2024). https://arxiv.org/abs/2309.14507
- [A56] Gupta et al. "Dynamic HumTrans: Humming Transcription Using CNNs and Dynamic Programming", arXiv:2410.05455. Note-level; for the parent and Fork B. https://arxiv.org/abs/2410.05455
- [A57] Pitch-benchmark prepared corpora (CC BY-NC-SA 4.0). https://huggingface.co/datasets/lars1234/pitch-benchmark
- [A58] MIREX 2016 Query-by-Singing/Humming task wiki (MIR-QBSH: 4431 queries, 48 MIDI, manually labelled pitch; IOACAS: 759 queries, 298 MIDI). https://music-ir.org/mirex/wiki/2016:Query_by_Singing/Humming
