# 02 — Melody transcription for Auralize: hum, sing or whistle → quantized notes → Strudel

_Session 1 (2026-10-05) wrote Sections 1, 3, 7 and X and drafts of 2, 4–6 and 8. Session 2 (same day) assembled this file, wrote the missing summary of Section 2 from Fork B's verified notes, wrote Sections 4–6 (D.1–D.3) and re-ran Fork D's quantisation simulation, and folded in the final f0-benchmark results._

**Status of this file**
- **Complete:** Sections 1 (f0 estimators, incl. our CPU benchmark), 2 (note-level transcription), 3 (datasets), 4–6 (rhythm, pitch clean-up, expression → Strudel), 7 (tools) and X (front-end, runtimes, metrics, calibration).
- Section 8 is the recommendation.
- Tags throughout: **[V]** verified against a primary source; **[R]** recalled and unverified; **[D]** derived here; **[M]** measured here; **[V-snippet]** seen only in a search-result summary; **[V-secondary]** checked against a third-party page.
- Benchmark scripts and results: `/mnt/data/Auralize/ext/f0bench/` (bench.py, estimators.py, setup_venv.sh, results/, logs/), `/mnt/data/Auralize/ext/notes-bench/` and `/mnt/data/Auralize/ext/forkD-sim/`.

## Parent corrections and notes (verified 2026-10-05)

1. **HumTrans official metric.** `calc_transcription_eval_metric.py` does call `mir_eval.transcription.precision_recall_f1_overlap(..., onset_tolerance=0.05, pitch_tolerance=1.0, offset_ratio=None)`, and searches octave shifts of the reference over ±16 octaves [V: https://github.com/shansongliu/HumTrans/blob/main/calc_transcription_eval_metric.py].
   - Both reference and estimate are **integer MIDI pitches** converted to Hz, so pitch differences are exactly 0 or ≥100 cents. **The ±1-cent tolerance therefore behaves identically to the 50-cent default** and is *not* why the official baselines are about 3–7% F1 [D].
   - The cause is the **misaligned "self-labelled" timing**: the GT is the prompt MIDI, while subjects hummed along with playback. Gupta et al. (arXiv 2410.05455) state that "the ground truth onsets and offsets are not well aligned… they instructed their subjects to synchronize their humming with the rhythm of the played melody… without any post-processing" [V]. Unknown web-recorder latency probably adds to it [R]. *Lesson for Auralize: latency or offset calibration is mandatory for grid-accurate timing.*
   - The Section 3 text attributing the low scores to the 1-cent tolerance should be read with this correction.
2. **HumTrans octave-aware numbers need care.** In HumTrans filenames, "D" means the student "recorded the segment by lowering one octave based on their vocal range", and "DD" means two octaves [V: arXiv 2309.09623].
   - Unless the GT MIDI is shifted per suffix, *octave-aware* scoring penalises a transcriber that correctly reports the sung octave.
   - Gupta et al.'s text does not mention suffix handling (grep of the PDF) [V]. Their model is trained on the same labels, whereas off-the-shelf systems drop about 40% relative when octave-aware. That drop may partly be a **label-convention artefact rather than genuine octave errors** [D].
   - Use octave-invariant scores, or suffix-corrected GT, when comparing systems on HumTrans.
3. **Gupta et al. (Dynamic HumTrans) Table 1, octave-invariant, test set, corrected GT, 50 ms onsets, offsets ignored.** "Note+Onsets" F1 / "Notes only" F1 [V]:
   - their CNN+DP: 0.673 / 0.850
   - MIR-ST500 model: 0.604 / 0.813
   - VOCANO: 0.564 / 0.726
   - JDC-STP: 0.490 / 0.783
   - basic-pitch: 0.434 / 0.729
   - Sheet Sage: 0.170 / 0.444

   The octave-aware Table 2 gives 0.651, 0.361, 0.341, 0.286, 0.268 and 0.161 respectively (see caveat 2).

## Section 8 — recommendation

- **Architecture.** Offline, non-causal analysis of a take recorded against a known grid. Code-as-truth output.
  - Front-end: AudioWorklet raw PCM; AGC, NS and AEC off; headphones for click and backing; "say *ta* on the clicks" total-offset calibration.
  - Then f0, then note segmentation (pitch-change plus energy/consonant onsets), then tuning offset and drift, then key prior (project key if set), then scale-aware pitch snapping (Viterbi), then known-tempo rhythm quantization (DP/HMM with metrical prior; straight vs triplet decided per bar), then octave placement for the target preset, then velocity and articulation, then the Strudel emitter.
- **Pipeline A, DSP-first baseline.** Shippable now, all AGPL-compatible. Runs in JS/WASM via essentia.js, or in Python for prototyping.
  - pYIN (PitchYinProbabilistic), plus HMM note tracking (Tony/pYIN-notes style) or PitchContourSegmentation, plus SuperFlux onsets for repeated notes, plus our quantizer and snapper.
  - Whistling: simple sinusoidal peak tracking over 500–5000 Hz, because whistles are near-pure tones.
- **Pipeline B, neural.** A neural f0 model via onnxruntime-node (PESTO, SwiftF0, RMVPE, FCPE or CREPE-tiny; choose on licence, speed and accuracy from Section 1), feeding the same back-end.
  - Optionally basic-pitch ONNX (Apache-2.0) as a note-candidate generator.
  - Later, a small custom note/onset model trained on commercially clean data: CC BY sets, synthetic hums, and opt-in user corrections.
- **Expectations so far.** On re-aligned HumTrans (octave-invariant), off-the-shelf note F1 (onset+pitch) is 0.43–0.60, and 0.67 for a model trained on HumTrans. On vocadito, the human inter-annotator ceiling is COnPOff 0.64 / COnP 0.74, and VOCANO reaches 0.50 / 0.64. Known-grid quantization plus key snapping should remove most residual timing and pitch errors for simple melodies [D, to be tested].
- **Evaluation.** Three levels:
  - frame f0: RPA, RCA, OA, VR, VFA
  - performed notes: COn, COnP, COnPOff
  - quantized pattern: grid-cell accuracy, exact-bar match, MV2H
  - plus corrections-per-phrase as a UX metric
  
  Datasets: vocadito, HumTrans-corrected (octave-invariant), MIR-1K/MIR-QBSH (f0), SingBAP (mic robustness), CSD (grid), plus an owner-recorded test set (spec in Section 3).
- **Prototype first.**
  1. Recording, calibration and grid-alignment harness.
  2. The DSP baseline end-to-end in Python with mir_eval.
  3. Swap in neural f0 models.
  4. basic-pitch as a candidate generator.
  5. Correction UI hooks and per-user gated calibration.

## Open leads (not checked; none blocks the prototype)
- Fork B: Tony TENOR-2015 efficiency numbers; MT3 / YourMT3+ CPU cost; the 2026 INSECT paper on noise-robust humming transcription (DOI 10.1109/INSECT68872.2026.11663753); MuScriptor on hums; Dynamic HumTrans code licence (no LICENSE file).
- Fork D: Cemgil and Nakamura quantiser code licences (Nakamura's RT code, downloaded to `/mnt/data/Auralize/ext/nakamura-RT/`, has no licence: reference only); key finding from short phrases (evaluate on the owner's recordings).
- Unverified items: Chromium AEC reference-signal behaviour (issue 40445233); Bluetooth A2DP output latency; children's singing f0 range; MIR-QBSH README and licence; IOACAS licence; Annotated-VocalSet annotation method; SingStyle111 licence; Hum On!, BandLab, Udio; Melodyne prices; Ableton's audio-to-MIDI vendor.

---


<!-- ===== begin part 02-parts/A-f0.md ===== -->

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

_Tables regenerated in session 2 (`make_tables.py`) after the neural-tracker runs finished. "–" = condition not run (one DSP-tracker job was still filling cells at the time of writing). The timing table was never filled (the timing runs did not complete under session-1 load); the embedding benchmark (track 7) gives comparable ONNX CPU costs. **Summary [M]:** on clean vocadito all neural trackers reach RPA 0.980–0.988 (FCPE 0.988, RMVPE and CREPE-tiny 0.984, PESTO 0.982, SwiftF0 0.980) vs pYIN 0.968; under 0 dB pink noise RMVPE (0.973) and SwiftF0 (0.962) hold up best; with reverb + noise everything drops to 0.78–0.86. At each tool's *default* voicing threshold SwiftF0 has the best overall accuracy (OA 0.925). For whistles, run neural trackers on a 2×-downshifted signal (SwiftF0 0.87 → 0.99). Licences decide the shipping choice: RMVPE's usual weights are research-only and FCPE's are unclear, so **SwiftF0 (MIT) is the recommended shippable tracker, pYIN the DSP fallback**._

### Vocadito, voicing-independent pitch accuracy: RPA (RCA) per condition

| Estimator | clean | pink10 | pink0 | reverb_pink20 | humproxy |
|---|---|---|---|---|---|
| swiftf0 | 0.980 (0.981) | 0.977 (0.978) | 0.962 (0.965) | 0.831 (0.832) | 0.976 (0.977) |
| rmvpe | 0.984 (0.985) | 0.984 (0.985) | 0.973 (0.975) | 0.856 (0.857) | 0.983 (0.984) |
| fcpe | 0.988 (0.989) | 0.983 (0.985) | 0.959 (0.964) | 0.818 (0.820) | 0.987 (0.988) |
| crepe_tiny | 0.984 (0.986) | 0.974 (0.980) | 0.936 (0.955) | 0.800 (0.819) | 0.982 (0.984) |
| pesto | 0.982 (0.987) | 0.972 (0.981) | 0.923 (0.942) | 0.783 (0.799) | 0.982 (0.986) |
| basicpitch | 0.828 (0.832) | 0.845 (0.849) | 0.806 (0.820) | 0.662 (0.670) | – |
| pyin | 0.968 (0.969) | 0.957 (0.958) | – | 0.817 (0.819) | – |
| yin | 0.955 (0.964) | 0.940 (0.951) | 0.784 (0.830) | 0.802 (0.814) | – |
| swipe | 0.974 (0.976) | 0.907 (0.908) | 0.437 (0.440) | 0.741 (0.747) | 0.964 (0.967) |
| praat | 0.951 (0.966) | 0.943 (0.956) | 0.773 (0.785) | 0.783 (0.792) | 0.955 (0.973) |
| rapt | 0.968 (0.972) | 0.936 (0.940) | 0.707 (0.720) | 0.826 (0.831) | – |
| harvest | 0.972 (0.972) | 0.937 (0.938) | 0.689 (0.692) | 0.769 (0.770) | – |
| dio | 0.918 (0.926) | 0.745 (0.757) | 0.178 (0.186) | 0.617 (0.632) | – |

### Vocadito, clean: voicing and octave errors at each method's default threshold

| Estimator | VR | VFA | OA (default thr) | OA (oracle thr) [thr] | octave err (% ref-voiced frames) | gross err >50c |
|---|---|---|---|---|---|---|
| swiftf0 | 0.978 | 0.158 | 0.925 | 0.933 [0.7] | 0.13 | 3.9 % |
| rmvpe | 0.998 | 0.316 | 0.884 | 0.944 [0.66] | 0.08 | 2.1 % |
| fcpe | 0.996 | 0.253 | 0.906 | 0.941 [0.58] | 0.11 | 1.4 % |
| crepe_tiny | 0.992 | 0.381 | 0.859 | 0.915 [0.62] | 0.18 | 2.4 % |
| pesto | 0.929 | 0.131 | 0.896 | 0.902 [0.18] | 0.59 | 1.8 % |
| basicpitch | 0.829 | 0.080 | 0.791 | 0.801 [0.26] | 0.50 | 14.7 % |
| pyin | 0.995 | 0.406 | 0.841 | 0.889 [0.02] | 0.14 | 3.4 % |
| yin | 0.999 | 0.623 | 0.759 | n/a (binary) | 1.16 | 4.3 % |
| swipe | 0.990 | 0.472 | 0.823 | n/a (binary) | 0.26 | 1.6 % |
| praat | 0.972 | 0.179 | 0.907 | n/a (binary) | 1.58 | 2.2 % |
| rapt | 0.996 | 0.259 | 0.894 | n/a (binary) | 0.47 | 5.7 % |
| harvest | 0.999 | 0.550 | 0.797 | n/a (binary) | 0.07 | 3.0 % |
| dio | 0.962 | 0.255 | 0.861 | n/a (binary) | 1.40 | 6.5 % |

### OA under degradation (default thr / oracle thr)

| Estimator | pink10 | pink0 | reverb_pink20 | humproxy |
|---|---|---|---|---|
| swiftf0 | 0.930 / 0.938 | 0.922 / 0.923 | 0.726 / 0.730 | 0.918 / 0.933 |
| rmvpe | 0.882 / 0.948 | 0.859 / 0.938 | 0.741 / 0.804 | 0.862 / 0.944 |
| fcpe | 0.879 / 0.946 | 0.877 / 0.930 | 0.689 / 0.733 | 0.873 / 0.943 |
| crepe_tiny | 0.905 / 0.928 | 0.886 / 0.889 | 0.667 / 0.688 | 0.882 / 0.926 |
| pesto | 0.892 / 0.901 | 0.857 / 0.857 | 0.713 / 0.715 | 0.905 / 0.906 |
| basicpitch | 0.778 / 0.826 | 0.644 / 0.792 | 0.608 / 0.624 | – |
| pyin | 0.888 / 0.897 | – | 0.697 / 0.726 | – |
| yin | 0.619 / – | 0.514 / – | 0.533 / – | – |
| swipe | 0.912 / – | 0.620 / – | 0.678 / – | 0.904 / – |
| praat | 0.923 / – | 0.836 / – | 0.706 / – | 0.895 / – |
| rapt | 0.930 / – | 0.798 / – | 0.741 / – | – |
| harvest | 0.819 / – | 0.706 / – | 0.658 / – | – |
| dio | 0.799 / – | 0.450 / – | 0.650 / – | – |

### Clean RPA by singer register (per-track mean; low = avg MIDI<=53, n=14; high = avg MIDI>=58, n=22)

| Estimator | low-register RPA | high-register RPA | all |
|---|---|---|---|
| swiftf0 | 0.978 | 0.981 | 0.980 |
| rmvpe | 0.981 | 0.986 | 0.984 |
| fcpe | 0.986 | 0.989 | 0.988 |
| crepe_tiny | 0.981 | 0.986 | 0.984 |
| pesto | 0.964 | 0.993 | 0.982 |
| basicpitch | 0.776 | 0.865 | 0.828 |
| pyin | 0.967 | 0.970 | 0.968 |
| swipe | 0.968 | 0.977 | 0.974 |
| praat | 0.981 | 0.925 | 0.951 |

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

### Synthetic low male hum (65–123 Hz harmonic source, nasal resonance, light noise), RPA / octave err

| Estimator | RPA | octave err | gross err |
|---|---|---|---|
| swiftf0 | 0.998 | 0.0 % | 0.9 % |
| fcpe | 0.998 | 0.0 % | 0.2 % |
| crepe_tiny | 0.998 | 0.0 % | 0.2 % |
| pesto | 0.993 | 0.0 % | 0.7 % |
| basicpitch | 0.943 | 0.0 % | 5.0 % |
| pyin | 0.998 | 0.0 % | 0.2 % |
| yin | 0.998 | 0.0 % | 0.2 % |
| swipe | 0.994 | 0.0 % | 0.6 % |
| praat | 0.998 | 0.0 % | 0.0 % |
| rapt | 0.980 | 0.0 % | 1.3 % |
| harvest | 1.000 | 0.0 % | 0.0 % |
| dio | 0.998 | 0.0 % | 0.0 % |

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


<!-- ===== begin part 02-parts/B-notes.md ===== -->

# Section 2 — Note-level transcription & segmentation for singing / humming (Fork B)

_Tags: [V] = verified from a primary source fetched in session 1 (2026-10-05); [R] = recalled, unverified. Summary sections written in session 2 from the working notes._

## Key takeaways
_Written in session 2 from the verified working notes below._

1. **Two families matter for Auralize:**
   - **f0-then-segment (DSP/HMM)**: pYIN + note HMM (Tony), with amplitude-based onset splitting and minimum-duration pruning. GPL-2.0 reference code, trivially portable, and it improves with every f0 tracker upgrade. On the Molina set its best setting gives COnPOff .50 / COnP .67 / COn .71 [V].
   - **Learned note segmenters** (VOCANO, Yong et al. 2023, ROSVOT, STARS, GAME): much better onsets (COn .93 for Yong et al. on ISMIR2014), but almost all released weights are **non-commercial** (CC BY-NC-SA via training data) or GPU-era. basic-pitch is the exception: Apache-2.0, 16.8 k parameters, ONNX 230 KB, but weaker on sung onsets (COnPOff .35 on Molina).
2. **Humming specifically is under-served.** Models trained on lyrics singing lose ~40% relative F1 on humming when scored octave-aware (Dynamic HumTrans; partly a labelling artefact, see the parent corrections above). A small CNN + DP trained on re-aligned HumTrans reached .67 octave-invariant onset F1. HumTrans is CC BY-NC 4.0, so it is evaluation-only for a shipped model.
3. **Repeated same-pitch notes and pitch bends at note starts are the classic failure modes.** Splits are costlier for users than merges (Tony effort study: "high onset recall is more important than high onset precision").
4. **For Auralize's known-tempo, record-then-convert setting, the grid does a lot of the work**: Sheet Sage's beat-synchronous slot prediction is the right idea (predict per 16th slot, not free onsets), even though its weights are NC and Jukebox is too heavy.
5. **Recommended stack (commercially clean):** a neural or DSP f0 (track 2 §A: SwiftF0 / pYIN), then an HMM note tracker with energy- and consonant-onset splitting, then grid-aware quantisation; basic-pitch ONNX as an optional second opinion for onsets. A small custom onset/segment model trained on commercially clean data (CC BY sets, synthetic hums, opt-in user corrections) is the later upgrade.

## 2.0 Metrics primer
- **COn**: onset within ±50 ms. **COnP**: COn plus pitch within ±50 cents (Molina: ±0.5 semitone). **COnPOff**: COnP plus offset within ±max(50 ms, 20% of the reference duration). Reported as P/R/F (mir_eval `transcription.precision_recall_f1_overlap`).
- Molina et al. 2014 also define split, merge, spurious and non-detected rates, which map directly onto user edit operations.
- HumTrans's official script uses ±50 ms onsets, ignores offsets and is octave-invariant (see corrections above).
- For Auralize, add **grid-level** metrics after quantisation: exact slot accuracy, exact-bar match, and corrections per phrase.

## 2.x Systems (summary; details in the working notes)

### Results table (F-measures as reported; datasets and protocols differ, so compare within a row group only)

| System | Dataset / protocol | COn | COnP | COnPOff | Source |
|---|---|---|---|---|---|
| pYIN baseline (s=0, no pruning) | Molina 38 | .61 | .56 | .38 | Tony TENOR 2015 [V] |
| Tony / pYIN-notes best (s=0.8, prune 0.15 s) | Molina 38 | .71 | .67 | .50 | [V] |
| Melotranscript (commercial) | Molina 38 | .63 | .57 | .45 | [V] |
| Ryynänen 2008 | Molina 38 | .64 | .47 | .30 | [V] |
| basic-pitch (NMP) | Molina 38 | – | .52 | .35 | Bittner 2022 [V] |
| VOCANO (public checkpoint, measured by Bittner) | Molina 38 | – | .64 | .51 | [V] |
| VOCANO (self-reported) | ISMIR2014 | .84 | .81 | .68 | Hsu & Su 2021 [V] |
| Omnizart vocal | ISMIR2014 | .80 | .62 | .50 | Yong 2023 [V] |
| Yong, Su & Nam 2023 (mel + PPG) | ISMIR2014 | **.93** | **.90** | **.77** | [V] |
| ROSVOT (in-domain Mandarin; noisy) | M4Singer + D1 | .94 | .84 | .77 | Li 2024 [V] |
| ROSVOT out-of-domain | MIR-ST500 | .72 | .66 | .47 | [V] |
| Dynamic HumTrans CNN + DP | HumTrans re-aligned, octave-invariant, onset+pitch | – | .67 | – | Gupta 2024 [V] |
| basic-pitch | same | – | .43 | – | [V] |

### Asset table (licences decide what can ship)

| Asset | Code | Weights | Ship? | CPU / runtime |
|---|---|---|---|---|
| pYIN / Tony note HMM | GPL-2.0 (Vamp, Tony) | none needed | **Yes** (GPL is compatible with AGPL) | trivial; reimplement in JS or use essentia.js |
| basic-pitch | Apache-2.0 | Apache-2.0 (in repo) | **Yes** | ONNX 230 KB; TFJS port exists |
| NeuralNote v1 | Apache-2.0 | basic-pitch | Yes | C++ reference for quantisation UI |
| VOCANO / Omnizart vocal | MIT | VOCANO: licence unstated (Google Drive); Omnizart: in repo, trained on TONAS/MIR-1K | Research only until clarified | heavy (8.5 GB peak for VOCANO) |
| Yong et al. 2023 | MIT | trained on TIMIT (LDC) + SSVD (no licence) | Research only | CRNN, CPU-feasible |
| ROSVOT, STARS | MIT | CC BY-NC-SA via data | Research only | GPU-oriented |
| SOME / GAME (openvpi) | MIT | **CC BY-NC-SA 4.0** | Research only | ONNX, fast on CPU (SOME 9× real time on i5-12400) |
| MusicYOLO | Apache-2.0 | BaiduYun, unstated | Research only | |
| MuScriptor (NeuralNote v2) | MIT | **CC BY-NC 4.0** | Research only | small model ~2× real time on M1 CPU |
| YourMT3+ | GPL-3.0 | HF tag Apache-2.0 but trained on NC data | Caution | 30–46 M params |
| Sheet Sage | MIT | CC BY-NC-SA 3.0 | Research only | Jukebox features: not CPU-practical |
| Dynamic HumTrans code | no licence file | – | No | |

### Implications for amateur humming
- Expect onset errors at syllable boundaries ("da-da"), merged repeated notes when the hummer doesn't re-articulate, and octave ambiguity for low male hums (track 2 §A.10).
- Because Auralize records against a click with a known tempo, onset detection can be helped by the grid (prefer onsets near slots; see Section 4 sim) and by consonant/energy cues; pitch is then a per-note median of a good f0 track.
- Keep users in the loop: splits and merges must be one-click edits, and every correction is a labelled example for later per-user tuning.


### 2.y Our measurement: 50-clip HumTrans test subset [M] (session 2)
Scripts: `spikes/notes-bench/` (`run_bench.py`, `run_pyin_all.py`, `eval_pyin_notes.py`, `evalnotes.py`). HumTrans reference = score MIDI, so each clip is first **shifted by the single global time offset** (±1.5 s grid search) that maximises onset F1; median shift ≈ 0.2 s, i.e. the dataset's alignment problem, not the systems'. F-measures, onset ±50 ms, pitch ±50 cents; "oi" = best global octave shift (octave-invariant); F/M = female/male clips.

| System | COn | COnP | COnP oi | COnPOff | COn @100 ms | COnP F / M clips | note-sequence acc. | est/ref notes |
|---|---|---|---|---|---|---|---|---|
| **pYIN + note HMM (pYIN-notes / Tony-style)** | **0.825** | **0.461** | **0.685** | 0.214 | 0.906 | **0.832** / 0.090 | **0.50** | 0.96 |
| basic-pitch, monophonic post-filter | 0.629 | 0.319 | 0.476 | 0.142 | 0.757 | 0.580 / 0.058 | 0.25 | 1.21 |
| basic-pitch, raw | 0.611 | 0.305 | 0.455 | 0.133 | 0.736 | 0.559 / 0.051 | −0.05 | 1.30 |
| essentia PitchYinProbabilistic + contour segmentation | 0.643 | 0.298 | 0.409 | 0.122 | 0.700 | 0.544 / 0.052 | −0.25 | 1.72 |

Reading:
- **The classic pYIN + HMM note tracker is clearly best** on hums (onset F 0.83; onset+pitch 0.69 octave-invariant; 0.83 on female clips), and it neither over- nor under-segments (0.96 notes per reference note). basic-pitch over-segments.
- **The male-clip collapse (COnP 0.05–0.09) is the "D"-suffix labelling artefact** (male students hummed an octave lower than the score; see the parent corrections at the top). Octave-invariant scores are the meaningful ones here.
- Offsets (COnPOff ≈ 0.2) are poor for all systems, but in Auralize note ends snap to the grid anyway.
- The pYIN-notes run used a pure-Python pYIN (slow; it ran for over an hour on 50 clips while the machine was overloaded and partly paused). The same algorithm in compiled form (Vamp/C++, essentia, or JS) is real-time-capable.

### 2.z Session 3 part 2 measurements [M] (2026-10-05)
Scripts: `spikes/notes-bench/{bench_grid.py, eval_molina.py, eval_some_humtrans.py}`; logs in `grid_results.jsonl` and
`molina_results.jsonl`.

**Protocols.**
- **Tempo mode** (as the Lab uses it): the true BPM plus where bar 1 starts.
  - The 50 tuning clips use the session-2 alignment.
  - 150 held-out HumTrans test clips use a transcriber-neutral onset-strength alignment.
  - Scores: exact 16th step F, step+pitch F (octave-invariant), pitch-sequence accuracy.
- **Molina 2014:** standard mir_eval (50 ms onsets, 50 cents, no shift).

**Held-out HumTrans (150 clips), step / step+pitch / sequence:**

| version | step | step+pitch | sequence |
|---|---|---|---|
| session start | 0.848 | 0.657 | 0.664 |
| + spelling (circular-mean tuning + diatonic snap, λ 0.3) + scoop/blip merging | 0.862 | 0.699 | 0.735 |
| SOME raw | 0.855 | 0.684 | 0.694 |
| **SOME boundaries + pYIN pitch + spelling** | 0.855 | 0.702 | 0.726 |
| the same, rquant σ 0.05 | 0.860 | 0.707 | 0.727 |

**Molina (sung pitch reference), COn / COnP:**

| version | COn | COnP |
|---|---|---|
| ours, session start | 0.559 | 0.483 |
| SOME + our pitch, spelled | 0.894 | 0.757 |
| SOME float pitch | 0.894 | 0.832 |
| published (shipped with the dataset): Ryynänen | 0.645 | 0.477 |
| published: melotranscript | 0.634 | 0.573 |
| published: smstools | 0.66 | 0.557 |

**Findings.**
- **Pitch tracker:** at the note level SwiftF0 was no better than pYIN (frame-level gains don't carry over).
- **Per-note pitch estimators** (stable-weighted, histogram mode, late window) all score within ±0.3 points.
- **Of the remaining pitch errors on correctly timed notes, ~85% are ±1 semitone.** Key-aware spelling fixed part of them; local tuning drift hurt.
- **Onset conventions differ.**
  - Moving a merged note's onset back to the scoop or consonant start helps HumTrans (the hums follow the score timing) and hurts Molina (annotated at the stable pitch).
  - The default follows HumTrans: takes are performed to a click.
- **SOME's onset recall on sung syllables is 0.98 vs 0.78 for loudness-based onsets.**
  - On hums the two are equal.
  - Hybrids (SOME onsets added to ours, or replacing ours) were worse than SOME boundaries alone.

## References (B)
Cited inline in the working notes below (Mauch et al. TENOR 2015; Molina et al. ISMIR 2014; Bittner et al. ICASSP 2022; Hsu & Su ISMIR 2021; Yong, Su & Nam ICASSP 2023; Li et al. ACL 2024; Guo et al. ACL Findings 2025; Wang et al. TASLP 2023; Chang et al. MLSP 2024; Donahue et al. ISMIR 2022; Liu et al. arXiv 2309.09623; Gupta et al. ANNPR 2024; Rouard et al. arXiv 2607.08168).

---
## Working notes (verified as gathered; the detail behind the summary above)

### Tony / pYIN notes [V] (Mauch et al., TENOR 2015, https://www.tenor-conference.org/proceedings/2015/04-Mauch-Tony.pdf)
- Note HMM on top of pYIN f0: MIDI 35–85 at 3 steps/semitone (207 pitches), 3 states per pitch (attack σ=5 st, stable σ=0.9 st, silent); self-transition 0.9/0.99/0.9999; τ=0.1, voiced prior v=0.5. Transition heuristic: next note same pitch or ≥2/3 st away, small intervals more likely, max 13 st.
- Post-processing: (1) amplitude-based onset segmentation: RMS ratio r=a(i+1)/a(i-1), any rise with 1/r < s marks an onset and frame i-2 set unvoiced (splits same-pitch syllables, never adds notes); (2) minimum-duration pruning (~100 ms).
- Eval on Molina 38-song set (11 adult F, 13 adult M, 14 children), Table 3 F-measures: baseline pYIN (s=0, no prune) COnPOff .38 / COnP .56 / COn .61; best pYIN (s=0.8, prune 0.15 s) COnPOff .50 / COnP .67 / COn .71; (s=0.8, prune 0.10) .49/.68/.73; melotranscript .45/.57/.63; ryynanen .30/.47/.64; smstools (Gómez & Bonada) .39/.55/.66. Paper text says onset ±5 ms (almost certainly a typo for Molina's ±50 ms).
- Effort study: 96 amateur recordings (32 singers × 3 Sound of Music tunes); mean edits per recording: Create 0.17, Move 0.28, Join 8.64, Delete 8.82, Split 4.73; regression: baseline 437 s per ~179 s piece; each Split +5.7 s, Delete/Join +3.5 s; "high onset recall is more important than high onset precision" (merges cheaper than splits).
- Code: sonic-visualiser/tony GPL-2.0 (GitHub API), last commit 2024-07-02, release tag v2.1.1 (binaries of Dec-2019 release, tagged 2025-08-09). c4dm/pyin Vamp plugin GPL-2.0 (mirror created 2024-07-02, last commit 2020-02-06).

### Molina et al. 2014 framework [V] (https://emilio-molina.github.io/publications/Molina-et-al.-2014-Evaluation-framework-for-automatic-singing-transcription.pdf)
- Dataset: 38 melodies, untrained singers, mono 44.1 kHz/16-bit, noisy, 15–86 s each, 1154 s total: children 14 melodies (557 s, 8 kids aged 5–11, own recordings); adult male 13 pop melodies (315 s, 8 singers, from MTG-QBH); adult female 11 (281 s, 5 singers, from MTG-QBH). Annotation rules: ornaments/pitch bends/vibrato not separate notes; portamento doesn't create a third note; onsets at voiced-segment start and each clear change of pitch OR phoneme; for l/m/n+vowel onset at the vowel. Per-note pitch annotated in cents (tuning deviation kept).
- Measures: COnPOff, COnP, COn (P/R/F); OBOn, OBP, OBOff (rates); Split, Merged (rates); Spurious (PU, rate over transcription), Non-detected (ND). Onset ±50 ms, pitch ±0.5 st, offset ±max(50 ms, 20% of GT duration). Matlab toolbox (evaluation.m, listnotes.m, GUI).
- Baselines compared: Gómez & Bonada 2013, Ryynänen 2008, Melotranscript (commercial, Mulder 2004), plus a YIN-round-to-MIDI baseline (aperiodicity<0.4 voiced; drop <100 ms). Findings: OBOn ~20% for all methods (±50 ms is very strict for sung lyrics); pitch bends at note starts cause splits; G&B splits, Ryynänen merges.
- Original dataset URL http://www.atic.uma.es/ismir2014singing now redirects to the ATIC group homepage (checked 2026-10-05) → availability needs a mirror (fork C).

### basic-pitch (NMP) [V] (Bittner et al., ICASSP 2022, https://arxiv.org/abs/2203.09893; repo https://github.com/spotify/basic-pitch)
- Fully convolutional, 16,782 params, CQT w/ harmonic stacking, 3 posteriorgrams (onset Yo, note Yn at 1 bin/st; contour Yp at 3 bins/st), 22.05 kHz, hop 256 (~11.6 ms). Trained on mixed instrument data incl. vocals (Molina? no — test only; iKala & MedleyDB with pyin-notes labels).
- Note creation: peak-pick Yo (≥ onset thresh), track forward in Yn until below frame thresh for > energy_tol=11 frames; then "melodia trick" adds notes from remaining Yn energy (forward+backward); drop notes < ~120 ms. Code defaults: onset 0.5, frame 0.3, min note 127.7 ms, melodia_trick=True, infer_onsets=True (adds onsets at large frame-energy jumps), multiple_pitch_bends False.
- Molina test (38): NMP Acc .63, Fno (=COnP) .52, F (=COnPOff) .35; MI-AMT baseline .48/.31/.11. Table 3: VOCANO on Molina Acc 61.6, Fno 64.2, F 51.3 vs NMP 62.6/52.3/34.6 → instrument-specific VOCANO better on onsets.
- Efficiency (2017 MBP i7): 7m45s file → NMP 24 s, 951 MB peak; VOCANO 8.5 GB peak memory.
- Licence Apache-2.0 (code+weights in repo); last commit 2025-11-13; release v0.4.0 (2024-08-16). Files: nmp.onnx 230 KB, nmp.tflite 204 KB, CoreML, TF SavedModel. basic-pitch-ts (TFJS, Apache-2.0, model.json + 742 KB shard) last commit 2023-01-10, release v1.0.1 (2022-08-05).

### NeuralNote [V] (https://github.com/DamRsn/NeuralNote)
- Apache-2.0. v1.x = basic-pitch in C++ (RTNeural + ONNX Runtime), with note/split sensitivity, min duration, scale & time quantization; v1.1.0 2025-01-11.
- v2.0.0 (2026-10-04, yesterday): replaces basic-pitch with MuScriptor (Kyutai/Mirelo) via muscriptor.cpp/GGUF; removed sensitivity & quantization controls.

### MuScriptor (NEW, 2026) [V] (Rouard et al., arXiv 2607.08168, https://github.com/muscriptor/muscriptor)
- Decoder-only transformer, mel input, 5 s chunks, MT3-style tokens; sizes small 103M / medium 307M / large 1.4B. Trained on synthetic (1.45M MIDIs) + internal 170k real recordings (11k h, aligned by DTW) + RL (GRPO-like) on 300 curated tracks. Has a "voice" group in its MT3_FULL_PLUS vocab.
- Code MIT; WEIGHTS CC BY-NC 4.0 (HF gated) → research/eval only. CPU speed (NeuralNote notes, M1 Pro): small ~2× real time on CPU, medium ~0.7×.
- Singing-relevant number: Dagstuhl ChoirSet onset F1 14.4 (YourMT3+ 22.3), frame F1 80.7 (vs 51.0) → frames good, sung onsets poor. No humming eval.

### VOCANO [V] (Hsu & Su, ISMIR 2021, https://archives.ismir.net/ismir2021/paper/000036.pdf; https://github.com/B05901022/VOCANO)
- Two-stage: Patch-CNN vocal pitch contour + note segmentation PyramidNet-110+ShakeDrop (28.49M params) on 9-channel CFP-type features (9×174×19 patches); 6-class output (silence/activation/transition + onset/offset binary); semi-supervised VAT. Pitch per note = median of contour in onset–offset interval. Supervised data: TONAS (71 flamenco a cappella); unlabeled: MIR-1K / MedleyDB / DALI subsets. For polyphonic input, separate vocals first (SVS boosts on-off-pitch F1 from 30.04% → 68.38% in their pilot).
- ISMIR2014 (Molina) results, mir_eval defaults (50 cents, 50 ms, offset max(50 ms, 0.2·dur)): PyramidNet+VAT(MIR-1K) onset-only 84.04, COnP 80.58, COnPOff 68.38; Table 2 COnPOff F on ISMIR2014: Ryynänen 2008 30.8; Gómez&Bonada 39.8; SiPTH 41.5; Yang et al. 2017 42.1; Tony 52.0; Fu&Su 2019 59.4; VOCANO 68.4. Explicitly discusses repeated same-pitch notes as a failure mode improved by VAT.
- Discrepancy: basic-pitch paper measured (public) VOCANO on Molina at Fno 64.2 / F 51.3 (not 80.6/68.4) → the released checkpoint/eval differ; treat the self-reported figure as optimistic.
- Code MIT (last commit 2021-08-09); checkpoints auto-downloaded from Google Drive, licence unstated; deps: CUDA-era PyTorch 1.5 + NVIDIA apex; peak RAM 8.5 GB on 7m45s file (basic-pitch paper). Also in Omnizart.

### Omnizart vocal [V] (https://github.com/Music-and-Culture-Technology-Lab/omnizart)
- `vocal` module = VOCANO-style PyramidNet-110/ShakeDrop + VAT ("Semi" mode), CFP features at 16 kHz, hop 20 ms, 48 bins/oct from 80 Hz; TF SavedModel in repo (vocal_semi saved_model.pb 14.3 MB). Always runs vocal separation first — now via sherpa-onnx Spleeter 2-stem ONNX (v0.6.3, 2026-05-31).
- Licence MIT (code; checkpoints shipped in repo). Revived: v0.6.0–0.6.3 (May 2026) Python ≤3.14.
- On ISMIR2014 (Yong et al. 2023): COn .7951, COnP .6174, COnPOff .4992.

### ROSVOT [V] (Li et al., ACL 2024, https://arxiv.org/abs/2405.09940; https://github.com/RickyL-2000/ROSVOT)
- Multi-scale U-Net + downsampled Conformer; inputs mel + RMVPE f0 (256 bins) + optional word boundaries; soft boundary labels (~80 ms); attention-based pitch decoder (better than weighted median under portamento); MUSAN noise augmentation (SNR 6–20 dB); 24 kHz; boundary threshold 0.8.
- In-domain test (M4Singer + private D1, Mandarin), mir_eval Molina tolerances, F: clean COn 94.0 / COnP 80.3 / COnPOff 77.4; noisy 93.8 / 83.8 / 77.0. Baselines retrained same data: Tony 67.5/45.7/43.9 (noisy 49.2/34.2/28.4); VOCANO 75.8/58.0/50.2; MusicYOLO 82.2/67.2/58.9; Yong et al. 2023 92.0/72.7/65.8.
- OOD (trained M4Singer only): MIR-ST500 COn 72.1 / COnP 65.9 / COnPOff 47.4 (Gu et al. 2023: 78.1/70.0/52.8); TONAS 55.7/49.4/30.0 (Gu: 64.4/36.9/24.1).
- Low-resource: 1% of training data still COn 92.0 / COnPOff 68.4 (wav2vec2-XLSR features help at low data).
- Code MIT (last commit 2024-11-20). Released checkpoint trained on M4Singer only (CC BY-NC-SA 4.0); paper: "We use all the datasets under license CC BY-NC-SA 4.0" → weights research-only. Bundles RMVPE ckpt. GPU-oriented (CUDA 11.8).

### Yong, Su & Nam 2023 phoneme-informed SVT [V] (ICASSP 2023, https://arxiv.org/abs/2304.05917; https://github.com/seyong92/phoneme-informed-note-level-singing-transcription)
- Dual CRNN branches: mel (80 bins, 16 kHz, hop 20 ms) + phonetic posteriorgram (PPG) from a CTC-trained phoneme classifier; onsets via threshold+peak; offsets between onsets; note pitch = Hann-weighted median of pYIN f0 over note. Label smoothing to 100 ms.
- Trained SSVD v2.0 (sight-singing) + TIMIT for phoneme classifier. ISMIR2014 test: COn F .9305 (P .9448 R .9188), COnP .8975, COnPOff .7728; Tony .6645/.6009/.4621; Omnizart .7951/.6174/.4992; MusicYOLO(retrained) COn .9176. PPG raises "re-onset" (same-pitch repeated note) recall; mel raises pitch-transition recall.
- Code MIT; checkpoint in GitHub release 0.1.0 (2023-09-09); training data TIMIT is LDC-licensed (not redistributable), SSVD has no stated licence → treat weights as research-only.

### MusicYOLO [V] (Wang et al., IEEE/ACM TASLP 2023, DOI 10.1109/TASLP.2022.3221005; https://github.com/xk-wang/MusicYOLO)
- YOLOX object detection of note boxes on spectrogram images (onset/offset), pitch by spectrogram peak search. Abstract: 84.60% transcription F1 on SSVD. Code Apache-2.0 (2022-01-29); weights on BaiduYun (licence unstated). SSVD v2.0 (67 train + 127 test sight-singing clips from a WeChat app; https://github.com/xk-wang/SSVD-v2.0) has no licence file.

### STARS [V] (Guo et al., ACL Findings 2025, https://arxiv.org/abs/2507.06670; https://github.com/gwx314/STARS)
- Unified alignment + note transcription + technique/style annotation; U-Net+Conformer+FreqMOE+VQ; RMVPE f0. Note COnPOff F: STARS 71.0 vs ROSVOT 70.2 vs VOCANO 50.2 (their GTSinger-zh + private 30 h test). Code MIT (last commit 2026-08-18); weights on HF verstar/STARS (1.65 GB incl. RMVPE; no licence tag); trained on GTSinger (CC BY-NC-SA) → research-only.

### SOME and GAME (openvpi) [V] (https://github.com/openvpi/SOME, https://github.com/openvpi/GAME)
- SOME: Conformer-based MIDI extractor for DiffSinger labeling; float (non-integer) MIDI output; "9x faster than real-time on an i5 12400 CPU"; export.py + deployment/me_onnx_module.py → ONNX export. Code MIT; model files CC BY-NC-SA 4.0 (release notes). Superseded by GAME.
- GAME (2026): D3PM discrete-diffusion boundary generation (tunable quality/speed), MMDiT-style pitch estimator, robust to noise/reverb/accompaniment, can align to given word boundaries; sizes small ~12M / medium ~50M / large ~100M; ONNX models attached to v1.0.3 (2026-03-09; small ONNX zip 45.7 MB). Trained on ~32 h private labeled singing + DEMAND/MUSAN/MIR-1K/MusicNet/MUSDB noise. Code MIT; model files CC BY-NC-SA 4.0. No published COn/COnP numbers found.

### MT3 / YourMT3+ / MuScriptor (multi-instrument seq2seq) [V]
- MT3 (Apache-2.0, https://github.com/magenta/mt3; last commit 2026-09-29): no singing-voice class (YourMT3+ Table 2 footnote "Singing voice class was not defined"); Sheet Sage measured MT3 zero-shot melody F1 0.133 (RWC subset) / 0.085 vocal portions.
- YourMT3+ (Chang, Benetos, Dixon et al., MLSP 2024, https://arxiv.org/abs/2407.04822): adds singing (MIR-ST500, CMedia in training). MIR-ST500 note onset F1 (50 ms): 71.07 (YPTF.MoE+M, PS) on mix; 72.05 on Spleeter-separated vocals; 82.08 at 100 ms; PerceiverTF baseline 78.50. Params 29.9–45.8M. Code GPL-3.0 (https://github.com/mimbres/YourMT3, last commit 2024-11-29); HF model card tag apache-2.0; training data includes MAESTRO (CC BY-NC-SA) etc.
- MuScriptor (see above): "voice" group exists; Dagstuhl ChoirSet onset F1 14.4.

### Sheet Sage / melody transcription via generative pre-training [V] (Donahue, Thickstun, Liang, ISMIR 2022, https://arxiv.org/abs/2212.01884; https://github.com/chrisdonahue/sheetsage)
- Jukebox layer-53 features (4800-d, ~345 Hz) resampled beat-synchronously; encoder-only Transformer predicts onset+pitch per 16th-note slot (beat tracking via madmom); HookTheory 50 h dataset (CC BY-NC-SA 3.0). Metric: onset-only, octave-invariant note F1 (50 ms).
- HookTheory test F1: Mel .514, MT3 feats .550, Jukebox .615, all three .623. RWC-MDB 10-song subset F1 (all / vocal): Jukebox+Transformer .744/.786; MT3+Transformer .701/.659; Mel+Transformer .631/.621; DSP+HMM (Ryynänen) .420/.381; Spleeter+Tony .341/.462; Melodia+segmentation .201/.268; MT3 zero-shot .133/.085.
- Licence: code MIT; trained models + dataset CC BY-NC-SA 3.0 (LICENSE file). Jukebox (5B) is not CPU-practical. Design takeaway: beat-synchronous slot prediction fits a known-tempo grid.

### HumTrans + Dynamic HumTrans [V]
- HumTrans (Liu et al., arXiv 2309.09623; https://github.com/shansongliu/HumTrans; data https://huggingface.co/datasets/dadinghh2/HumTrans): 10 college students (music majors), "Da-Da-Da" syllables, hummed along to played melody via web UI (headphones, built-in laptop mics), 1000 segments of 500 pieces, 14,614 files, 56.22 h, 4.9–29.9 s clips (mean 13.9 s); split 13,080/765/769. Labels = the score MIDI ("self-labeled"), not performance-aligned. HF licence tag cc-by-nc-4.0; all_wav.zip = 14.69 GB single file; all_midi.zip 5.5 MB.
- Official baselines (eval script: onset ±50 ms, offsets ignored, pitch_tolerance=1.0 cent on integer MIDI, octave-invariant over ±16 octaves, est notes trimmed to reference span): test F1 VOCANO 3.352%, Sheet Sage 3.005%, MIR-ST500 (EfficientNet-b0) 5.755%, JDC-STP 5.667% — dominated by label misalignment.
- Dynamic HumTrans (Gupta et al., ANNPR 2024, https://arxiv.org/abs/2410.05455; code https://github.com/shubham-gupta-30/humming_transcription, no licence file): re-derived onsets/offsets from the waveform envelope, kept only clips whose note count matches the score (440/769 test clips, 6,827/13,080 train). Minimal basic-pitch-style CNN + Viterbi-like DP (dummy "silence" state between notes, min note length). Test, onset 50 ms, no offset: octave-invariant F1 Ours .673, MIR-ST500 .604, VOCANO .564, JDC-STP .490, basic_pitch .434, SheetSage .170; octave-AWARE F1 Ours .651, MIR-ST500 .361, VOCANO .341, JDC-STP .286, basic_pitch .268, SheetSage .161. "Notes only" (pitch sequence) octave-aware F1: Ours .817, basic_pitch .432. → large octave-error component for singing-trained models on humming; selection bias toward cleanly articulated clips.


<!-- ===== begin part 02-parts/C-datasets.md ===== -->

# Section 3: Datasets for hum, sing and whistle → notes (Fork C)

_Compiled 2026-10-05. Tags: **[V]** = verified this session against a primary source (dataset page, Zenodo/HF API record, LICENSE/README, paper PDF); **[R]** = recalled and unverified. "Class": **(a)** licence allows commercial use, so it can train a model we ship; **(b)** eval/research only (NC, ND, custom research licence or unclear); **(c)** unavailable or broken right now. Class (a) assumes that training on CC BY / CC BY-SA data and shipping the weights counts as commercial use with attribution, and that ShareAlike *may* be argued to attach to the weights. This is a legal grey area, not legal advice._

## Key takeaways
1. **No public dataset matches Auralize's real condition.** That condition is true amateurs humming, singing or whistling on a laptop or headset mic, *against a click with a count-in*, with note labels aligned to what was actually performed. The closest is **HumTrans** (56 h of hums recorded on participants' own device mics after a 3 s beep, humming along with playback). But its GT is the *prompt MIDI*, which is not time-aligned. Its participants are music students. It is **CC BY-NC 4.0** [V C1–C3]. **We need an owner-recorded test set** (see the last subsection).
2. **Do not use HumTrans's official metric script as-is.** It calls `mir_eval` with `pitch_tolerance=1.0` (±1 cent), which is why the published baselines are 3–7% F1 [V C3, C5]. With standard tolerances on Gupta et al.'s *re-aligned* test subset (440 of 769 clips), octave-aware COnP-style F1 is 0.27–0.65 across systems. Off-the-shelf singing transcribers (VOCANO, MIR-ST500 model, JDC-STP, basic-pitch) lose about 40% relative when octave-aware, so **octave choice on hums is a major error source** [V C3].
3. **Commercially usable (class a) note-annotated data is scarce and small:**
   - vocadito: 40 amateur-ish clips on phone and computer mics, f0 plus 2 note annotations, CC BY 4.0 [V C15, C16]
   - Annotated-VocalSet: professional singers, CC BY 4.0 [V C20]
   - N20EMv2: about 38.9k notes, CC BY-SA 4.0 [V C36]
   - the choral sets: Dagstuhl ChoirSet, ESMUC, Choral Singing Dataset, all CC BY 4.0 [V C30–C33]

   Commercially usable *unlabelled* amateur audio: **MTG-QBH** (118 laptop-mic queries, CC BY 4.0) [V C10] and **SingBAP** (laptop, phone and studio mic of the same takes; 7 beginners; CC BY 4.0) [V C29].
4. **Everything large is NC, ND, custom or unclear, so research and eval only:**
   - HumTrans, CHAD hums, CSD, GTSinger, M4Singer, Opencpop, DALI, MedleyDB: NC/ND [V]
   - DAMP: Smule research licence [V]
   - MLEnd: "Unknown" licence [V]
   - MIR-QBSH, IOACAS, MIR-1K, MIR-ST500: no licence stated [V]
   - Molina: NC and no redistribution [V]
5. **Best humming eval:** HumTrans (corrected test subset; report octave-aware *and* octave-invariant). Add MIR-QBSH and MIR-1K for frame f0 on amateurs (no official host at present). **Best whistling material:** MLEnd (1,801 whistles), but it has **no labels**. No whistling dataset with f0 or note GT exists that I could find, and none for children's singing beyond Molina's 14 clips, which are currently unavailable.
6. **Best amateur note-level eval:** vocadito, which has a human ceiling of COnPOff F = 0.64 and COnP F = 0.74 between its two annotators [V C16]. Molina 2014 (children plus untrained adults, laptop mic) if the authors can supply it.
7. **Rhythm/grid evaluation:**
   - CSD: tempo and time signature metadata, plus audio-aligned notes from a singer who sang along with backing tracks [V C18]
   - HumTrans: score MIDI with BPM 52–156 [V C1]
   - Dagstuhl ChoirSet: manual beat annotations [V C31]
   - DAMP-S-AG: one backing-track MIDI for 17.6k phone performances [V C28]
   - MIR-QBT: 890 amateur tap-onset sequences [V]
8. **Link rot is real.** As of 2026-10-05 [V]:
   - the MIR Lab corpora page (`mirlab.org/dataset/public/`: MIR-QBSH, IOACAS, MIR-1K, MIR-QBT, MIR-ST500 zip) returns 404
   - Molina's site redirects away, and its toolbox archive is not in the Wayback Machine
   - the Opencpop site returns 404

   Wayback copies exist for MIR-QBSH (.rar, 2015), IOACAS (2017), MIR-1K (2023), MIR-QBT and MIR-ST500 annotations (2026-08). Mirror anything we rely on, within its licence.

## Master table

| Dataset | Type | Size | Speakers | Annotation | GT method / alignment | Licence (as stated) | Class | URL |
|---|---|---|---|---|---|---|---|---|
| **HumTrans** (2023/ICASSP'24) | Hum on "da-da-da", along with melody playback, 3 s beep count-in | 14,614 clips, 56.22 h; 14.7 GB | 10 students (5 M/5 F), music majors or instrumentalists; C2–C6 | Note MIDI (from score), split, octave-shift suffixes | **Prompt MIDI** ("self-labeled"); onsets/offsets **not well aligned**. Gupta et al. re-aligned 52% train / 57% test | **CC BY-NC 4.0** (HF card) | b | huggingface.co/datasets/dadinghh2/HumTrans |
| **MIR-QBSH** | Sing **and** hum QBH queries, from song start | 4,431 clips (~8 s) / 48 song MIDIs | Taiwanese students (118 for the 2,797-clip v.) [R] | **Manual frame pitch vectors** (.pv) + song MIDI | PV manual; song MIDI *not* aligned to query | **None stated** | b / c (official URL 404) | mirlab.org/dataset/public (Wayback) |
| **IOACAS-QBH** / ThinkIT | Sing/hum queries | 759 q / 298 MIDIs (ThinkIT: 355 q / 106 MIDIs) | unverified | Song MIDI only | Not aligned; not from song start | Unverified | b / c | MIREX QBSH wiki; Wayback |
| **MTG-QBH** | Sing from memory, with or without lyrics, no reference tone | 118 recs, 11–98 s (~53 min); 223 MB | **17 (9 F/8 M), none-to-amateur**; **laptop mic** | Song ID only | none | **CC BY 4.0** | **a** (audio) | zenodo.org/records/1290712 |
| **Molina 2014** (ISMIR) | Sing | 38 melodies, 1,154 s | **8 children (5–11)** + 13 untrained adults (8 M/5 F; MTG-QBH) | Notes (on/off, pitch in cents) | Manual: 2 experts to agreement | **NC only, no redistribution/modification**; toolbox **GPL-3.0** | b + **c** | atic.uma.es/ismir2014singing (Wayback readme) |
| **vocadito** | Solo sing, 7 languages | 40 excerpts (10–40 s); 58 MB | 28–29 volunteers, varied training; **phone/computer mics** | **f0 + 2 independent note annotations** + lyrics | Tony-assisted manual (pYIN corrected) | **CC BY 4.0** | **a** | zenodo.org/records/5578807 |
| **MIR-ST500** | Pop songs (full mix; separate vocals yourself) | 500 songs; 162,929 notes; ~28.9 h vocal span | Commercial artists | Notes [on, off, pitch] | Manual (14 labellers + 6 verifiers) + auto onset refinement | **No licence file**; audio = YouTube links | b / c | github.com/york135/singing_transcription_ICASSP2021 |
| **CSD** | Children's songs, KR + EN | 200 recs (100 songs × 2 keys); 1.85 GB | 1 female professional | Notes (MIDI), syllables, **tempo + meter** metadata | Manual, fine-tuned to audio | **CC BY-NC-SA 4.0** | b | zenodo.org/records/4785016 |
| **VocalSet** | Techniques (incl. breathy, fry, vibrato, trill), scales/arpeggios | 10.1 h, 3,560 files; ~8 GB | 20 professionals | Technique/vowel/singer labels | – | **CC BY 4.0** | **a** | zenodo.org/records/1442513 |
| **Annotated-VocalSet** (+2023 rev.) | (VocalSet) | 412 MB annotations (2.5 GB with audio) | (VocalSet) | f0, note on/off, transitions, MIDI, lyrics | Method unverified; 2023 manual fixes | **CC BY 4.0** | **a** | zenodo.org/records/7061507 ; /10200775 |
| **GTSinger** (NeurIPS'24) | Sing, 9 languages, 6 techniques (incl. glissando, vibrato, breathy) | 80.59 h; ~54 GB | 20 professionals | Score notes (musicxml, regular durations), phoneme alignment, technique labels | Manual alignment | **CC BY-NC-SA 4.0** + indemnity | b | huggingface.co/datasets/AaronZ345/GTSinger |
| **M4Singer** (NeurIPS'22) | Mandarin pop | 700 songs (~29.8 h [R]) | 20 professionals (SATB) | Score notes + phoneme alignment | Manual | **CC BY-NC-SA 4.0** + indemnity | b | github.com/M4Singer/M4Singer |
| **Opencpop** | Mandarin pop | 100 songs, 3,756 utts, 5.2 h | 1 female professional | Note/phoneme boundaries, MIDI | Manual | **CC BY-NC-ND 4.0** | b (site 404) | wenet.org.cn/opencpop (Wayback) |
| **MLEnd Hums & Whistles** | **Hum + whistle** 8 film/pop tunes | **6,611 files (4,810 hum / 1,801 whistle)**, ~29.8 h; 16.5 GB | **236 amateurs** + demographics | Song + hum/whistle label only | – | **"Unknown"** (Kaggle); loader MIT | b | kaggle.com/datasets/jesusrequena/mlend-hums-and-whistles |
| **CHAD hummings** (ISMIR'23) | Crowd hums (Toloka) | 5,314 files / 693 fragments / 311 songs (~15.8 h) | Crowd amateurs | Aligned to original-song fragments | Automatic | **CC BY-NC 4.0** | b | huggingface.co/datasets/amanteur/CHAD_hummings |
| **MIR-1K** | Karaoke singing, vocal on its own channel | 1,000 clips, 133 min (~1 GB) | **19 amateurs (8 F/11 M)** | **Manual semitone pitch contour** (20 ms hop), unvoiced types, lyrics | Manual | None stated (Zenodo copy restricted) | b / c | mirlab.org (Wayback) ; zenodo.org/records/3532216 |
| **TONAS** | Flamenco a cappella | 72 excerpts (~36 min) | Various | Notes + f0 | Manual | Restricted; none stated | b | zenodo.org/records/1290722 |
| **DAMP-S-AG** | Karaoke singing on **phones**, one song | 17,582 performances; ~18 GB | 17,576 amateurs | Backing-track MIDI only | Weak (karaoke sync) | **Smule Research Data License** (no commercial use, no products) | b | zenodo.org/records/3596940 |
| **SingBAP** (2026) | Sung exercises (known intervals), **hummed "mm" octave glissando**, breathy condition | 14 participants; 11.6 GB | **7 beginners**, 5 intermediate, 2 professionals | CREPE f0 (automatic) + exercise metadata | No note GT | **CC BY 4.0** | **a** | zenodo.org/records/20744738 |
| **Dagstuhl ChoirSet** | Amateur choir, close mics incl. **headset** + larynx | 55.5 min, 81 takes; 5.1 GB | 13 amateurs (mixed) | f0 (pYIN/CREPE, partly validated), score-aligned notes, **manual beats** | Semi-automatic | **CC BY 4.0** | **a** | zenodo.org/records/4618287 |
| **ESMUC Choir** | Choir, close mics | 3 pieces; 2.3 GB | 12 vocal-performance students | Manually corrected f0 + notes | Manual-corrected | **CC BY 4.0** | **a** | zenodo.org/records/5848990 |
| **Choral Singing Dataset** | Unison/choir | 3 pieces × 16 singers; 1.07 GB | 16 choir singers | MIDI scores | Score (not perf.) | **CC BY 4.0** | **a** | zenodo.org/records/2649950 |
| **MedleyDB** pitch subset | Monophonic stems incl. vocals | 103 stems | Professionals | **Manual f0** | Manual | **CC BY-NC-SA**, "non-commercial research use only" | b | zenodo.org/records/2620624 |
| **N20EMv2** (TOMM'24) | Singing + lip video | 157 items, 38,857 notes (~7.6 h); 11.5 GB | Unverified | Notes [on, off, MIDI] | Unverified | **CC BY-SA 4.0** | **a** (SA caveat) | zenodo.org/records/10814703 |
| **SingStyle111** | Multi-style singing (incl. "children" style) | 111 songs, 12.8 h | 8 professionals | **Performance MIDI + score**, phoneme alignment, f0 | – | "freely available for research purposes" | b | shuqid.net/singstyle111 |
| **JVS-MuSiC** | Japanese children's songs | 100 singers × 2 songs; 0.6 GB | 100 (JVS speakers) | Key/tempo tags, Melodyne projects | – | Research/personal only; tags CC BY-SA 4.0 | b | sites.google.com/site/shinnosuketakamichi/research-topics/jvs_music |
| **LM-SSD** (larynx-mic) | Sing + guitar | 3.5 h; 5.9 GB | 4 amateurs | Unverified | – | **CC BY 4.0** | **a** | zenodo.org/records/20287765 |
| **DALI** | Pop (YouTube audio) | ~5.4k songs [R] | Professionals | Notes + lyrics | **Automatic** alignment | **CC BY-NC-SA 4.0** (non-commercial research) | b | github.com/gabolsgabs/DALI |
| **MIR-QBT** | **Tapping** (rhythm only) | 890 queries / 136 MIDIs; 27 MB | Students [R] | **Manual tap onsets (ms)** | Manual | None stated | b | mirlab.org (Wayback) |
| HSD (2022) | Pop (YouTube) | 68 songs | Professionals | Notes + lyrics | Score-initialised + manual | Unverified | b / c | arxiv.org/abs/2209.15640 |
| Vocal Imitation Set / VocalSketch | Vocal imitations of *sounds* | Thousands of clips | Crowd | Class labels | – | **CC BY 4.0** | a | zenodo.org/records/1340763 ; /13862 |


## Per-dataset notes

### HumTrans (Liu, Li, Li, Shan — Tencent ARC; arXiv 2309.09623, 2023; published at ICASSP 2024 [V C49])
- **Content** [V C1]: solely hummed melodies, sung on the syllable "Da-Da-Da" (so every note has a consonant onset; this matters because it is *easier* than true closed-mouth "mmm" humming). 500 compositions of different genres and languages, cut into 1000 melody segments (1–4 per piece). Rests were inserted so singers could breathe.
- **Size** [V C1, C2]: 14,614 wav files, 56.22 h, 44.1 kHz. Clips are 4.9–29.9 s (mean 13.9 s). Official split 13,080 / 765 / 769 (train/valid/test, random 90:5:5). On HF, `all_wav.zip` is 14.69 GB and `all_midi.zip` is 5.5 MB.
- **Speakers** [V C1]: 10 college students (5 M, 5 F), "either music majors or proficient in playing at least one musical instrument". They are *trained-ish*, not true amateurs. Combined range is C2–C6, mostly MIDI 57–69 (A3–A4). The filename suffix `_D`, `_DD` (and `_U`) means the singer transposed down one or two octaves (or up) from the prompt. Tempi run 52–156 BPM.
- **Recording** [V C1]: the participant's own device built-in mic via a web recorder; a 3 s beep count-in, then they hummed *along with the prompt melody played over headphones*. Files with DNSMOS < 2.8 were dropped, and participants re-recorded takes they felt were out of tune or off rhythm. This is closer to "laptop mic in a room" than most corpora, a plus for Auralize.
- **Ground truth** [V C1, C3]: the **prompt MIDI** (MuseScore 4 export of web-sourced sheet music), called "self-labeled, eliminating the need for additional manual annotation". It is *not* a transcription of what was hummed. Timing is only as good as the singer's synchronisation with the played melody. Gupta et al. (Dynamic HumTrans, 2024) found the "ground truth onsets and offsets are not well aligned". Their envelope heuristic re-derived onsets and offsets, keeping only clips where the detected note count matched the MIDI note count: 6,827 of 13,080 train clips (52.2%) and 440 of 769 test clips (57%) [V C3]. The corrected onsets/offsets are in their GitHub repo (`heurestic_filtered_onsets_offsets/`, `corrected_onsets_using_librosa/`), which has **no licence file** [V C4]. The octave suffixes mean pitch labels must be octave-shifted per file.
- **Official metric caveat** [V C2, C3]: the official `calc_transcription_eval_metric.py` calls `mir_eval.transcription.precision_recall_f1_overlap` with `pitch_tolerance = 1.0` (i.e. **±1 cent**, versus the 50-cent default) and `offset_ratio=None`, and takes the best octave shift. This explains the absurdly low official baselines (test F1: VOCANO 3.35, Sheet Sage 3.01, MIR-ST500 5.76, JDC-STP 5.67, apparently in %). Under 50 ms onset and default pitch tolerance on the corrected test subset, Gupta et al. report octave-invariant Note+Onset F1 of 0.673 (theirs), 0.604 (MIR-ST500 model), 0.564 (VOCANO), 0.490 (JDC-STP), 0.434 (basic-pitch) and 0.170 (Sheet Sage). Octave-aware F1 is 0.651, 0.361, 0.341, 0.286, 0.268 and 0.161 respectively [V C3]. Off-the-shelf singing transcribers therefore lose about 40% relative when octave-aware, mainly from octave confusion on hums.
- **Licence** [V C2]: HF dataset card `license: cc-by-nc-4.0`. The repo `shansongliu/HumTrans` (eval code and baseline MIDIs) has no licence file [V C5]. Last HF update was 2023-09-26. A mirror, `jax321/HumTrans2` (2026-09-16), is also CC BY-NC 4.0.
- **Class (b)**: eval/research only, and the largest humming corpus. Good for note-level humming eval (octave-aware and octave-invariant), large-scale pre-training experiments (research only), register coverage (C2–C6, M/F) and tempo coverage. For rhythm it is usable *only* via the corrected subset, or after re-aligning the MIDI to audio (e.g. DTW of the MIDI against the pYIN f0). Its grid is known (the MIDI comes from a score with a BPM), which makes it one of the few corpora where **quantised score-level targets** exist for hums.

### MIR-QBSH (Roger Jang, MIR Lab, NTHU/NTU Taiwan; MIREX QBSH 2006–2019)
- **Content** [V C6, C7]: sung *and* hummed queries of 48 songs (children's/folk/pop; 23 of the 48 are Mandarin songs, covering 2,469 clips [V C9]). "All queries are from the beginning of references." MIREX 2006 used 2,797 queries; the later version has **4,431 queries plus 48 ground-truth MIDIs** [V C6]. Clips are about 8 s, recorded by students on Jang's audio-signal-processing course; reported as 8 kHz, 8-bit, 118 subjects for the 2,797-clip version [R, from secondary sources only].
- **Annotation** [V C6, C7]: manually labelled **pitch vectors** (`.pv`; frame size 256 samples at 8 kHz, so about 32 ms hop with no overlap [R]), "Manually labeled pitch for each recording". MIREX 2006 also distributed per-query MIDI "transcribing the pitch vectors" [V C7]. The *song-level* ground truth is the reference MIDI of the song, **not a note transcription of what the singer actually did** (tempo, key and rhythm differ per singer; only the start is anchored).
- **Good for**: frame-level f0 evaluation on amateur singing and humming at telephone-band quality (8 kHz is a hard, low-fidelity case), voicing detection, and QBH-style melodic contour matching. **Not** a note-level onset/offset GT and no rhythm grid. It *could* be turned into one by aligning the reference MIDI to each `.pv` (DTW), but that is semi-automatic.
- **Availability** [V C8]: the official listing `http://mirlab.org/dataset/public/` (MIR-QBSH.zip, MIR-1K.zip, MIR-QBT.zip, MIR-ST500_20201014.zip …) returned **HTTP 404 on 2026-10-05**, although Wayback captures show it live through 2026-06/08. Wayback holds `mir-qbsh-corpus.rar` (2015 capture, ~116 MB) and `IOACAS_QBH.rar` (2017, ~115 MB).
- **Licence**: **no licence or terms statement on the dataset listing page** (current or archived) [V C8]. README terms are unverified (I could not unpack the .rar, having no unrar tool). Treat as **(b) research/eval only, unclear licence**, and currently (c) from the official URL.
- **Related**: **MIR-QBT** (query-by-tapping; "IOI (inter onset interval) detection") is also on the MIR Lab list [V C8]. It is a potentially useful *rhythm-only* amateur-tapping corpus, though I did not verify its contents.

### IOACAS-QBH and ThinkIT (Institute of Acoustics, Chinese Academy of Sciences; MIREX QBSH)
- [V C6, C7]: the **IOACAS** corpus has "759 queries and 298 monophonic ground-truth MIDI files … no 'singing from beginning' guarantee". The **ThinkIT** corpus has "355 queries and 106 monophonic ground-truth midi files" (MIREX 2007/2008 wiki). The MIREX 2019 page also lists 106 IOACAS MIDIs in the database, so the counts are inconsistent across MIREX pages.
- Ground truth is the song MIDI only (no frame or note GT of the query). Queries were recorded at 8 kHz/16-bit per the MIREX contribution format [V C6] (whether IOACAS itself is 8 kHz is unverified).
- **Licence**: unverified (none stated on MIREX pages). The official download link (mirlab.org) is 404 and the Wayback copy is from 2017 [V C8]. **Class (b)/(c)**. Useful only for QBH retrieval or contour evaluation, not for note transcription.

### MTG-QBH (Salamon, Serrà, Gómez 2012/2013; MTG-UPF)
- [V C10]: **118 recordings of sung melodies by 17 subjects (9 F, 8 M), "musical experience ranged from none at all to amateur musicians"**. Sung "with or without lyrics", from memory ("did not listen to the original songs before recording"), "a capella without any accompaniment nor reference tone", recorded on "a basic laptop microphone and no post-processing". Clips run 11–98 s (mean 26.8 s); 44.1 kHz/16-bit mono WAV. Includes metadata (which song each query is) but **no f0 or note annotations**. The original songs are not included.
- **Licence** [V C10]: Zenodo record 10.5281/zenodo.1290712, **CC BY 4.0**, open access, 223 MB zip, v1.0 (published 2012-11-13, record updated 2020-01-24).
- **Class (a)** for audio: commercial use allowed with attribution (ship-safe for training *if we annotate it ourselves*). The audio is the closest public analogue to Auralize's real use case (untrained, laptop mic, no reference tone, so absolute tuning drift is present). Note that 24 of these files, with Molina's annotations, form the adult half of the Molina dataset (below), but Molina's annotations carry NC terms.

### Molina et al. 2014: "Evaluation Framework for Automatic Singing Transcription" (ISMIR 2014, Univ. Málaga ATIC)
- **Content** [V C11 readme]: 38 melodies with manual note-level GT. (a) **14 traditional children's songs (557 s) sung by 8 children aged 5–11** (ATIC recordings). (b) 13 pop melodies (315 s) by 8 **untrained adult male** singers. (c) 11 pop melodies (281 s) by 5 **untrained adult female** singers. Parts (b) and (c) are taken from MTG-QBH (laptop mic), so the total is about 19 min.
- **Annotation** [V C12, paper]: a baseline transcriber's output was corrected by an expert musician (10+ years of training), then checked by a second expert (7 years) until both agreed. Corrections were made while listening to the synthesised transcription and the original audio together. The rules are explicit. Pitch scoops and vibrato are *not* separate notes, and portamento does not create an extra note. Onsets go at the start of voiced segments and at each clear change of pitch or phoneme. For /l m n/ + vowel, the onset is at the vowel. **Pitch is annotated in cents, as perceived, so each note's tuning deviation is kept**. The recordings "are not clean and some background noise is present", with "pitch and the loudness … unstable". The total is 1,154 s. This is the reference set that introduced the **COnPOff / COnP / COn** measures (plus split, merged, spurious and non-detected note categories) [V C12].
- **Licence** [V C11]: the dataset part says "All the .WAV files provided, transcriptions and all the annotations are offered **free of charge for non-commercial use only. You can not redistribute it nor modify them.**" The evaluation toolbox (MATLAB CommandLineTool + GUI) is **GPL-3.0** ("For commercial use of this toolbox, please contact the authors").
- **Availability** [V C11]: the original page `http://www.atic.uma.es/ismir2014singing/` now redirects to the ATIC group homepage. The package `EvaluationFramework_ISMIR2014.rar` is **not in the Wayback Machine**; only `readme.txt`, `MTGQBH_renaming.m`, the paper and the poster are archived. **Class (b) + (c)**: eval-only terms and currently unavailable. Ask the authors, or re-annotate the 24 MTG-QBH clips ourselves (that audio is CC BY 4.0). It remains highly relevant because it is the only public note-GT set with *children* and *untrained adults on laptop mics*.

### CHAD — Covers and Hummings Aligned Dataset (Amatov et al., ISMIR 2023)
- [V C13, C14]: the humming part **H** was crowdsourced via Yandex.Toloka. The HF subset has **5,314 humming wav files in 693 fragments from 311 songs**; the paper reports 5,164 hummings and 15.83 h of humming fragments, 4–20 s each (mean 11.06 s). The rest of CHAD (270 h of "singing/humming" plus 51 h of original fragments) is mostly *cover-song* fragments mined from YouTube, with only IDs and timestamps distributed.
- **Annotation**: hums are *time-aligned to original-song audio fragments* (a group of the same fragment). There are **no note or f0 labels**.
- **Licence** [V C14]: HF `amanteur/CHAD_hummings`, **cc-by-nc-4.0** (last modified 2023-10-08); the metadata and download script are on GitHub `amanteur/CHAD`. **Class (b)**. Good for robustness tests on real crowd-device hums (varied mics and noise, real amateurs), and for self-supervised or consistency checks. Not for supervised note eval.

### vocadito (Bittner, Pasalo, Bosch, Meseguer-Brocal, Rubinstein — Spotify/IRCAM, 2021)
- **Content** [V C15, C16]: 40 short excerpts (10–40 s) of solo monophonic singing in 7 languages (17 English, 10 French, 6 Tagalog, plus Catalan/Valencian, Spanish, Mandarin, Hawaiian, and 1 sung on "la"). From 28 volunteers (the paper says 29 unique singers in its statistics) "with varying singing experience". **"many of the recordings are from cell phone or computer microphones"**. Converted to 44.1 kHz/16-bit mono. Covers bass, tenor and alto well, with few soprano tracks.
- **Annotation** [V C16]: frame f0 (pYIN in Tony, then manually corrected), **two independent note annotations** (Tony-assisted, by different musicians, "notes they would play if they had to reproduce it on the piano"; continuous pitch allowed because singers were not at A440), lyrics (untimed) and metadata.
- **Key numbers** [V C16]: *inter-annotator* agreement F (COnPOff) = 0.64 mean (min 0.34, max 0.88) and Fno (COnP) = 0.74. This is effectively the human ceiling for COnPOff on amateur singing. Naive "round f0 to nearest semitone" notes score F 0.20 and Fno 0.38. VOCANO scores F 0.50 and Fno 0.64 (A_max). CREPE scores RPA 0.98, RCA 0.98, voicing recall 0.89 and voicing false alarm 0.31.
- **Licence** [V C15]: Zenodo 10.5281/zenodo.5578807, **CC BY 4.0**, 58.5 MB zip (published 2021-10-11); a loader is in `mirdata`. **Class (a)**: commercial use permitted with attribution. It is tiny, so better as **eval** (frame f0 and notes, with multi-annotator tolerance) than as training data. The best small public match to "amateur on a phone or laptop mic".

### MIR-ST500 (Wang & Jang, ICASSP 2021; NTU MIR Lab)
- **Content** [V C17]: 500 (mostly Mandarin) **pop songs as full polyphonic mixes**; vocal-part note labels as `[onset, offset, pitch]`. Train #1–400, test #401–500. Labelled by 14 labellers and checked by 6 verifiers (per-song IDs in `metadata.csv`); `adjust_onset/` holds code that refined onset labels automatically. By my count from `MIR-ST500_corrected.json` [V, computed]: **162,929 notes**, about **28.9 h** of vocal span, pitch MIDI 29–83 (median 62), median note length 0.34 s.
- **Audio** [V C17]: **YouTube links only** (`MIR-ST500_link.json`, plus a `get_youtube.py` that moved to yt-dlp in 2026-03). Dead links are expected; the author holds a cache and grants access by e-mail at his discretion. Inputs need source separation (Spleeter in their pipeline).
- **Licence**: the repo has **no licence file** [V C17], and the audio is commercial recordings. **Class (b)/(c)**. Useful as the standard *trained-singer, polyphonic* note-level benchmark (COn/COnP/COnPOff) and pretraining source (research only). Little direct relevance to solo amateur hums; its value is a comparable number against published systems. The annotation zip on mirlab.org is 404 now; GitHub is authoritative.

### Children's Song Dataset — CSD (Choi, Kim, Park, Yong, Nam — KAIST, 2020/21)
- [V C18]: **50 Korean + 50 English children's songs, sung by one Korean female professional pop singer, each in two keys, giving 200 recordings**. Recorded in a soundproof room in a deliberately "plain" style, singing along with backing tracks. Takes were comped from 3–4 per song. 44.1 kHz/16-bit.
- **Annotation** [V C18]: monophonic MIDI with **onsets and offsets manually fine-tuned to the audio** (syllable-aligned), syllable/phoneme lyrics, and CSV of note and syllable timings. The rules are spelled out: pitch scoops are included in the note, the end of the syllable is the offset, vibrato counts as one note, and a melisma is split into notes. `metadata.json` has **tempo and time signature** for each song.
- **Licence** [V C18]: Zenodo 10.5281/zenodo.4785016, **CC BY-NC-SA 4.0**, 1.85 GB (v1.0, 2021-05-25). **Class (b)**. It is *excellent for rhythm/quantisation evaluation*: a known tempo and meter, near-score timing, and audio-aligned notes. That makes it the closest public analogue of "sung against the project tempo". It is a single pro singer with no amateur variability, and it is in `mirdata` [R].

### VocalSet (Wilkins, Seetharaman, Wahl, Pardo — Northwestern, ISMIR 2018) and Annotated-VocalSet
- **VocalSet** [V C19]: 10.1 h of a cappella singing by **20 professional singers**. The paper record says 11 M/9 F, while the data record says 9 M/11 F (inconsistent). Covers 17 techniques, among them vibrato, straight, breathy, vocal fry, trill, belt and lip trill [R for the full list], on 5 vowels, as scales, arpeggios, long tones and excerpts, with 3,560 files. Labels are technique, singer and vowel only. Zenodo 10.5281/zenodo.1442513 (v1.2), **CC BY 4.0**, about 6.0 GB (`VocalSet1-2.zip`) plus 2.1 GB (`VocalSet11.zip`).
- **Annotated-VocalSet** [V C20]: Faghih & Timoney 2022 (Applied Sciences 12(18):9257). Adds f0 contour, note onset/offset, inter-note transitions, note f0, MIDI pitch and lyrics. Zenodo 10.5281/zenodo.7061507, **CC BY 4.0**, 412 MB. A 2023 revision by Donaher (10.5281/zenodo.10200775, CC BY 4.0, 2.49 GB, VocalSet + corrected annotations) fixes missing files and notes. The annotation procedure is unverified (the MDPI page returned 403).
- **Class (a)**: CC BY 4.0, so both may be used to train shipped models (with attribution). Good for **robustness to technique**: breathy, fry, vibrato and trill give stress tests for f0 and segmentation. Scales and arpeggios give clean, regular rhythm for onset tests. These are professional voices, though.

### GTSinger (Zhang et al., Zhejiang Univ., NeurIPS 2024 D&B)
- [V C21]: **80.59 h, 20 professional singers, 9 languages** (zh, en, ja, ko, ru, es, fr, de, it), all four vocal ranges, studio-recorded. **Controlled comparisons of six techniques (mixed voice, falsetto, breathy, pharyngeal, vibrato, glissando)** with phoneme-level technique labels. **"Realistic music scores" with regular note durations** (musicxml), manual phoneme alignment (TextGrid), style labels and 16.16 h of paired speech. 2025-02 update: refined annotations for 7 of 9 languages.
- **Licence** [V C21]: `dataset_license.md` is **CC BY-NC-SA 4.0** plus an indemnity and "authorised by employer" agreement. HF `AaronZ345/GTSinger` is about 54.2 GB (last modified 2025-07-24); there is also Google Drive. **Class (b)**. Useful for testing glissando and vibrato handling against score-level notes, and register coverage (soprano to bass). The score notes are "regular durations", i.e. already quantised, but with alignment, so it gives *score-like* targets.

### M4Singer (Zhang et al., Zhejiang Univ./Huawei, NeurIPS 2022 D&B)
- [V C22]: **20 professional singers (SATB), 700 Chinese pop songs**, studio. "Elaborately annotated musical scores" (manually composed), with phoneme alignment. The total is ~29.8 h [R].
- **Licence** [V C22]: `dataset_license.md` says "**CC BY-NC-SA 4.0 (NonCommercial!)**" plus indemnity and authorisation clauses. Download is a Google Drive link in the README (repo last pushed 2022-12-29). **Class (b)**. Pro Mandarin singing with notes; secondary for Auralize (register coverage and pretraining research).

### Opencpop (Wang et al., Interspeech 2022)
- [V C23]: 100 Mandarin pop songs by **one professional female singer**, studio, 44.1 kHz. 3,756 utterances, ~5.2 h. Annotated with "utterance/note/phoneme boundaries and pitch types" (MIDI note per phoneme).
- **Licence** [V C23, archived licence page]: "available to download for **non-commercial purposes under a CC BY-NC-ND 4.0** License … If want to use it commercially, you are welcome to contact us". Access is via a Google Form and an e-mailed link. **The website `wenet.org.cn/opencpop/` returned 404 on 2026-10-05**, though Wayback has a 2025 capture. **Class (b)** (ND, so we cannot redistribute modified annotations).

### MLEnd Hums and Whistles (Queen Mary Univ. of London, 2022)
- [V C24, C25]: **6,611 recordings: 4,810 hums and 1,801 whistles**, of 8 well-known film/pop tunes (Potter, StarWars, Panther, Rain, Hakuna, Mamma, Showman, Frozen). Made by **236 interpreters** (students and "people like you and me"), with demographics (languages, nationality). HumTrans tallies it at 29.77 h [V C1]. Crowd-recorded on personal devices [R]. Kaggle total is 16.5 GB (v8, 2022-04-22); also downloadable via `pip install mlend`.
- **Annotation**: song label and interpretation type (hum or whistle) only. **No f0 or notes.** The melodies are copyrighted tunes, but the hums themselves are the participants' recordings.
- **Licence**: Kaggle shows **"Unknown"** [V C24]; the GitHub repo `MLEndDatasets/HumsAndWhistles` has no licence file [V]. The `mlend` loader package is MIT [V]. **Class (b)** (unclear). This is **the only sizeable public whistling corpus I found**, so it is the best source for whistle f0/note robustness tests, but GT notes would have to be created by us (e.g. Tony-assisted annotation of a subset for internal eval).

### MIR-1K (Hsu & Jang, NTHU MIR Lab, 2009/2010)
- [V C26]: **1,000 clips (4–13 s; 133 min total) from 110 Chinese karaoke pop songs, sung by 19 lab members (8 F, 11 M), "Most of the singers are amateur and do not have professional music training"**. Voice and accompaniment are on separate stereo channels (16 kHz [R]). **Manual pitch contours in semitones** (40 ms frames, 20 ms hop), unvoiced-frame types (stop, fricative/affricate, /h/, inhale), lyrics and vocal/non-vocal segments, plus spoken versions of the lyrics.
- **Availability/licence**: the official mirlab.org link is 404 (2026-10-05). The Wayback has `MIR-1K.zip` (2023, ~1.02 GB) [V C8]. A Zenodo re-upload (10.5281/zenodo.3532216, by a third party) is **restricted, with no licence** [V C26]. No licence statement found. **Class (b)**. Good for **frame-f0 eval on amateur singers** (isolated vocal channel) and unvoiced/breath detection. Not note-level.

### TONAS (COFLA / MTG-UPF, 2013)
- [V C27]: 72 a cappella flamenco excerpts (16 Deblas, 36 Martinete 1, 20 Martinete 2), about 30 s average. Varied singers and recording conditions, including percussion, clapping, background voices and noise. **Manual melodic (note) transcriptions** by the COFLA team and C. López-Gómez, plus f0 (per vocadito's table [V C16]).
- **Licence/access** [V C27]: Zenodo 10.5281/zenodo.1290722, **restricted access (request), no licence stated**. **Class (b)**. A melismatic and microtonal stress test only, far from Auralize's users.

### DAMP-S-AG: Digital Archive of Mobile Performances, Smule "Amazing Grace" (Smule/Stanford CCRMA, 2015)
- [V C28]: **17,582 solo performances from 17,576 different singers** of *one* song (Amazing Grace), sung on the Smule karaoke app on **mobile devices**, "singers varying in age, gender, geographic location". It ships the backing track (m4a) and **the backing-track MIDI**. Vocals are .m4a, about 18 GB; Zenodo record 10.5281/zenodo.3596940 (v1.0.0).
- **GT**: none per performance. Everyone sang against the *same* backing track and tempo, so the reference MIDI is an *approximate* time-aligned melody target (karaoke singers drift and ornament, and some transpose an octave). Treat it as weak labels.
- **Licence** [V C28 LICENSE.txt]: Smule Research Data License Agreement, which bars any "commercial purpose", incorporating the data "into any product or application", and redistribution. Zenodo tags it `other-nc`. **Class (b)**. The largest public *amateur-on-a-phone* singing corpus with a fixed tempo grid. Useful for zero-shot robustness, octave-choice statistics and tuning-drift statistics in research only. The DAMP family has more sets (e.g. DAMP-MVP, restricted) [V, Zenodo search].

### SingBAP (Häärä & Ramírez-Meléndez, MTG-UPF; Zenodo 2026-06-18)
- [V C29]: **14 participants: 7 inexperienced, 5 intermediate, 2 professional**. Each performance was captured **simultaneously by a 2017 MacBook Air built-in mic, an iPhone 14 Pro mic and a Behringer C-3 condenser**, in a UPF studio room, along with video, EMG, EEG and respiration. The exercises have *known interval patterns*: triad 1–3–5–3–1 on "ma-me-mi-mo-muu"; vowel scale 1–2–1–3–1–5–3–1; legato 1–3–5–8–7–5–4–2–1 on "ruu"; and an **octave glissando on a hummed "mm"**. Each was repeated over several reference pitches, in natural and **directed breathy** phonation. Inexperienced singers were recorded both before and after a short lesson.
- **Annotation**: f0 from CREPE (automatic, *not* GT) and Essentia/openSMILE features. There are no note labels, but targets are implied by the exercise pattern plus the reference pitch.
- **Licence** [V C29]: **CC BY 4.0**, 11.6 GB (v1.0.0). **Class (a)**. A **unique asset for mic-robustness evaluation**: the same take on laptop, phone and studio mics, beginners included, plus breathy and hummed glissando. Note-level GT would need light annotation (the interval patterns make it cheap).

### Dagstuhl ChoirSet (Rosenzweig et al., TISMIR 2020)
- [V C30, C31]: an **amateur vocal ensemble of 13 singers** ("from singers who had never sung in a choir before to a professional singer"). Two pieces (Bruckner *Locus Iste*, Hristov *Tebe Poem*) plus vocal exercises, in full-choir and quartet settings: 55 min 30 s over 81 takes. Per-singer **dynamic, headset (DPA 4066F) and larynx mics**, plus a stereo room mic. Annotations: **f0 from pYIN and CREPE** (automatic; manually validated only for 2 quartet recordings, from larynx-mic signals), **score-aligned MIDI notes** (onset, offset, pitch) and **manual beat annotations** (Sonic Visualiser tap-along, then refined).
- **Licence** [V C30]: Zenodo 10.5281/zenodo.4618287, **CC BY 4.0**, 5.1 GB (v1.2.3). **Class (a)**. Choral bleed on the close mics, but useful for amateur intonation and drift, headset-mic f0, and *beat-referenced* note timing.

### ESMUC Choir Dataset (Cuesta, UPF, 2022) and Choral Singing Dataset (Cuesta et al., ICMPC 2018)
- **ESMUC** [V C32]: 12 singers (undergraduate vocal-performance students), SATB, close-up mic per voice plus two room mics, three pieces (Schütz, Haydn, Heiller). **Manually corrected f0 contours and notes**. **CC BY 4.0**, 2.3 GB. **Class (a)**.
- **Choral Singing Dataset** [V C33]: 16 singers of the Anton Bruckner Choir (Barcelona), recorded in groups of four with individual cardioid close mics. Three pieces (Locus Iste, Niño Dios, El Rossinyol) with associated **MIDI files**. Singers followed a conductor video and could hear a **piano reference over headphones**. **CC BY 4.0**, 1.07 GB. **Class (a)**.
- Both are trained choral voices with bleed. They are mainly useful as permissively licensed *f0 and note training data* (a rare thing), less as amateur eval.

### MedleyDB (Bittner et al., ISMIR 2014) — Pitch Tracking / Melody subsets
- [V C34, C35]: the pitch-tracking subset has **103 solo monophonic stems with manually annotated f0** (including vocal stems). MedleyDB is "offered free of charge for **non-commercial research use only**". Each song is under **CC BY-NC-SA**, and access is by Zenodo permission request. **Class (b)**. A standard frame-f0 benchmark for vocals (professional studio stems).

### N20EM and N20EMv2 (Gu, Ou, Ong, Wang — NUS)
- **N20EMv2** [V C36]: audio plus lip video for "automatic music transcription from multimodal singing" (TOMM 2024). From `annotations.json` [V, computed]: **157 items (123 train / 16 valid / 18 test), 38,857 notes `[onset, offset, MIDI]`**, about 7.6 h of annotated span, pitch MIDI 40–73 (median 59). Zenodo 10.5281/zenodo.10814703, **CC BY-SA 4.0**, 11.5 GB. Code `guxm2021/SVT_SpeechBrain` is **Apache-2.0** [V]. Singer count, demographics, recording conditions and annotation procedure are unverified.
- **N20EM (v1)** [V C37]: audio, video and IMU for lyric transcription. **CC BY-NC-SA 4.0**, with "Commercial usage is strictly prohibited" (5.5 GB). Class (b).
- **N20EMv2 is class (a)**: CC BY-SA allows commercial use. Caveat: ShareAlike may be argued to attach to models trained on it (legally unsettled), so prefer it for eval or treat shipped weights as BY-SA. It is one of very few *note-annotated, commercially usable* solo-singing sets.

### SingStyle111 (Dai, Wu, Chen, Huang, Dannenberg — CMU, ISMIR 2023)
- [V C38]: **111 songs, 8 professional singers, 12.8 h**, English/Chinese/Italian, styles including bel canto, Chinese folk, pop, jazz and "children". Studio-dry mono at 44.1 kHz. Phrase-segmented, with lyrics, **performance MIDI** and scores with phoneme-level alignment, plus extracted f0 and loudness. The abstract says "freely available for research purposes". Download is via https://shuqid.net/singstyle111 (a Wix page whose terms I could not render). **Class (b)** (research-only per the abstract; exact licence unverified). Useful because it has *both* performance MIDI and score, i.e. expressive versus quantised targets.

### JVS-MuSiC (Tamaru, Takamichi, Tanji, Saruwatari — U. Tokyo, 2020)
- [V C39]: **100 singers** (the JVS speech-corpus speakers, i.e. not necessarily trained singers [R]). Each sings a common Japanese children's song ("katatsumuri"), with per-singer and cross-singer pitch- and tempo-normalised versions and the **Melodyne project files** used, plus one other children's song. Studio, 24 kHz, 0.6 GB on Google Drive, with key and tempo tags.
- **Terms** [V C39]: tags are CC BY-SA 4.0. Audio and Melodyne files are for academic research, non-commercial research ("including research conducted within commercial organizations") and personal use, with no redistribution. Commercial licences are offered separately. **Class (b)**. Interesting as **100 voices on one melody**, for octave/register choice and tuning-drift tests.

### Larynx Microphone Singer-Songwriter Dataset (Schwär et al., TISMIR 2024)
- [V C40]: over 3.5 h of popular songs by **4 amateur singers** with guitar; larynx mic plus clean close-up vocal mic plus guitar mics. **CC BY 4.0**, 5.9 GB. **Class (a)**. A larynx-mic track is a near-crosstalk-free f0 reference. Annotations are unverified.

### DALI v1/v2 (Meseguer-Brocal, Cohen-Hadria, Peeters — IRCAM, ISMIR 2018)
- [V C41]: a large set (5,358 songs in v1.0 [R]) of **automatically aligned** karaoke-style vocal notes and lyrics, with audio via YouTube. LICENSE.md is **CC BY-NC-SA 4.0**, and COPYRIGHT.txt says "free of charge for **non-commercial research use only**". **Class (b)**. Weak-label pretraining (research only). vocadito's authors call it unsuitable for evaluation [V C16].

### HSD — Hierarchical Singing annotation Dataset (2022)
- [V C42 abstract]: 68 YouTube pop songs. Note onset/offset/pitch/duration/lyric in an enhanced LRC format, made in two stages (score and lyrics-derived initial labels, then manual calibration against audio). Licence and availability unverified, audio YouTube. **Class (b)/(c)**.

### MIR-QBT (Roger Jang, MIR Lab) — query by *tapping*
- [V, downloaded and inspected from the Wayback copy C8]: **890 tapped queries** (8 kHz/8-bit mono wav) with **human-labelled tap onset times (ms)**, plus **136 reference MIDIs**. "All the queries start at the beginning of the reference midi files." The readme has **no licence statement**. **Class (b)**. A small amateur *rhythm-performance* corpus: it gives distributions of how non-musicians deviate in IOI from the notated rhythm, useful for tuning a quantiser's timing-noise model. It has no count-in or click, so it is not a perfect match.

### Others checked (lower relevance)
- **Vocal Imitation Set v1.1.3** (CC BY 4.0) [V C43], **Fine-grained Vocal Imitation Set** (763 imitations of 108 sound events, CC BY 4.0) [V C43] and **VocalSketch** (v1.0.4 CC BY 4.0; v1.1.2 "other-open") [V C43]: vocal imitations of *sound events*, not melodies. Class (a). More relevant to the Replicate/beatbox research tracks.
- **URSing** (Univ. Rochester; isolated solo vocals plus mix plus video; CC BY 4.0; 16.8 GB) [V C44]: no note labels found. Class (a) audio.
- **NUS-48E** (NUS sung and spoken lyrics; 12 singers × 4 songs, phoneme labels, no notes [R]): the original NUS page is gone (404) [V]. An anonymous 2026 Zenodo upload (10.5281/zenodo.19595152, creator "None") labels it CC BY 4.0 [V], which is **not authoritative**. Treat as (b)/unverified.
- **PopCS** (DiffSinger; Mandarin, single female singer, f0-oriented [R]): the download location and licence are not stated in the DiffSinger docs [V C45]. (b)/unverified.
- **Kiritan / Ofuton P / PJS** and other Japanese single-singer SVS corpora: custom terms, single professional singers [R], not verified. Low relevance.
- **Hum2Song (Zalo AI Challenge 2021)**: a Vietnamese QBH humming competition set, referenced by arXiv:2410.20352 [V C46]. Availability and licence unverified; probably competition-only. **(c)**.
- **AudioSet "Humming" and "Whistling" classes**: YouTube clips with weak labels (HumTrans counts AudioSet humming at about 1.2 h [V C1]). Labels are CC BY 4.0 [R]; audio is YouTube-only. Class (b)/(c); negligible value for notes.
- **SOLEA** ("Singing Onset Labels Extracted Automatically"; Fernández, Kirchhoff, Grosche, Serra, SMC 2025): an automatically score-aligned singing-onset dataset whose release the authors "plan" [V C47]. Release status unverified.
- **Seattle Singing Accuracy Protocol** (OSF aynmv): the project holds only the *stimuli* (model-voice prompts, 284 wavs) and MATLAB code, **not participants' recordings** [V C48]. Not a dataset of amateur singing.
- **Children's singing**: apart from Molina's 14 child recordings (currently unavailable), **I found no public, annotated corpus of children singing**. CSD is an adult professional singing children's songs. DAMP may contain children, but ages are not labelled [R].
- **Whistling**: apart from **MLEnd (1,801 whistles, no notes)** I found no whistling-melody dataset (arXiv, Zenodo and HF searches returned only dolphin/bird whistles) [V]. Whistle GT must be self-made.

## Recommended eval sets and training sets for Auralize

### Evaluation (research-licensed data is fine, since nothing ships)
| Purpose | Use | Notes |
|---|---|---|
| **Note-level, amateur singing** | **vocadito** (40 tracks; score against both annotators and report A1, A2 and A_max as its authors recommend) | Human ceiling: COnPOff F = 0.64, COnP F = 0.74 [V C16]. Phone/laptop mics. CC BY 4.0, so it can also sit in CI. |
| **Note-level, humming** | **HumTrans test**: Gupta et al.'s re-aligned 440-clip subset with *standard* `mir_eval` tolerances (50 ms onset, 50 cents, offset ratio 0.2 for COnPOff), **octave-aware and octave-invariant** | Do not use the official ±1-cent script. Map the `_D/_DD/_U` suffixes to octave shifts. Also report "Notes only" (pitch sequence ignoring timing, e.g. edit distance), because the GT timing is from the prompt. |
| **Note-level, untrained adults + children** | **Molina 2014** (request from the authors; NC) | It defined COn/COnP/COnPOff plus the split/merge/spurious error breakdown. Use its error categories in our reports even if we cannot get the data. |
| **Frame f0 on amateurs** | **MIR-1K** (manual semitone contours, isolated vocal channel) and **MIR-QBSH** pitch vectors (8 kHz sing + hum; Wayback copy), plus vocadito f0 | Report RPA, RCA (50 cents), octave-error rate and voicing recall / false alarm (MIREX melody metrics via `mir_eval.melody`). |
| **Mic robustness** | **SingBAP**: same take on a 2017 MacBook Air mic, an iPhone and a condenser | Use the condenser-mic f0 or notes (after manual checking) as reference and measure the degradation on laptop and phone. Includes beginners, breathy phonation and a hummed "mm" glissando. CC BY 4.0. |
| **Rhythm / grid quantisation** | **CSD** (tempo + meter + aligned notes), the **HumTrans** score MIDI (BPM known), **Dagstuhl ChoirSet** beats; **DAMP-S-AG** (one backing MIDI, 17.6k phone singers) for timing-deviation statistics; **MIR-QBT** tap-onset sequences for amateur IOI noise | Metric: % of notes landing in the correct grid cell after quantisation, plus onset F at 50 ms. Also an "exact Strudel pattern match" rate per bar. |
| **Technique stress tests** | **VocalSet** (breathy, fry, vibrato, trill), **GTSinger** paired technique and control (glissando, vibrato, breathy, falsetto) | Check that vibrato stays one note, glides do not split, and fry does not cause octave drops. |
| **Whistling** | **MLEnd** whistles (1,801) and hums (4,810) | **No labels.** Annotate a 100–200-clip subset in Tony for internal eval (licence "Unknown", so keep it internal). |
| **Unlabelled-hum consistency** | **CHAD** hums (multiple people humming the same fragment), MTG-QBH | Self-consistency: the transcriptions of the same fragment by different hummers should match after key and tempo normalisation. |

### Training models we might ship (licence must allow commercial use)
- **Labelled, CC BY / BY-SA** (all small or mismatched):
  - vocadito: keep as held-out eval rather than train
  - Annotated-VocalSet (professionals; scales and arpeggios give clean onsets)
  - N20EMv2 (about 38.9k notes; BY-SA caveat)
  - ESMUC and Dagstuhl ChoirSet (choral close mics, with bleed)
  - Choral Singing Dataset (score MIDI only)
- **Unlabelled, CC BY**: MTG-QBH (laptop-mic amateurs), SingBAP (laptop, phone and studio; beginners), LM-SSD (amateurs), URSing (isolated vocals) and VocalSet audio. Use them for self-supervised or pseudo-label training, e.g. pYIN/CREPE-based pseudo-notes filtered by agreement, or for augmentation such as noise and room impulse responses.
- **Not shippable** (NC/ND/custom): HumTrans, CHAD, MLEnd, CSD, GTSinger, M4Singer, Opencpop, MIR-ST500, MIR-1K, MIR-QBSH, DALI, MedleyDB, DAMP, JVS-MuSiC, SingStyle111, TONAS. They can still be used for *research* comparisons (e.g. "does fine-tuning on HumTrans help?") to decide what kind of data to collect for ourselves.
- **Practical implication**: a shippable humming/whistling note model probably needs **our own data**:
  - opt-in user corrections (Auralize's calibration loop)
  - owner/volunteer recordings
  - **synthetic** hums and whistles rendered from permissive MIDI melodies with known timing. Rendering means sine/formant hum synthesis with jitter, vibrato, glides, drift and breath noise, plus RIR and mic simulation.

  These all have exact aligned GT, which is exactly what the public hum corpora lack.

### Owner-recorded test set (recommended spec)
- **Who**: the owner plus 3–6 volunteers. Cover a low male voice (≤ E2–A3 range), a female voice and, if consent allows, a child. Include at least one self-described "can't sing" amateur. Use consent forms granting Auralize perpetual use. That makes the set class (a) for us.
- **What**: each phrase in three modes: hum ("mm" closed-mouth *and* "da/doo"), sing ("la" or lyrics) and whistle. The prompt set should be scored public-domain tunes plus targeted probes:
  - repeated same-pitch notes
  - leaps of a fifth or more
  - stepwise runs at fast tempo
  - triplets and swing-eighths
  - legato versus staccato
  - glides and portamento
  - sustained notes with vibrato
  - rests and breaths
  - very low and very high register
- **How**: record in the real Auralize flow, with a count-in at the project tempo (e.g. 80, 100 and 120 BPM), on the target laptop's built-in mic *and* a headset mic, in a normal room. Add one deliberately noisy take (fan or TV) per speaker.
- **GT**:
  1. Start from the prompt score.
  2. Correct onsets, offsets and pitch by hand in Tony or Sonic Visualiser.
  3. Keep *both* the "performed" notes, with continuous pitch in cents (as Molina and vocadito do), and the "intended" quantised score (grid position, scale degree).
  4. Store as JAMS or CSV plus the Strudel target string, so we can score at three levels: frame f0, performed notes (COn/COnP/COnPOff) and quantised pattern (grid-cell accuracy, exact-bar match).
- **Size**: about 30–60 phrases × 3 modes × 5 speakers (roughly 450–900 clips, 1–2 h) is enough to rank pipelines. Keep a frozen 20% as a never-tuned-on hold-out.


## References (Fork C)
- [C1] Liu et al., "HumTrans: A Novel Open-Source Dataset for Humming Melody Transcription and Beyond", arXiv:2309.09623 (v2 Oct 2023). https://arxiv.org/abs/2309.09623
- [C2] HumTrans dataset card (HF, license cc-by-nc-4.0, last modified 2023-09-26). https://huggingface.co/datasets/dadinghh2/HumTrans
- [C3] Gupta et al., "Dynamic HumTrans: Humming Transcription Using CNNs and Dynamic Programming", arXiv:2410.05455 (2024). https://arxiv.org/abs/2410.05455
- [C4] Corrected HumTrans labels + code (no licence file; pushed 2023-12-24). https://github.com/shubham-gupta-30/humming_transcription
- [C5] HumTrans official eval repo (no licence file; pushed 2023-09-26). https://github.com/shansongliu/HumTrans
- [C6] MIREX 2019 Query-by-Singing/Humming task page (corpus descriptions). https://www.music-ir.org/mirex/wiki/2019:Query_by_Singing/Humming
- [C7] MIREX 2006 and 2007 QBSH pages (2797-query version, .pv + .mid; ThinkIT 355/106). https://www.music-ir.org/mirex/wiki/2006:QBSH:_Query-by-Singing/Humming ; https://www.music-ir.org/mirex/wiki/2007:Query_by_Singing/Humming
- [C8] MIR Lab public corpora listing (live URL 404 on 2026-10-05; Wayback capture 2026-06-09) http://mirlab.org/dataset/public/ ; https://web.archive.org/web/20260609012331/http://mirlab.org/dataset/public/ ; Wayback CDX shows mir-qbsh-corpus.rar (2015), IOACAS_QBH.rar (2017), MIR-1K.zip (2023), MIR-QBT.zip and MIR-ST500_20201014.zip (2026-08-29).
- [C9] Wang & Jang, "An Improved QBSH System Using Melody and Lyrics Information", ISMIR 2010. https://ismir2010.ismir.net/proceedings/ismir2010-10.pdf
- [C10] MTG-QBH Zenodo record (CC BY 4.0). https://zenodo.org/records/1290712 ; https://www.upf.edu/web/mtg/mtg-qbh
- [C11] Molina et al. 2014 resources page and readme.txt (archived 2018). https://web.archive.org/web/2016/http://www.atic.uma.es/ismir2014singing/ ; http://web.archive.org/web/20180915102252/http://www.atic.uma.es:80/ismir2014singing/readme.txt
- [C12] Molina, Barbancho, Tardón, Barbancho, "Evaluation Framework for Automatic Singing Transcription", ISMIR 2014 (paper PDF on Zenodo). https://zenodo.org/records/1417729
- [C13] Amatov et al., "A Semi-Supervised Deep Learning Approach to Dataset Collection for Query-by-Humming Task" (CHAD), ISMIR 2023 / arXiv:2312.01092. https://arxiv.org/abs/2312.01092 ; https://github.com/amanteur/CHAD
- [C14] CHAD hummings subset on HF (cc-by-nc-4.0). https://huggingface.co/datasets/amanteur/CHAD_hummings
- [C15] vocadito Zenodo record (CC BY 4.0). https://zenodo.org/records/5578807
- [C16] Bittner et al., "vocadito: A dataset of solo vocals with f0, note, and lyric annotations", arXiv:2110.05580. https://arxiv.org/abs/2110.05580
- [C17] MIR-ST500 repo (no licence file; README + MIR-ST500_20210206/README; pushed 2026-03-05). https://github.com/york135/singing_transcription_ICASSP2021 ; paper: J.-Y. Wang & J.-S. R. Jang, "On the Preparation and Validation of a Large-Scale Dataset of Singing Transcription", ICASSP 2021.
- [C18] CSD: Children's Song Dataset, Zenodo (CC BY-NC-SA 4.0). https://zenodo.org/records/4785016
- [C19] VocalSet, Zenodo data record v1.2 (CC BY 4.0) https://zenodo.org/records/1442513 ; paper record https://zenodo.org/records/1492453
- [C20] Annotated-VocalSet (CC BY 4.0) https://zenodo.org/records/7061507 ; revised VocalSet & Annotated VocalSet (CC BY 4.0) https://zenodo.org/records/10200775 ; paper https://doi.org/10.3390/app12189257
- [C21] GTSinger repo + dataset_license.md (CC BY-NC-SA 4.0) https://github.com/AaronZ345/GTSinger ; HF https://huggingface.co/datasets/AaronZ345/GTSinger ; arXiv:2409.13832 https://arxiv.org/abs/2409.13832
- [C22] M4Singer repo + dataset_license.md (CC BY-NC-SA 4.0) https://github.com/M4Singer/M4Singer ; NeurIPS 2022 D&B abstract https://proceedings.neurips.cc/paper_files/paper/2022/hash/2de60892dd329683ec21877a4e7c3091-Abstract-Datasets_and_Benchmarks.html
- [C23] Opencpop homepage/licence/download (live site 404 on 2026-10-05; Wayback 2025 captures) https://web.archive.org/web/20250804025912/https://wenet.org.cn/opencpop/ ; https://web.archive.org/web/2025/https://wenet.org.cn/opencpop/liscense/
- [C24] MLEnd Hums and Whistles on Kaggle (license "Unknown", 16.5 GB, v8 2022-04-22) https://www.kaggle.com/datasets/jesusrequena/mlend-hums-and-whistles ; site https://mlenddatasets.github.io/hums_whistles/
- [C25] MLEnd HumsAndWhistles GitHub (attributes/demographics CSV; no licence) https://github.com/MLEndDatasets/HumsAndWhistles ; mlend PyPI (MIT) https://pypi.org/project/mlend/
- [C26] MIR-1K description (Zenodo third-party restricted record) https://zenodo.org/records/3532216
- [C27] TONAS Zenodo (restricted) https://zenodo.org/records/1290722 ; https://www.upf.edu/web/mtg/tonas
- [C28] DAMP-S-AG (Smule; README.txt + LICENSE.txt "Research Data License Agreement"; Zenodo other-nc). https://zenodo.org/records/3596940
- [C29] SingBAP (CC BY 4.0; README.md, METHODS.md). https://zenodo.org/records/20744738
- [C30] Dagstuhl ChoirSet (CC BY 4.0). https://zenodo.org/records/4618287
- [C31] Rosenzweig et al., "Dagstuhl ChoirSet: A Multitrack Dataset for MIR Research on Choral Singing", TISMIR 3(1), 2020. https://transactions.ismir.net/articles/10.5334/tismir.48
- [C32] ESMUC Choir Dataset (CC BY 4.0). https://zenodo.org/records/5848990
- [C33] Choral Singing Dataset (CC BY 4.0). https://zenodo.org/records/2649950
- [C34] MedleyDB Pitch Tracking Subset (restricted, Zenodo). https://zenodo.org/records/2620624
- [C35] MedleyDB terms of use ("non-commercial research use only"; CC BY-NC-SA per song). https://medleydb.weebly.com/downloads.html ; https://medleydb.weebly.com/description.html
- [C36] N20EMv2 (CC BY-SA 4.0) https://zenodo.org/records/10814703 ; code (Apache-2.0) https://github.com/guxm2021/SVT_SpeechBrain
- [C37] N20EM v1 (CC BY-NC-SA 4.0; "Commercial usage is strictly prohibited"). https://zenodo.org/records/7545968
- [C38] SingStyle111 paper record (abstract: "freely available for research purposes"). https://zenodo.org/records/10265401 ; https://shuqid.net/singstyle111
- [C39] JVS-MuSiC page (terms of use). https://sites.google.com/site/shinnosuketakamichi/research-topics/jvs_music ; arXiv:2001.07044
- [C40] Larynx Microphone Singer-Songwriter Dataset (CC BY 4.0). https://zenodo.org/records/20287765
- [C41] DALI repo (LICENSE.md CC BY-NC-SA 4.0; COPYRIGHT.txt non-commercial research only). https://github.com/gabolsgabs/DALI
- [C42] HSD: A hierarchical singing annotation dataset, arXiv:2209.15640. https://arxiv.org/abs/2209.15640
- [C43] Vocal Imitation Set https://zenodo.org/records/1340763 ; Fine-grained VIS https://zenodo.org/records/3538534 ; VocalSketch https://zenodo.org/records/13862 , https://zenodo.org/records/1251982
- [C44] URSing (CC BY 4.0). https://zenodo.org/records/6404999
- [C45] DiffSinger PopCS docs. https://github.com/MoonInTheRiver/DiffSinger/blob/master/docs/README-SVS-popcs.md
- [C46] "An approach to hummed-tune and song sequences matching" (Hum2Song Zalo AI Challenge 2021), arXiv:2410.20352. https://arxiv.org/abs/2410.20352
- [C47] Fernández et al., "Refining Audio-to-Score Alignment for Singing Voice Transcription", SMC 2025 (Zenodo paper record). https://zenodo.org/records/15838731
- [C48] Seattle Singing Accuracy Protocol OSF project (stimuli + code only). https://osf.io/aynmv/
- [C49] HumTrans ICASSP 2024 version, DOI 10.1109/ICASSP48485.2024.10445818. https://doi.org/10.1109/icassp48485.2024.10445818


<!-- ===== begin part 02-parts/D-rhythm-pitch-expression.md ===== -->

# Part D — Rhythm quantization, pitch cleanup, expression, Strudel output (Fork D)

_Tags: [V] = verified against a primary source fetched in session 1; [R] = recalled, unverified. D.1–D.3 written in session 2._

## D.S Strudel API: what was verified, and how

All of this was checked this session against the **Codeberg `uzu/strudel` main branch**. The last commit was `0a6d61e1` on 2026-10-04, and the repo has moved from GitHub to Codeberg (Codeberg repo created 2025-06-12) [D1]. I read the source files directly. I also ran the cookbook snippets through the npm packages `@strudel/core`, `@strudel/mini` and `@strudel/tonal` 1.2.6 (published 2026-01-17) in Node and printed the resulting haps [D2].
- The npm install needed two local workarounds, kept under `/mnt/data/Auralize/ext/strudel-node`.
  - `@kabelsalat/web@0.4.1` ships an empty `dist/`, so I stubbed it.
  - Some `@tonaljs/*` 4.9.x subpackages ship only `index.cjs`, so I symlinked them.
- Both are packaging bugs to remember if Auralize consumes Strudel from npm in Node, e.g. for headless tests [V].

**Licence.** The licence is AGPL-3.0-or-later. Evidence:
- the root `package.json` has `"license": "AGPL-3.0-or-later"`
- the root `LICENSE` file is the AGPL v3 text
- the per-file headers say "either version 3 of the License, or (at your option) any later version"
- `superdough` and `soundfonts` each declare AGPL-3.0-or-later in their `package.json` [V][D1]

The FAQ also says "the contributed examples and tracks are also separately licensed, and must not e.g. be used to train AI models without permission" [V][D3]. **This matters if anyone plans to train a code model on strudel.cc example tunes.**

**Preset sources (quick check only; another fork owns presets).**
- GM soundfonts are loaded from `https://felixroos.github.io/webaudiofontdata/sound/<font>.js` [V][D4].
- Each `gm_*` name maps to a list of font variants. `gm_piano`, for example, lists JCLive, FluidR3_GM, Aspirin, Chaos and GeneralUserGS, and `n`/`:index` picks the variant [V][D5].
- GitHub reports the `felixroos/webaudiofontdata` repo as MIT. The *per-soundfont* provenance (FluidR3_GM, GeneralUser GS, Aspirin, Chaos, JCLive) varies and was not verified here.
- `surikov/webaudiofont` (the player code) is GPL-3.0.
- VCSL (`sgossner/VCSL`) is CC0-1.0.
- `tidalcycles/Dirt-Samples` has no licence detected by GitHub. All of this comes from the GitHub API [V].

### Verified names and semantics

| Feature | Exact API | Semantics (verified) | Source |
|---|---|---|---|
| Pitch by name | `note("c4 eb4 g4")` | Note regex `^[a-gA-G][#bsf]*-?[0-9]*$`. Accidentals: `#` or `s` is +1, `b` or `f` is −1. `noteToMidi = (oct+1)*12 + chroma + acc`, so **c4 = 60, a4 = 69**. The default octave when none is given is **3**. | `packages/core/util.mjs` [V][D6] |
| Pitch by number | `note("60 60.5 61")` | MIDI numbers. **Decimals are microtonal**: `midiToFreq = 440·2^((n−69)/12)`, and the Node run shows `note: 60.5` passing through. Useful for Replicate mode. | util.mjs + docs [V][D6][D7] |
| Scale degrees | `n("0 2 4").scale("C4:minor")` | `.scale()` turns `n` into `note` and drops `n`. **With no octave the root defaults to octave 3**: the docstring says "The root note defaults to octave 3", and the Node run maps `n("0 2 4 7").scale("C:minor")` to C3 Eb3 G3 C4. Use `"C4:minor"` to get C4. Spaces in scale names become `:`, e.g. `"C:major:pentatonic"` and `"A:harmonic:minor"`. Steps take accidental suffixes (`"6#"`, `"1b"`, `"-4#"`), and negative steps wrap downward (`-1` in C4 minor is Bb3). Non-integer steps are `Math.ceil`'d. Out-of-scale steps come back with odd spellings (`6#` in C4 minor gives `Cb5`, `1b` in C major gives `C#4`), but the MIDI pitch is right. | `packages/tonal/tonal.mjs` [V][D8] |
| Scale snapping | `note("c4 db4 e4 f#4").scale("C4:minor")` | Given **note names**, `.scale()` **snaps each to the nearest scale tone, with ties resolved upward** (`preferHigher=true`). The Node run gives C4 D4 F4 G4, so e4 becomes F4 and db4 becomes D4. That is too naive for amateur singing (see D.5), so **snap in the analysis pipeline and emit exact notes or degrees**. | tonal.mjs `_getNearestScaleNote` [V][D8] |
| Scale names | tonaljs `Scale.names()` | 92 names, including major, minor, dorian, phrygian, lydian, mixolydian, locrian, harmonic minor, melodic minor, major pentatonic, minor pentatonic, major blues, minor blues and chromatic. | `@tonaljs/tonal` 4.10 [V] |
| Rests | `~` or `-` | Doc: "Alternatively, "-" can be used instead of "~". It means the same thing." | mini-notation docs [V][D9] |
| Elongation / tie | `a@3`, or `a _ _` | Grammar: `op_weight = ws ("@" / "_") a:number?`. Each bare `_` adds 1 to the previous step's weight. `@` accepts decimals (`c4@1.5 d4@0.5 e4@2` gives 3/8, 1/8, 1/2). | `packages/mini/krill.pegjs` + Node run [V][D10] |
| Replicate | `c4!3` | Repeats without speeding up. Each copy is a separate onset, which is the natural way to write repeated notes. | grammar + docs [V] |
| Subdivision | `[d4 e4 f4]` | The group occupies one parent step. `c4 [d4 e4 f4] g4 ~` puts **triplet 8ths on beat 2** (each 1/12 of the cycle). | Node run [V] |
| Feet | `c4 d4 . e4 f4 g4` | `.` separates sub-sequences as an alternative to `[]`. | grammar + Node run [V] |
| Polymeter | `{c4 d4 e4}%4` | Steps through the sequence at 4 steps per cycle. Rarely needed for transcription. | grammar + Node run [V] |
| Alternation | `<[bar1] [bar2]>` | One child per cycle. A **multi-bar melody** is written as `note("<[c4 d4 e4 f4] [g4 ~ g4 _]>")`, which gives the same haps as `note("c4 d4 e4 f4 g4 ~ g4 _").slow(2)`. Multi-line backtick strings are allowed. | docs + Node run [V][D9] |
| Ties across bar lines | flat string + `.slow(nBars)` | `note("c4 d4 e4 f4@2 g4 _ _").slow(2)` gives f4 from 3/4 to 5/4, **crossing the bar line**. The `<[..] [..]>` form cannot tie across bars. | Node run [V] |
| Length scaling | `.clip(x)`, alias `.legato(x)` | "Multiplies the duration with the given number. Also cuts samples off at the end if they exceed the duration." In code, `hap.duration = (value.duration ?? whole length) * clip`. Patternable per note, e.g. `.legato("1 0.5 1 0.3")`. | controls.mjs + `core/hap.mjs` [V][D11] |
| Absolute length | `.dur(x)` / `.duration(x)` | Overrides the event length **in cycles**: superdough receives `hap.duration / cps`, and the Node run shows `duration: 0.1` turning into dur 1/10 cycle. The docstring's "seconds" label is misleading. | hap.mjs + webaudio.mjs [V] |
| Loudness | `.velocity(0..1)`, `.gain(x)`, `.postgain(x)` | `velocity`: "Sets the velocity from 0 to 1. Is multiplied together with gain." In code, `gain *= velocity`. The defaults are gain 0.8, velocity 1 and postgain 1. `postgain` is applied after effects. **Gain is linear by default** (the identity `gainCurveFunc`) despite the doc's "exponential" wording; `setGainCurve(x=>x*x)` changes that globally. | controls.mjs + superdough.mjs [V][D11][D12] |
| Vibrato | `.vib(Hz)` (aliases `vibrato`, `v`) and `.vibmod(semitones)` (alias `vmod`) | `vib` is **rate in Hz**; `vibmod` is **depth in semitones**, "Only has an effect if vib is also set". Shorthand: `.vib("5:0.3")` is 5 Hz with 0.3 semitones. The implementation is a sine OscillatorNode feeding a gain of `vibmod*100` into the source's `detune` (cents), so **vibmod is the peak deviation**. The default vibmod is 0.5. | controls.mjs + `superdough/helpers.mjs getVibratoOscillator` [V][D11][D13] |
| Pitch envelope | `.penv(semitones)`, `.pattack`/`patt`, `.pdecay`/`pdec`, `.prelease`/`prel` (all in s), `.psustain`, `.pcurve(0 linear \| 1 exp)`, `.panchor(0..1)` | The envelope is active if any p-param is set. Defaults: penv 1 st and pattack/pdecay/psustain/prelease = 0.2/0.001/1/0.001. `panchor` defaults to psustain. The ADSR runs from `min = −penv·panchor` to `max = penv·(1−panchor)`. So **`.penv(k).pattack(t)` alone starts k semitones *below* the note and ramps up to it in t s** (panchor = psustain = 1). A negative k starts above. The curve is linear in cents, i.e. linear in log-frequency. | helpers.mjs `getPitchEnvelope`, `getParamADSR` [V][D13] |
| Amplitude ADSR | `.attack`/`att`, `.decay`/`dec`, `.sustain`/`sus`, `.release`/`rel`, `.adsr("a:d:s:r")`, `.hold` | Times are in seconds, sustain is 0–1, and release runs after the event's (clipped) end. | controls.mjs [V][D11] |
| Glide / portamento | **none for general synths, samples or soundfonts** | `slide` and `deltaSlide` exist **only for the ZZFX synths** (`z_sine`, `z_sawtooth`, `z_triangle`, `z_square`, `z_tan`, `z_noise`, `zzfx`). `portamento` appears only as a commented-out line (`// ['portamento'],`). **Emulate glides with a per-note pitch envelope** (`penv` + `pattack`). | controls.mjs + `superdough/zzfx.mjs` [V][D11][D14] |
| Do soundfonts honour modulation? | yes | `registerSoundfonts()` applies `getADSRValues` (amp ADSR, peak 0.3), `getVibratoOscillator(bufferSource.detune, …)` and `getPitchEnvelope(bufferSource.detune, …)`. The sampler (`sampler.mjs`) does the same. The official effects doc demonstrates `.s("gm_electric_guitar_jazz").penv(...).vib("4:.1")`. | `packages/soundfonts/fontloader.mjs`, `sampler.mjs`, `learn/effects.mdx` [V][D5][D15] |
| Swing | `.swingBy(x, n)`, `.swing(n)` | "breaks each cycle into n slices, and then delays events in the second half of each slice by the amount x, which is relative to the size of the (half) slice". Code: `pat.inside(n, late(seq(0, swing/2)))`. `swing(n)` is `swingBy(1/3, n)`. Node runs: `note("c4*8").swing(4)` puts the off-8ths at **2/3 of each beat** (triplet swing), and `swingBy(0.2,4)` puts them at 0.6 of the beat. **Mapping:** if the off-beat 8th lands at fraction p of the beat, then x = 2(p − 0.5). Swung notes keep their duration, so they overlap the next onset by (p − 0.5) of a beat; add `.legato(<1)` if that matters. | `core/pattern.mjs` + Node run [V][D16] |
| Micro-timing | `.late(cycles)`, `.early(cycles)` (patternable), `.nudge(seconds)` | late/early shift by cycles, and the Node run shows `.late("0 0.02 0 -0.01")` working per note. **`nudge` is only read by the sampler** (`const time = t + nudge`, with the comment "TODO: is this in seconds?"). It is ignored by synths and soundfonts, so use late/early instead. | pattern.mjs, sampler.mjs [V] |
| Tempo | `setcpm(bpm/4)`, `setcps(x)` | The `setcpm` docstring: "setcpm(140/4) // =140 bpm in 4/4", and the code is `setCps(cpm/60)`. The scheduler default is `cps = 0.5`, i.e. one cycle is 2 s, which is one 4/4 bar at 120 BPM. **Convention for Auralize: 1 cycle = 1 bar.** For 3/4 use `setcpm(bpm/3)`. | `core/repl.mjs`, `core/cyclist.mjs` [V][D17] |
| Offline render | `renderPatternAudio(pattern, cps, begin, end, sampleRate, …)` | Renders via an `OfflineAudioContext` to a WAV blob on main. Useful for automated A/B evaluation of emitted code against the take. | `packages/webaudio/webaudio.mjs` [V] |
| Default synth | `note(...)` with no `s` | "a triangle wave oscillator" | `learn/notes.mdx` [V][D7] |




## D.1 Rhythm quantisation against a known tempo (Section 4)
_Session 2. Fork D's prose for Sections 4–6 was never written; this is rebuilt from its verified Strudel table above, its simulation scripts (`/mnt/data/Auralize/ext/forkD-sim/quant_sim*.py`, re-run this session) and the literature it had gathered._

**Setting.** Auralize records against a click at the project tempo, with a count-in, after latency calibration. That removes the hardest parts of rhythm transcription (tempo and downbeat estimation). What remains is assigning each performed onset to a grid slot.

**Approach (recommended):**
1. Correct onsets for the measured input latency and a per-take global offset (the singer's consistent anticipation or lag, estimated as the offset that best fits the grid).
2. Decode slots with a small **HMM / dynamic program over metrical positions** (Cemgil & Kappen 2003 and Nakamura et al. 2017 are the standard references [R]): states are positions within the beat at 1/12-beat resolution (covering 16ths and triplets); transition costs encode a **metrical prior** (beat > 8th > 16th > triplet) and the constraint that a beat is either duple or triplet, never both; emission costs are the timing deviation (σ ≈ 20–40 ms for amateurs).
3. Optionally track slow phase drift as a hidden state (singers drift against the click over long phrases).
4. Durations: note ends snap to the next onset or to a slot boundary; repeated same-pitch notes use `!` and holds use `_` or `@n` in mini-notation.
5. Present the result with a "simplicity" slider (coarser grid / fewer triplets) rather than a single answer, and make every correction a one-click edit.

**Simulation (synthetic, re-run in session 2)** [M] (`/mnt/data/Auralize/ext/forkD-sim/quant_sim3.py`, output `quant_sim3_session2.txt`; 8-beat phrases, random global offset ±80 ms, Gaussian onset jitter, 50 trials per row). Exact-slot onset accuracy (%) for the grid DP allowing duple and triplet beats (`dpMix`), with the best simple baseline in brackets (snap to 16ths or to a mixed grid after removing the global offset):

| tempo | jitter | straight 16ths only | 20% of beats triplets |
|---|---|---|---|
| 80 BPM | 20 ms | 100 (100) | 98.1 (96.7) |
| 80 BPM | 35 ms | 98.2 (98.9) | 91.1 (87.6) |
| 80 BPM | 50 ms | 94.4 (94.2) | 75.0 (76.6) |
| 110 BPM | 20 ms | 99.7 (99.9) | 89.0 (90.4) |
| 110 BPM | 35 ms | 90.0 (93.0) | 79.5 (79.7) |
| 110 BPM | 50 ms | 87.2 (84.9) | 66.8 (65.4) |
| 140 BPM | 20 ms | 98.9 (99.1) | 81.0 (89.5) |
| 140 BPM | 35 ms | 91.1 (89.7) | 70.1 (74.6) |
| 140 BPM | 50 ms | 81.5 (70.4) | 62.9 (57.0) |

Reading: with a known tempo, **straight rhythms are nearly solved when timing jitter is ≤ 20–35 ms**. Triplets mixed with 16ths are the hard case at faster tempi, and the DP's generic metrical prior is not consistently better than simple snapping; a phrase-level choice (straight vs swung/triplet feel, or the user's grid setting) matters more than the decoder. The phase-drift tracker did not help (drift sd 0.01–0.025 beat/beat: 73.1/58.9 vs 73.3/62.0 without). Amateur jitter must be measured on the owner's recordings; the onset bias of each detector (track 1: −8 to +6 ms) also adds. Nakamura's RT code (C++, `nakamura-RT/`) has **no licence**, so it is a reference only; the DP is small enough to write from scratch.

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


<!-- ===== begin part 02-parts/E-tools.md ===== -->

# Section 7: Commercial and open-source hum/sing/whistle → MIDI tools (Fork E)

Researched 2026-10-05. Tags: **[V]** = checked this session against a primary source (vendor page, manual, repo or paper); **[V-secondary]** = checked against a fetched third-party page (review site or blog); **[R]** = recalled or seen only in a search snippet, unverified. The session-wide WebSearch budget ran out partway through, so the late items (Hum On!, BandLab, Udio) are thinner.

## 7.1 Key takeaways and UX lessons

1. **Two families.** Real-time voice controllers (imitone, Dubler 2, WIDI realtime) trade accuracy for latency and depend on hysteresis. Offline note-object editors (Melodyne, Cubase VariAudio, Logic Flex Pitch, FL NewTone, Tony, NeuralNote, Ableton Convert, Klangio, ScoreCloud) analyse a finished take. Auralize's record-then-convert flow belongs to the second family, so it can use non-causal decoding: lookahead, Viterbi/HMM smoothing, backward note decoding as basic-pitch does. That is where it can beat the real-time tools for amateurs. [V][E2][E5][E18]
2. **Every serious tool splits a sung note into center pitch, slow drift, fast modulation (vibrato) and transitions (glides).** Melodyne: Pitch Center vs Pitch Drift, with vibrato preserved. NewTone: Center / Variation / Transition. VariAudio: notes only, static per-note bend, or the continuous micro-pitch curve. This decomposition maps directly onto Auralize's output: center → `note`/scale degree (quantized), drift → dropped or a per-note detune, vibrato → vibrato params, glides → pitch-envelope or slide params (Strudel names to be verified in the expression section). [V][E12][E30][E32]
3. **"Snap vs bend" is always an explicit user choice, usually with 2–7 levels:** imitone's lock/hold/sweep/legato/portamento/bend/exact; Dubler's IntelliBend ("anchored" near a note) vs TruBend; VariAudio's three pitch-bend modes. Default to clean snapped notes and make expression opt-in. [V][E2][E5][E30]
4. **Stickiness / hysteresis is the central real-time trade-off.** High stickiness gives stable notes but laggy, missed fast notes; low stickiness gives agility but "flitting back and forth between notes and creating extra MIDI data" for unskilled singers (MusicTech on Dubler 2). Offline, the same knob is the note-change transition penalty plus minimum note length. Expose it as one "Tidy ↔ Literal" slider. [V][E5][E8]
5. **A key/scale constraint is the biggest accuracy aid for amateurs, and every tool offers one:** imitone ("chromatic… is very difficult!"), Dubler (auto key detection + lock), Melodyne (snap to scale degree or chord tone), NeuralNote (scale quantize), NewTone (snap to scale). Auto key needs enough material: ScoreCloud says it needs "more than just a few notes" and "might need more than a few bars". Let the user lock the project key, and show the detected key so it can be overridden. [V][E2][E6][E12][E18][E26][E27]
6. **Onsets are the weak point.** The Ableton manual warns that notes that "fade in or swell" may not be detected. Molina et al. 2014 found ~20% of onsets wrong at ±50 ms for *all* systems, and pitch bends at note starts cause spurious splits. ScoreCloud and imitone both coach users towards consonant onsets ("da-de-dum", "bah/dah"; imitone's attack mode). For repeated same-pitch notes, Auralize should coach "da da da" in the count-in UI and segment on energy/consonant onsets as well as pitch changes. [V][E14][E26][E27][E38][E2]
7. **Octave is a user-facing property, not just an estimate.** imitone has octave shift up/down (and semitone shift); Dubler has an output-octave control; Tony has one-click octave shift. Trackers are faster and more stable on higher voices (imitone's latency claim; SOS found Dubler more responsive an octave up), so low male hums are the hard case. Auralize: auto-transpose to the target preset's range and let the user nudge octaves. [V][E1][E2][E5][E7][E39]
8. **Velocity follows two models:** attack-velocity (imitone attack mode, Melodyne "velocity… derived from the amplitude", VariAudio Dynamic Velocity) and continuous expression (imitone CC11, VariAudio CC curve, Dubler envelope→CC). Fixed velocity is offered because amateur dynamics are noisy; Steinberg forum users fix bad vocal-MIDI by switching to fixed velocity and disabling bends. Auralize: quantize velocity to a few levels by default. [V][E2][E10][E30][E31]
9. **A correction workflow beats raw accuracy.** Tony: alternative pitch candidates, octave shift, split/merge/delete. Ableton: edit transient markers, then re-convert. NeuralNote: retune thresholds "while listening". Logic: fix Flex Pitch notes, then export. Klangio: Edit Mode. Auralize's code-as-truth timeline should make split/merge/octave/re-snap one click each and reflect them instantly in the Strudel string. [V][E14][E18][E29][E39][E22]
10. **Independent quantitative comparisons of commercial hum→MIDI tools are essentially absent.** The only published note-level benchmark of a commercial singing transcriber found is Molina et al. 2014 (Melotranscript 4 was "the best one in most measures", but numbers appear only in a chart). Reviews are qualitative and agree that real-time pitch-to-MIDI works for skilled singers and struggles with amateurs. Auralize's own evaluation must fill this gap. [V][E38][E7][E8]
11. **Reusable open code:** NeuralNote v1 (Apache-2.0; basic-pitch weights Apache-2.0; shows basic-pitch running in C++ via ONNX Runtime + RTNeural), basic-pitch-ts (Apache-2.0, in-browser TF.js, the engine of Spotify's web demo), and Tony/pYIN/Sonic Visualiser (GPL-2.0). **NeuralNote v2 (released 4 Oct 2026) switched to Kyutai/Mirelo's MuScriptor, whose weights are CC BY-NC 4.0, so it is eval-only for Auralize.** [V][E17][E18][E20][E21][E39]
12. **Cloud dependence is a product risk:** Samplab (cloud upload) shut down on 17 Sep 2026; Klangio and Mirelo are cloud too. This supports Auralize's local-only design. [V][E33][E23][E44]

## 7.2 Comparison table

| tool | vendor | input | realtime/offline | output | key-snap | calibration | price/licence | notable claims | URL |
|---|---|---|---|---|---|---|---|---|---|
| imitone | Evan Balster (indie) | hum, sing, whistle (+ instruments) | real-time | MIDI notes; 7 following modes (lock…exact pitch); attack→velocity or sustain→CC11; vibrato→CC1 | yes, Studio tier; auto-scale "coming soon" | none documented; auto volume/gate; 2 tracker engines | $29 / $59 (+VST) / $99 Studio, early-access beta 0.13.x (May 2024); closed | "<30 ms low tenor… a few ms soprano/whistling" (vendor) | https://imitone.com/ |
| Dubler 2 | Vochlea | sing/hum (pitch), beatbox (triggers), vowels/envelope→CC | real-time | MIDI notes, pitch bend (IntelliBend/TruBend), chords, 4 CCs | yes + auto key detect | mic calibration on first run; per-user trigger training (≤12 takes/pad, ≤8 pads) | $99 software (Oct 2026); closed | SOS: "genuinely usable"; MusicTech: weak for unskilled singers | https://vochlea.com/products/dubler2 |
| Melodyne 5 | Celemony | any recording (Melodic algo for voice) | offline | note blobs → MIDI (pos, length, pitch; velocity from amplitude; breaths dropped) | snap to scale degree or chord (Correct Pitch macro) | none | Essential "just over $100" … Studio ~8× (secondary); A2M Assistant+; closed | separates center / drift / vibrato | https://helpcenter.celemony.com/M5/ |
| Ableton Convert Melody to MIDI | Ableton (tech vendor undisclosed) | monophonic: singing, whistling, solo instruments | offline | MIDI clip; note splits = transient markers | no | none (edit markers) | in Live (edition unverified); closed | swells/fade-ins may be missed | https://www.ableton.com/en/manual/converting-audio-to-midi/ |
| Logic Pro Flex Pitch → MIDI | Apple | monophonic audio | offline | one MIDI region per audio region | via Flex Pitch / Piano Roll editing | none | in Logic Pro; closed | "works best with monophonic material" | https://support.apple.com/guide/logicpro/create-midi-from-audio-recordings-lgcpe2fd1b83/mac |
| Cubase/Nuendo VariAudio → Extract MIDI | Steinberg | monophonic vocals | offline | notes only / + static bend / + continuous bend (1–24 st) / Note Expression; fixed or dynamic velocity or CC curve | Quantize Pitch | none | in Cubase/Nuendo (edition details unverified); closed | users: vibrato → bend noise | https://archive.steinberg.help/nuendo/v8/en/cubase_nuendo/topics/sample_editor_variaudio/sample_editor_variaudio_midi_extract_dialog_r.html |
| FL Studio NewTone | Image-Line | monophonic audio | offline | send to piano roll / save .mid | snap to scale (when moving notes) | none | All Plugins Edition or separate; closed | Center / Variation / Transition knobs | https://www.image-line.com/fl-studio-learning/fl-studio-online-manual/html/plugins/Newtone.htm |
| NeuralNote v1.x | D. Ronssin, T. Vass (OSS) | any tonal instrument incl. voice | offline (CQT >1 s, CNN ~120 ms, non-causal decoding) | MIDI + pitch bends; scale & time quantize in plugin | scale quantize | none | **Apache-2.0** code; basic-pitch weights Apache-2.0; v1.1.0 (11 Jan 2025) | ONNX Runtime (CQT features) + RTNeural (CNN) | https://github.com/DamRsn/NeuralNote |
| NeuralNote v2.0.0 | same + Kyutai × Mirelo model | full mixes, multi-instrument | offline (CPU RTF ~2× small, ~0.7× medium on M1 Pro) | per-instrument MIDI | not stated | none | code Apache-2.0; muscriptor.cpp MIT; **weights CC BY-NC 4.0**; released 4 Oct 2026 | 103M–1.4B params; GGUF 210 MB–2.7 GB | https://github.com/DamRsn/NeuralNote |
| basic-pitch web demo | Spotify | "sing a ditty", single instruments | offline, in browser | MIDI with pitch bends | no | none | free; basic-pitch-ts Apache-2.0 | <17K params, <20 MB peak memory | https://basicpitch.spotify.com/ |
| Sing2Notes / Transcription Studio | Klangio | sing, hum, whistle; upload / YouTube | offline (cloud) | PDF, MusicXML, MIDI quantized + unquantized; Edit Mode | (notation key; not documented) | none | free 20-s demos; $14.99–$29.99/mo; REST API; closed | no metrics | https://klang.io/sing2notes/ |
| ScoreCloud Studio / Songwriter / Express | DoReMIR | sing, hum, whistle, instruments, MIDI | record-then-notate (vendor says "real-time") | notation, MIDI, MusicXML; auto key/tempo/chords | auto key | none | Studio free 10 songs, Plus $5.99/mo; Songwriter $11.99/mo; Express iOS; closed | "da-de-dum… easier than lyrics"; needs a click track | https://scorecloud.com/ |
| Tony + Sonic Visualiser | QMUL C4DM (OSS) | solo vocal recordings | offline | pitch track + notes; correction UI | no | none | **GPL-2.0**; Tony v2.1.1, SV v5.2.1 (Mar 2025) | reference semi-automatic correction workflow | https://www.sonicvisualiser.org/tony/ |
| AnthemScore 6 | Lunaverus | polyphonic audio | offline, local | sheet music, MIDI, MusicXML | key-signature editing | tap downbeats | $29 / $39 / $99 one-off; closed | CNN; no metrics | https://www.lunaverus.com/ |
| Samplab | Samplab | polyphonic samples | offline (cloud upload) | MIDI, stems, chords | — | — | **discontinued 17 Sep 2026** | — | https://samplab.com/ |
| WIDI Recognition System 4.6 | Widisoft | instruments, singing | real-time module + offline | MIDI | — | recognition presets | trial; price not shown; closed | — | https://www.widisoft.com/english/products.html |
| MIDI Guitar 3 | Jam Origin | guitar (no voice claim) | real-time | MIDI / MPE | — | — | MG3 beta (MG2 stable); closed | MPE output | https://jam.live/products/MG3/ |
| Hum to Search | Google | hum, sing, whistle | n/a (retrieval) | song ID only; no notes | — | — | free service | trained with SPICE-synthesised "hums" | https://research.google/blog/the-machine-learning-behind-hum-to-search/ |
| Melotranscript 4 (historical) | SampleSumo | singing | offline | notes | — | — | commercial (historical) | best of 3 systems in Molina 2014 (segmentation, voicing) | https://archives.ismir.net/ismir2014/paper/000298.pdf |
| Audio-to-MIDI Pro | Mirelo | full mixes | cloud | per-instrument MIDI (secondary) | — | — | free tier + €20/€99/mo (secondary) | "accuracy… unproven" (secondary) | https://www.mirelo.ai/ |

## 7.3 Per-tool notes
### imitone (Evan Balster; "Impossible Labs" per memory [R]) — real-time voice→MIDI
- Input: singing, whistling, humming ("and most instruments"). Real-time. [V][E1]
- Latency claim (vendor): "under 30 milliseconds for notes in the low tenor range… down to a minimum of a few milliseconds for soprano voice or whistling" — i.e. latency scales with period length, as expected for a period-based tracker. Marketing claim; no independent measurement found. [V][E1]
- Output modes ("following"): **lock** ("tries to avoid changing notes… tidiest notes, but adds some delay"), **hold** (new note when you stop sliding), **sweep** (new note as you pass over), **legato**, **portamento**, **bend** (free pitch, 2-semitone bend range by default), **exact pitch** ("pitch bend, with no pitch correction"). Spacebar temporarily switches following mode. [V][E2]
- Key & scale snapping (Studio tier): "pick a scale to limit the notes that can play"; chromatic is described as "very difficult!". Automatic scale detection "coming soon" (not shipped as of the page). [V][E1][E2]
- Onset modes: **sustain** (for "ooh/aah/mmm"; loudness → MIDI CC11 expression) vs **attack** (for "bah/dah"; loudness at note start → MIDI velocity). Vibrato → CC1. Octave shift up/down (ctrl-click for semitones). Gate volume and "auto-adjust" of volume/gate. Two trackers: "experimental" (better for fast singing/echoey rooms) and "classic" (less CPU, "more reliable in noisy spaces or when using low-quality microphones"). No calibration step documented. [V][E2]
- Status/price: still "beta"; last listed build Beta 0.13.2, 3 May 2024. $29 app / $59 app+VST / $99 Studio+VST (early-access, free updates). Windows VST + standalone Win/macOS. Closed source. [V][E1][E3]
- Independent opinion: long KVR/Gearspace threads (2014→) praise it as the best live voice-to-MIDI of its time; anecdotal only. [R][E4]

### Vochlea Dubler 2 — real-time voice→MIDI (pitch + beatbox triggers)
- Input: singing/humming (pitch mode), beatbox/percussive sounds (trained triggers), vowels and envelope (→CC). Real-time standalone app sending MIDI to any DAW. [V][E5][E6]
- Pitch mode: key/scale restriction ("restricts the output to the specific range of notes in that key"); **auto key detection** ("automatically detect[s] the key you're singing and lock[s] you to that key dynamically"); **Pitch Stickiness** ("how close you have to get to another note before the MIDI information will change. A high pitch stickiness will make it easier to hold a note but also harder to change from it"); **IntelliBend** ("turns off pitch bend when you are settled on a note… you can bend into or out of a note, but whilst you are close to a note you will be anchored to it") vs **TruBend** (tracks the voice more closely); octave shift of output; chord mode generating chords from the sung root. [V][E5][E6]
- Calibration/training: mic calibration runs on first launch ("hold some notes in the set area of the pitch wheel until the bottom bar is full"); beatbox triggers are trained per user — SOS review: "up to 12 versions of the sound in one pass", up to 8 pads per profile, consistent with 4 pads, harder beyond. A "MIDI Capture" plugin applies a "cleaning algorithm" to remove ghost notes. [V][E6][E7][E8]
- Independent reviews: Sound On Sound (Nov 2021): pitch detection "accurate", "just a hint more latency than with the beat-boxing", responsiveness better an octave higher (consistent with period-length latency); "the first system… using nothing but my voice that I've found to be genuinely usable". MusicTech (30 Sep 2021, 8/10, headline "still better for beats than pitch"): "If your vocal abilities are lacking, Dubler 2 might not be all you hope for"; with low stickiness it "can struggle to pin down your intent, flitting back and forth between notes and creating extra MIDI data for you to edit later". [V][E7][E8]
- Price (Oct 2026 vendor page): Dubler 2 software $99 (reduced from $119); mic $129; Studio Kit bundle. SOS 2021 prices were £189/$249 software. Closed source. [V][E6][E7]

### Celemony Melodyne 5 — offline note-object editor (reference UX for "notes + expression")
- Input: any recorded monophonic (Melodic algorithm) or polyphonic audio; offline analysis into note "blobs". Algorithms: Melodic, Percussive, Percussive Pitched, Polyphonic Sustain/Decay, Universal. "Whether the blobs are isolated or joined… depends on the way they were played or sung: staccato or legato." [V][E9]
- MIDI export: standalone "File > Export…" / plugin "Save as MIDI…" (third-party edition tables list Audio-to-MIDI from Assistant upward [V-secondary][E13]); inside Pro Tools 2020.11+ (ARA) Celemony says all algorithms "are available – including the polyphonic ones – regardless of the edition… even if it's the entry-level Melodyne essential" [V][E11b]. Semantics: "For each audio note, a MIDI note is created with the same position, length and pitch. The velocity of each MIDI note is derived from the amplitude of the audio note"; for vocals "breaths are not exported as MIDI notes". Pitch-bend export not documented. [V][E10][E11]
- Correction model (key UX lesson): each note has a pitch **center** separate from **drift** and **vibrato/modulation**. Correct Pitch macro: "At lower settings it affects only those notes that are wildly out of tune, leaving untouched those that are already quite close"; Pitch Drift slider reduces "slow wavering in pitch that is symptomatic of poor technique" while "more rapid fluctuations… vibrato, remain unaffected"; notes can snap "to the nearest degree of the current scale or… the nearest member of the current chord". Quantize Time macro similar. [V][E12]
- Price: a third-party comparison (updated 21 Nov 2023) says Essential costs "just over $100" and Studio is "almost 8x as expensive", and lists Audio-to-MIDI only for Assistant, Editor and Studio [V-secondary][E13]. The commonly quoted $99/$249/$399/$699 ladder is unverified, because celemony.com could not be fetched this session [R]. Closed source.

### Ableton Live — Convert Melody to New MIDI Track (Live 9+)
- Input: monophonic audio; manual explicitly suggests "record yourself singing, whistling, or playing a solo instrument". Offline (command on a clip). Output: MIDI clip on a new track with an Instrument Rack ("Synth to Piano" macro). [V][E14]
- Segmentation: "Live uses the transient markers in the original audio clip to determine the divisions between notes", so users fix splits by adding/moving/deleting transient markers before converting. Manual warns notes that "fade in or swell" may not be detected; recommends clear attacks, isolated, uncompressed audio. No pitch-bend output documented. [V][E14]
- Tech provenance: not stated in the manual. zplane lists Ableton as a partner and sells a neural offline monophonic "PITCHES" audio-to-MIDI SDK, but nothing found links the two; treat as unknown. [V for both facts; link unverified][E15][E16]
- Lesson: an onset-driven segmentation that the user can correct by editing markers is a cheap, understandable correction affordance. Breathy hums with soft onsets ("swells") are a known failure mode even for a major DAW.

### NeuralNote (Damien Ronssin, Tibor Vass) — open-source plugin
- v1.x (2023-03 → v1.1.0, 11 Jan 2025): Spotify **basic-pitch** inside a JUCE plugin (VST3/AU/Standalone; Win/macOS/Linux). "basic-pitch is run using RTNeural for the CNN part and ONNXRuntime for the feature part (Constant-Q transform calculation + Harmonic Stacking)"; CNN weights taken from the basic-pitch-ts TF.js model and split into 4 sequential RTNeural models. Offline, not real-time: CQT needs ">1s" chunks for low bins, the CNN adds "~120ms", and note creation runs backwards over posteriorgrams ("non-causal"). Features: polyphonic, pitch-bend detection, in-plugin **scale quantize** and **time quantize**, live parameter tweaking while auditioning. [V][E17][E18]
- **v2.0.0 (released 4 Oct 2026)** replaces basic-pitch with **MuScriptor** (Kyutai × Mirelo, arXiv 2607.08168, July 2026): a transformer with "103M to 1.4B parameters, compared with fewer than 17K for Basic Pitch"; multi-instrument; runs locally via `muscriptor.cpp` (C++/ggml, GGUF weights: ~210 MB small / 620 MB medium / 2.7 GB large). Real-time factors on Apple M1 Pro CPU: small ~2×, medium ~0.7×, large "not recommended". [V][E17]
- Licences (verified): NeuralNote code **Apache-2.0**; muscriptor.cpp **MIT** (GitHub API shows NOASSERTION because the LICENSE file stacks two MIT notices); MuScriptor code **MIT**; **MuScriptor weights CC BY-NC 4.0** (HF model cards for small/medium/large and the GGUF mirror) → research/eval only for Auralize. basic-pitch and basic-pitch-ts: **Apache-2.0** (basic-pitch v0.4.0, 16 Aug 2024; basic-pitch-ts v1.0.1, 5 Aug 2022, last push May 2023). [V][E17][E19][E20][E21]
- Lessons: (a) NeuralNote v1 is a working proof that basic-pitch runs on CPU in C++ with ONNX Runtime + RTNeural and that the TF.js weights are reusable; (b) "adjust parameters while listening" (note sensitivity, split sensitivity, min note length, then scale/time quantize) is the correction loop users accept; (c) note for Fork B/parent: MuScriptor is a 2026 newcomer worth a note-level evaluation, but its weights cannot ship.

### Klangio — Sing2Notes / Melody Scanner / Transcription Studio (cloud)
- Input: singing, humming, whistling via in-app recording, file upload or YouTube link; web, iOS, Android, desktop. Offline (upload → transcription "in seconds"); not real-time. Outputs: PDF sheet music, **MIDI (quantized and unquantized)**, MusicXML; "Edit Mode" for correcting notes afterwards. Free tier = unlimited 20-second demo transcriptions. [V][E22][E23]
- Pricing (vendor products page, Oct 2026): Instrument Pro $14.99/mo ($6.24/mo annual), Studio Pro $19.99/mo, Ultimate $29.99/mo (adds DAW plugin; the plugin produces "unquantized MIDI that preserves the natural timing"). REST API offered ("MusicXML, MIDI, PDF and Guitar Pro output, per-instrument AI models, chord recognition and beat tracking"). Closed, cloud-processed. [V][E23]
- Accuracy: no published metrics; vendor only says "The better the quality of the music, the better the transcription". The vendor claims are [V][E22]. A claim that the standalone Melody Scanner app has "stalled" appeared only in a search-result summary whose source page was not fetched [R].
- Lesson: offering both quantized and unquantized MIDI is the standard answer to "literal vs musical" output.

### ScoreCloud (DoReMIR Music Research AB; Stockholm-based per memory [R])
- Input: singing, humming, whistling, instruments, MIDI keyboard; ScoreCloud Studio (Win/macOS: free for 10 songs, "Plus" $5.99/mo), Songwriter ($11.99/mo, which adds lyrics), Express (iOS). Automatic key, tempo and chord detection, quantisation into notation; exports notation, MIDI, MusicXML. [V][E25]
- Vendor guidance, which doubles as a list of failure modes: "Singing with da-de-dum etc. is easier for ScoreCloud to understand than lyrics"; starting notes on "a 'hum' or a 'dum' produces a much clearer note start"; "does not know what your foot is tapping!… unless you record with a click-track"; "Sing or play fast songs a little slower and leave out ornamentation or 'wailing'. Short notes are generally not so clear in intonation and can be difficult to separate from slides and noise"; needs "more than just a few notes, measures or phrases" because it doesn't know the song, and key detection "might need more than a few bars"; humming pitch accuracy "usually high… as long as there is not too much sliding or ornaments"; rhythm is "the main area that needs editing" (it can "over-complicate the rhythmic values"). [V][E26][E27]
- Independent: Sound On Sound (Sam Inglis, Jan 2015): audio transcription "extremely effective" on singing, guitar and synth (at that time it worked only on audio recorded into the program). No quantitative accuracy published. [V][E28]
- Lesson: Auralize's count-in plus known tempo removes ScoreCloud's biggest problem, which was inferring tempo and metre from free performance. Steer users towards "da/dum" syllables.

### Logic Pro — Flex Pitch → "Create MIDI Track from Flex Pitch Data"
- Offline, built into Logic Pro (paid DAW, $199.99 one-off on the Mac App Store [R]). Apple: "Creating MIDI regions from an audio recording works best with monophonic material… Before creating the MIDI regions, it's a good idea to make any needed corrections to the audio after enabling flex. This could include timing corrections, missing or incorrectly pitched notes…" One MIDI region per audio region. [V][E29]
- Lesson: correct the note objects first, then export. The reliable workflow is detect → human fix → export, not one-shot conversion.

### Cubase / Nuendo — VariAudio → Extract MIDI
- Offline. The Extract MIDI dialog is the most explicit published "literal vs clean" control set [V][E30]:
  - Pitch mode: "Just Notes and No Pitchbend Data"; "Notes and Static Pitchbend Data" (one bend per segment, i.e. the note's fine-tuning offset); "Notes and Continuous Pitchbend Data" ("pitchbend events that correspond to the micro-pitch curve"); bend range 1–24 semitones; also Note Expression pitch-bend or VST3 tuning curves.
  - Volume mode: "Fixed Velocity", "Dynamic Velocity" ("according to the amplitude of the audio signal"), or a continuous volume controller curve (CC) or Note Expression volume.
- User experience (Steinberg forum): extracted vocal MIDI "is Not the same as the melody of the Vocal"; vibrato misread as drift and turned into pitch-bend noise. Suggested fixes: disable pitch bend, use fixed velocity, "Straighten Curve" and "Quantize Pitch" before extracting. [V][E31]
- Lesson: expose three explicit tiers (notes only / notes + per-note detune / notes + continuous curve) and two velocity tiers. In Strudel terms: plain `note()`, `note()` with per-note fractional detune, or note plus vibrato/pitch-envelope params.

### FL Studio — NewTone
- Offline pitch editor (included in FL Studio All Plugins Edition, or sold separately). Analyses audio into note slices with pitch and volume; "Send to piano roll — Sends the detected notes to the Piano roll as MIDI data"; "Save as MIDI". Global correction knobs: **Center** ("Scales all notes toward 100% nearest pitch"), **Variation** ("Controls vibrato and pitch errors"), **Transition** ("pitch transition speed between notes"); "Snap to scale" applies when moving notes. A slice tool splits wrongly merged notes. [V][E32]
- Lesson: like Melodyne, it splits pitch into center / variation (vibrato, drift) / transitions (glides). That maps directly to note / vib / portamento parameters.

### Samplab — discontinued
- Polyphonic audio-to-MIDI, stem separation and chord detection (plugin + browser), with **server-side** processing. The vendor announced shutdown: support ends **17 Sep 2026**, after which "it will not be possible to upload new audio files"; a final fully offline Resynthesizer build is offered to paying users. [V][E33]
- Lesson: products that depend on a cloud transcription back end can vanish. This is an argument for Auralize's local-only design. Not voice-specific.

### AnthemScore (Lunaverus) — polyphonic audio → sheet music
- Local desktop app (Win/macOS/Linux) plus web version; CNN-based note detection; tempo and beat detection with tap-to-set downbeats; editing (time/key signatures, triplets, per-measure tempo). One-off price: Lite $29, Professional $39 (MIDI/MusicXML), Studio $99. Version 6. Aimed at instrumental and polyphonic audio, not specifically voice. No accuracy claims. [V][E34]
- Lesson: "tap the downbeats" is a cheap way to get the grid when tempo is unknown. Auralize already has the grid.

### Google Hum to Search (Nov 2020) — retrieval, not transcription
- "produces an embedding of a melody from a spectrogram of a song without generating an intermediate representation"; trained on pairs of hummed or sung audio and recordings with triplet loss. Augmentation: random pitch/tempo shifts; **SPICE**-extracted pitch turned into "a melody consisting of discrete audio tones", later replaced by "a neural network that generates audio resembling an actual hummed or whistled tune". Database over 500k songs. No note or MIDI output, no accuracy numbers. [V][E35]
- Lesson for training data: synthesising "hummed" renditions from pitch tracks (f0 → tone or neural hum vocoder) is a proven way to bridge the domain gap between hum and studio audio. This is relevant if Auralize ever fine-tunes a note model on Runpod.

### Jam Origin MIDI Guitar 3 — real-time polyphonic tracker for guitar
- Marketed for guitar (separate Bass and Cello products); "can generate MPE or standard MIDI"; MG3 still "in beta testing phase", MG2 recommended for production. The product page does not claim voice support. [V][E36]
- Not a target tool for voice. Its lesson is MPE/per-note bend as the expressive output format.

### Widisoft WIDI Recognition System 4.6 — legacy audio-to-MIDI
- Windows/macOS; offline polyphonic transcription plus a "Realtime recognition module" from microphone, including "controlling a synthesizer with an 'analog' instrument or singing"; tunable "recognition presets"; Professional vs Standard editions; free trial. No release date shown; the site cites Win 11 and macOS 14 support. No accuracy claims. [V][E37]

### Melotranscript (SampleSumo) — historical commercial singing transcriber, independently benchmarked
- The only commercial singing transcriber found with an **independent, published note-level evaluation**: Molina et al., ISMIR 2014 compared Gómez & Bonada (2013), Ryynänen (2008) and **Melotranscript 4** ("the commercial version derived from the research carried out by Mulder et al.… based on an auditory model"; demo from SampleSumo) on their cross-annotated amateur-singing dataset. Conclusion: "method (c) [Melotranscript] seems to be the best one in most measures, mainly due to a better performance in segmentation and voicing". Results appear only as a bar chart (Fig. 2), so no exact numbers are quotable. [V][E38]
- Cross-cutting findings from the same paper: the incorrect-onset rate (OBOn) was "equally high (20%) in all methods", because "onset detection within a range of ±50ms is very restrictive in the case of singing voice with lyrics"; "all methods… have problems with pitch bendings at the beginning of the notes, since they tend to split them". Gómez & Bonada tends to split notes, Ryynänen to merge them. The baseline (YIN, round to nearest MIDI, drop notes <100 ms) was "clearly worse". [V][E38]

### Sonic Visualiser + Tony (C4DM, Queen Mary University of London) — open reference
- Tony: "high quality pitch and note transcription… primarily for use with solo vocal recordings"; pYIN f0 + HMM note tracking; correction UX: "alternative pitch track selection, octave shift, and easy note split, merge and deletion". **GPL-2.0** (GitHub `sonic-visualiser/tony`); latest release **v2.1.1** (GitHub release dated 9 Aug 2025; last push Jul 2024). Sonic Visualiser **GPL-2.0**, v5.2.1 (21 Mar 2025). pYIN Vamp plugin `c4dm/pyin` GPL-2.0, tags up to v1.2. [V][E39][E40]
- Paper: Mauch, Cannam, Bittner, Fazekas, Salamon, Dai, Bello, Dixon, "Computer-aided Melody Note Transcription Using the Tony Software: Accuracy and Efficiency", TENOR 2015. Accuracy figures are covered in the note-transcription section, not here. [V citation][E39]
- Lesson: Tony's "show alternatives + one-click octave shift + split/merge" is the reference correction UI for semi-automatic note transcription. Auralize can mirror it in the timeline: click a note to cycle its octave or candidate pitch, and drag to split or merge.

### Spotify basic-pitch web demo (basicpitch.spotify.com; formerly basicpitch.io)
- "Press record and sing a ditty into your computer. Or drop a recording of any single instrument"; "a free audio-to-MIDI converter with pitch bend detection"; the output MIDI is meant to be fixed in a DAW ("Download the MIDI file to fine tune and make corrections"). [V][E41]
- Runs in the browser: the page shows "Downloading model" / "Downloading SoundFont"; Spotify's blog says "it even works in your web browser"; the TS/TF.js library is `@spotify/basic-pitch` (basic-pitch-ts, **Apache-2.0**). A secondary 2026 review says it "processes audio locally, nothing uploaded". Model: "<20 MB peak memory and <17K parameters", "faster than real time on most modern computers". [V][E21][E42][E43]
- Tunable knobs (Python `predict()`, verified in source): `onset_threshold`, `frame_threshold`, `minimum_note_length` (ms), `minimum_frequency`/`maximum_frequency`, `multiple_pitch_bends`, `melodia_trick` (default True), `midi_tempo`. The demo's sliders (note segmentation, model confidence, min/max pitch, min note length, include pitch bends, MIDI tempo) are recalled, not verified, because the page is JS-rendered. [V source][R demo UI][E21b]
- Practitioner complaint (secondary): NeuralNote/basic-pitch "exports at 120 BPM by default, and it adds pitch bends you may want to strip". [V-secondary][E43]

### 2024–2026 entrants and AI music apps (do they actually transcribe notes?)
- **NeuralNote v2 / MuScriptor** (Oct 2026): see above. A real, local, open-code note transcriber, but the weights are CC BY-NC 4.0. MuScriptor paper: Rouard, Krause, Roebel, Simon-Gabriel, Défossez, "MuScriptor: An Open Model for Multi-Instrument Music Transcription", arXiv 2607.08168 (v1 9 Jul 2026, v2 3 Aug 2026). The CC BY 4.0 shown on arXiv covers the paper only, not the weights. [V][E17][E20][E20b]
- **Mirelo "Audio-to-MIDI Pro"** (Mirelo, MuScriptor co-developer): a browser/cloud product, "Free to start" [V][E44]. A secondary ranking says it "takes a finished stereo mix and returns a separate labelled MIDI track per instrument", with a free tier of about 33 min/month and paid tiers of €20 or €99 per month, and calls its accuracy "unproven" [V-secondary][E43]. Cloud, so it doesn't fit Auralize.
- **Songscription** (AI audio→sheet music, ~$9.99/mo, piano-focused) and **RipX** (Hit'n'Mix; the secondary ranking put it "last for MIDI specifically, citing excessive pitch bends"). Neither is voice-specific. [V-secondary][E43]
- The same secondary ranking (Futureproof Music School, updated 19 Aug 2026) recommends for sung content "NeuralNote first, Melodyne assistant ($249) when accuracy matters"; calls Cubase VariAudio "quietly the best built-in", Reaper ReaTune "repeatedly recommended for guitar and voice", and Ableton's converter "the most complained-about tool in the category". It is a forum-consensus article, not a measured test (its one cited "independent shootout" was on polyphonic guitar). [V-secondary][E43]
- **Suno Studio**: the page mentions only MIDI-controller *input* ("Plug in a MIDI controller to play chords, basslines and melodies on built-in synths"); no hum→notes transcription found. **Moises**: the features page lists real-time key & chord detection and stem generation, but no audio-to-MIDI. **BandLab, Udio**: not checked (session search budget exhausted) [unverified]. None of the checked generative apps exposes hum→note transcription. [V][E45][E46]
- **FL Studio**: a 2026 guide confirms NewTone is still FL's built-in route for monophonic vocals; polyphonic conversion is done with an external basic-pitch browser tool, not a native FL feature. [V-secondary][E47]

### Mobile apps
- **Sing2Notes** (Klangio; iOS/Android/web) and **ScoreCloud Express** (iOS) are covered above. [V]
- **Hum On!**: recalled as a Korean app that turns a hummed melody into notes and auto-generated accompaniment. **Could not verify** the developer, current status or features: the session's web-search budget was exhausted and a guessed store URL returned 404. [R]


## 7.4 UX lessons for Auralize (concrete)

- **Output tiers (from VariAudio, imitone and Dubler).** *Clean*: notes only, snapped to the locked or detected key, quantized to the grid, velocity in 2–3 levels. *Expressive*: adds per-note detune (fractional note or detune param), vibrato params when steady modulation is detected (rate/depth), glide/pitch-envelope at note starts, and velocity from onset loudness. *Literal* belongs to Replicate mode, not Perform. Write Clean by default; Expressive is one toggle and re-renders the same note list.
- **One "Tidy ↔ Literal" slider** that maps to transition penalty, minimum note length and snap strength, i.e. Dubler's stickiness and imitone's lock→sweep. Re-running is instant because analysis is cached. NeuralNote shows that users like retuning while listening.
- **A key prior.** Use the project key/scale if set (like imitone and Dubler's key lock). Otherwise estimate it from the take, show it, and let one click change it. Represent output as scale degrees (`n("0 2 4").scale(...)`) when a key is locked, which matches the "snap to nearest degree of the current scale" behaviour of Melodyne and NewTone.
- **Octave policy.** Auto-place in the preset instrument's comfortable range (imitone's shift up/down per instrument: "great for bass… great for flute"). Show octave as an editable chip and support one-click octave shift per note or phrase, as in Tony.
- **Onset coaching and repeated notes.** In the count-in UI, suggest "da/dum" syllables (ScoreCloud, imitone attack mode). Split same-pitch notes on energy/consonant onsets. Treat soft swells (Ableton's documented failure) and note-initial scoops (Molina 2014) explicitly: merge a scoop into the following note and optionally emit it as a pitch-envelope glide instead of a separate note.
- **Correction loop.** Click a note to cycle octave or alternative pitch candidates (Tony), drag to split/merge (Tony, NewTone slice tool), nudge onsets (Ableton transient markers). Every edit rewrites the Strudel code, and edits double as per-user calibration data (optional learning).
- **Calibration.** Accept a short optional calibration in the Dubler style: hold a few comfortable notes to learn range, tuning offset and noise floor. Dubler's mic calibration and per-user trigger training show users tolerate this when it's quick.
- **Expectation setting.** Reviews show users blame the tool when amateurs drift. Show a "tuning drift" indicator and the detected key so users understand why notes snapped where they did (Melodyne's centre-vs-drift view is the model).


## 7.5 References (Fork E)

- [E1] imitone home page. https://imitone.com/
- [E2] imitone manual. https://imitone.com/manual/
- [E3] imitone changelog (Beta 0.13.2, 3 May 2024). https://imitone.com/beta/changes.txt — itch.io page (0.13.1b, 3 May 2024; $29+). https://imitone.itch.io/imitone — devlog 0.12.0 "Multi-Voice" (7 Nov 2021). https://imitone.itch.io/imitone/devlog/539965/imitone-0120-plugin-gui-and-multi-voice
- [E4] KVR forum thread on imitone (seen in search results; not fetched). https://www.kvraudio.com/forum/viewtopic.php?t=408173&start=210 ; Gearspace thread https://gearspace.com/board/music-computers/919935-imitone-wow-best-live-voice-midi-ive-ever-seen.html
- [E5] Vochlea, "How to use pitch to MIDI with Dubler 2". https://vochlea.com/learn/using-pitch
- [E6] Vochlea Dubler 2 product page. https://vochlea.com/products/dubler2 (mic calibration how-to, search snippet only: https://vochlea.com/learn/calibrating-your-mic-on-windows)
- [E7] Sound On Sound, Vochlea Dubler 2 review (Nov 2021). https://www.soundonsound.com/reviews/vochlea-dubler-2
- [E8] MusicTech, Vochlea Dubler 2 review (30 Sep 2021, 8/10). https://musictech.com/reviews/software-instruments/vochlea-dubler-2-review/
- [E9] Melodyne 5 manual, "Audio characteristics and algorithms". https://helpcenter.celemony.com/M5/doc/melodyneStudio5/en/M5tour_AudioAlgorithms?env=standAlone
- [E10] Melodyne 5 manual, "Audio to MIDI" (stand-alone). https://helpcenter.celemony.com/M5/doc/melodyneStudio5/en/M5tour_ExportMIDI_standalone
- [E11] Melodyne 5 manual, Audio to MIDI in other DAWs (search snippet). https://helpcenter.celemony.com/M5/doc/melodyneAssistant5/en/M5tour_ExportMIDI_otherDAWs
- [E11b] Melodyne 5 essential manual, Pro Tools Audio to MIDI. https://helpcenter.celemony.com/M5/doc/melodyneEssential5/en/M5tour_ExportMIDI_ProTools?env=proTools
- [E12] Melodyne 5 manual, Correct Pitch Macro. https://helpcenter.celemony.com/M5/doc/melodyneStudio5/en/M5tour_MacroPitch?env=dawsWithAra
- [E13] Whipped Cream Sounds, Melodyne 5 version comparison (updated 21 Nov 2023; secondary). https://www.whippedcreamsounds.com/compare-melodyne-versions/
- [E14] Ableton Live 12 Reference Manual, "Converting Audio to MIDI". https://www.ableton.com/en/manual/converting-audio-to-midi/
- [E15] zplane licensing, technology list (PITCHES, DRUMS, 4TUNE). https://licensing.zplane.de/technology
- [E16] zplane licensing home (partner logos incl. Ableton). https://licensing.zplane.de/
- [E17] NeuralNote README (v2.0.0, released 2026-10-04; GitHub API: Apache-2.0, last push 2026-10-04). https://github.com/DamRsn/NeuralNote
- [E18] NeuralNote README at v1.1.0 (released 2025-01-11). https://github.com/DamRsn/NeuralNote/tree/v1.1.0
- [E19] muscriptor.cpp (MIT LICENSE file; created 2026-09-16). https://github.com/DamRsn/muscriptor.cpp
- [E20] MuScriptor code (MIT; v0.3.0, 2026-08-05) https://github.com/muscriptor/muscriptor — weights (HF, cc-by-nc-4.0) https://huggingface.co/MuScriptor — GGUF mirror (cc-by-nc-4.0) https://huggingface.co/DamRsn/muscriptor-gguf
- [E20b] Rouard et al., "MuScriptor: An Open Model for Multi-Instrument Music Transcription", arXiv:2607.08168 (v1 9 Jul 2026). https://arxiv.org/abs/2607.08168
- [E21] spotify/basic-pitch (Apache-2.0; v0.4.0, 2024-08-16) https://github.com/spotify/basic-pitch — spotify/basic-pitch-ts (Apache-2.0; v1.0.1, 2022-08-05; npm @spotify/basic-pitch) https://github.com/spotify/basic-pitch-ts
- [E21b] basic-pitch `predict()` parameters. https://github.com/spotify/basic-pitch/blob/main/basic_pitch/inference.py
- [E22] Klangio Sing2Notes https://klang.io/sing2notes/ ; Klangio blog (19 Dec 2024) https://klang.io/blog/how-to-find-out-the-melody-and-lyrics-of-singing-automatically/
- [E23] Klangio products and pricing. https://klang.io/products/
- [E25] ScoreCloud home and pricing. https://scorecloud.com/
- [E26] ScoreCloud, "Humming to Sheet Music". https://scorecloud.com/learn/humming-to-sheet-music/
- [E27] ScoreCloud Support & FAQ. https://scorecloud.com/support/
- [E28] Sound On Sound, DoReMIR ScoreCloud review (Jan 2015). https://www.soundonsound.com/reviews/doremir-scorecloud
- [E29] Apple, Logic Pro User Guide, "Create MIDI from audio using Flex Pitch". https://support.apple.com/guide/logicpro/create-midi-from-audio-recordings-lgcpe2fd1b83/mac
- [E30] Steinberg, Extract MIDI dialog (Nuendo 8 / Cubase docs). https://archive.steinberg.help/nuendo/v8/en/cubase_nuendo/topics/sample_editor_variaudio/sample_editor_variaudio_midi_extract_dialog_r.html (current Cubase 15 page: https://www.steinberg.help/r/cubase-pro/15.0/en/cubase_nuendo/topics/sample_editor_variaudio/sample_editor_variaudio_midi_extract_from_audio_t.html)
- [E31] Steinberg forum, "VariAudio – extract MIDI from vocal… Enormously Ugly". https://forums.steinberg.net/t/variaudio-extract-midi-from-vocal-onto-instrument-track-enormously-ugly/593914
- [E32] Image-Line, FL Studio manual, NewTone. https://www.image-line.com/fl-studio-learning/fl-studio-online-manual/html/plugins/Newtone.htm
- [E33] Samplab shutdown notice. https://samplab.com/
- [E34] Lunaverus AnthemScore. https://www.lunaverus.com/
- [E35] C. Frank, "The Machine Learning Behind Hum to Search", Google Research blog, 12 Nov 2020. https://research.google/blog/the-machine-learning-behind-hum-to-search/
- [E36] Jam Origin MIDI Guitar 3. https://jam.live/products/MG3/
- [E37] Widisoft WIDI Recognition System. https://www.widisoft.com/english/products.html
- [E38] E. Molina, A. M. Barbancho, L. J. Tardón, I. Barbancho, "Evaluation framework for automatic singing transcription", ISMIR 2014. https://archives.ismir.net/ismir2014/paper/000298.pdf
- [E39] Tony home page https://www.sonicvisualiser.org/tony/ ; GitHub (GPL-2.0; release v2.1.1 dated 2025-08-09) https://github.com/sonic-visualiser/tony
- [E40] Sonic Visualiser (GPL-2.0; v5.2.1, 2025-03-21) https://github.com/sonic-visualiser/sonic-visualiser ; pYIN Vamp plugin (GPL-2.0) https://github.com/c4dm/pyin
- [E41] Spotify Basic Pitch web demo. https://basicpitch.spotify.com/
- [E42] Spotify Engineering, "Meet Basic Pitch" (Jun 2022). https://engineering.atspotify.com/2022/06/meet-basic-pitch/
- [E43] J. von Seggern, "The Best Audio to MIDI Converters in 2026, Ranked", Futureproof Music School (updated 19 Aug 2026; secondary, forum-consensus). https://futureproofmusicschool.com/blog/best-audio-to-midi-converters
- [E44] Mirelo home page (Audio-to-MIDI Pro). https://www.mirelo.ai/
- [E45] Suno Studio page. https://suno.com/studio
- [E46] Moises features page. https://moises.ai/features/
- [E47] SoundToMIDI blog, "FL Studio Audio to MIDI: NewTone or Browser?" (21 Aug 2026; secondary). https://soundtomidi.com/blog/fl-studio-audio-to-midi/

Not verified / gaps: Hum On! (developer, status); BandLab and Udio features; exact current Melodyne prices; Ableton's audio-to-MIDI technology vendor; MusicRadar's Dubler 2 review text (page body not retrievable); VI-Control user comparison threads (HTTP 403); Tony TENOR-2015 accuracy and efficiency numbers (left to the note-transcription section).


<!-- ===== begin part 02-parts/X-crosscutting.md ===== -->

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


<!-- auto-assembled 2026-10-05T01:19:54 -->
