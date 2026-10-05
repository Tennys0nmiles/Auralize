# 01: Vocal percussion (beatbox → Strudel drums)

_Session 2, 2026-10-05. Rebuilt from the previous session's working files (`/mnt/data/Auralize/ext/prev-scratchpad/exp/`, `ADTOF-pytorch`, `vp-pylib`), which had produced experiments but no notes. Tags: **[V]** verified in a primary source this session; **[V-ref]** seen only as a reference in a verified paper; **[M]** measured here; **[D]** derived; **[R]** recalled, unverified._

## 0. Key takeaways

1. **Segment-and-classify is the right architecture, and per-user calibration matters more than the model.** Every working system (LVT, Delgado's VPT work, Dubler, Bace, Beatrice) detects onsets first and then classifies each hit. Amateurs vocalise the same drum in very different ways, so user-specific classifiers win.
   - Delgado et al. 2022 (SMC, arXiv 2204.04646), Table 3: the best **user-based** k-NN on learned syllable-level embeddings reaches **.899** participant-wise accuracy; a **user-agnostic** HMM speech-recognition model reaches **.725** [V]. The two numbers come from different model families, so read them as "user-based beats user-agnostic", not as a controlled ablation.
   - Ramires 2018 (LVT, arXiv 1811.02406) argues the same, with a k-NN trained on each user's own vocalisations [V].
2. **Onsets are easy; timing precision is the real constraint.** On AVP improvisations, librosa-only onset functions with 2-fold-tuned thresholds reach **F = 0.92–0.95 at ±50 ms** [M]. At ±25 ms, F drops to 0.82–0.90, and HFC has a mean bias of −8 ms. A 16th note at 120 BPM is 125 ms, so ±25 ms is adequate for grid quantisation, but onset bias must be compensated per method (§3.1).
3. **A real-drum transcription model does not transfer to voices.** ADTOF (Frame-RNN trained on real drum recordings, PyTorch port) scored kick F = 0.0005, snare 0.02 and hi-hat 0.11 on AVP at its default thresholds, and at best 0.09 / 0.11 / 0.47 after a threshold sweep [M]. Do not build Perform-drums on a drum-audio ADT model.
4. **Calibrated hand-crafted features win (measured, §3.3):** k-NN on ~60 MFCC/spectral/envelope features reaches 0.82 mean accuracy (4 classes) with full calibration and 0.80 with 5 examples per sound, vs 0.56–0.63 zero-shot; generic AudioSet embeddings do worse (0.67–0.78).
5. **Patents shape the design** (details in [08-verification.md](08-verification.md)):
   - US 11,978,473 B1 (Bace) claims a *CNN* whose input layer is sized to the user's recorded sounds (kick + snare at least).
   - US 12,437,735 B2 (ByteDance, granted 2025-10-07) claims a *neural network trained on beatbox samples that produces an activation map with activation times* from a spectrogram, decoded into a transcript with instrumental music.
   - **Lower-risk design:** DSP onsets + per-hit features from a *generic* pretrained embedding + **k-NN / prototype calibration** (no CNN trained on the user's sounds, no beatbox-trained activation network). This is also what the evidence favours.
6. **Nobody outputs Strudel from beatboxing** (track 6 checked GitHub and code search: 0 results) [V, track 6].

## 1. Literature

| Work | What it shows | Status |
|---|---|---|
| Kapur, Benning & Tzanetakis 2004, "Query-by-beat-boxing: music retrieval for the DJ" (ISMIR) | Early beatbox → drum-loop retrieval | [V-ref] |
| Nakano, Ogata, Goto & Hiraga 2004, drum pattern retrieval by voice percussion | Onomatopoeia-based recognition of voice percussion | [V-ref] |
| Hazan 2005, "Towards automatic transcription of expressive oral percussive performances" (IUI) | Segment-and-classify with tree classifiers | [V-ref] |
| Sinyor et al. 2005 (ISMIR), beatbox classification | Feature-based classification of beatbox sounds | [V-ref] |
| Stowell & Plumbley 2008/2010, beatboxset1 and "Delayed decision-making in real-time beatbox percussion classification" (JNMR) | Waiting ~tens of ms after onset improves classification; a latency/accuracy trade-off | [V-ref] |
| Hipke, Toomim, Fiebrink & Fogarty 2014, "BeatBox: end-user interactive definition and training of recognizers for percussive vocalizations" (AVI) | End-user training of a personal recogniser: the interaction model Auralize needs | [V-ref] |
| Picart, Brognaux & Dupont 2015 (ICASSP), human beatbox recognition | Comparative study, HMM-based | [R] |
| Ramires 2018, LVT (arXiv 1811.02406) | Max for Live device; onset → features → **k-NN trained per user**; introduces the LVT dataset | [V] |
| Delgado, McDonald, Xu & Sandler 2019/2020, AVP dataset (arXiv 2009.11737) | 28 amateurs, 9,780 utterances, onset baselines | [V] |
| Evain et al. 2020, beatbox recognition with Kaldi (HAL hal-02896690) | ASR toolkit applied to boxemes | [V-snippet] |
| Delgado et al. 2021, "Learning models for query by vocal percussion" (ICMC, arXiv 2110.09223) | Compares classical ML and CNNs, augmentation, speed and stability | [V] |
| Delgado et al. 2022, "Deep embeddings for robust user-based amateur vocal percussion classification" (SMC, arXiv 2204.04646) | Embeddings learnt with syllable-level supervision + per-user k-NN = best; instrument-level supervision is worst among embeddings; user-agnostic HMM worst overall | [V] |
| Mehrabi et al. 2018 (ICASSP), vocal-imitation-based drum sample retrieval with conv auto-encoders | Retrieval of drum *samples* from imitations, relevant to kit choice | [V-snippet] |
| Drum-to-vocal-percussion conversion 2025 (arXiv 2509.16862; ISMIR 2025 LBD real-time version) | The reverse direction (drums → VP) with RAVE; useful as a data-augmentation source | [V] |
| TRIA, "The Rhythm In Anything" (arXiv 2509.15625) | Beatbox or tapping prompt + drum-timbre prompt → drum *audio* (not symbolic) | [V, track 6] |

## 2. Datasets

| Dataset | Content | Licence | Use for Auralize |
|---|---|---|---|
| **AVP** (Zenodo 3250230, 219 MB; on SSD at `/mnt/data/Auralize/datasets/AVP`) | 28 amateurs, 9,780 utterances, 280 files, MacBook Pro built-in mic; "Personal" (own boxemes) and "Fixed" (prescribed boxemes) subsets; isolated takes per class plus an annotated improvisation per participant; classes kd, sd, hhc, hho | **CC BY 4.0** [V, Zenodo API] | Main evaluation set; may also be shipped or used for training with attribution |
| **LVT** (Ramires; GitHub `aframires/Live-Vocalised-Drum-Transcription`) | 20 participants, 841 boxemes, 3 classes (kick, snare, hi-hat) [V, Delgado 2022 Table 1] | **No licence file** in the repo [V, GitHub API] → treat as all rights reserved | Evaluation only, after asking the author |
| **AVP-LVT** expanded annotations (Delgado 2022) | Syllable/phoneme-level labels for both sets | Published with the paper; licence not checked | Evaluation |
| **beatboxset1** (Stowell 2008; on SSD) | ~14 clips by experienced beatboxers from humanbeatbox.com forum users, two annotators | **CC BY-SA 3.0** [V, `about_beatboxset1.txt`] | Evaluation of expert beatboxing; share-alike if redistributed |

Gap: no large, commercially clean dataset of amateur beatboxing recorded against a click with grid-level ground truth. The owner's own recordings (see PROTOTYPE.md) fill this for evaluation.

## 3. Measurements on AVP (previous session's scripts, re-checked)

Scripts and logs: `/mnt/data/Auralize/ext/prev-scratchpad/exp/` (`onsets_eval.py`, `adt_transfer.py`, `features.py`, `classify_eval.py`). AVP improvisation files, ground-truth onsets, mir_eval onset F-measure.

### 3.1 Onset detection [M]
2-fold protocol: thresholds tuned on even-numbered participants and reported on odd-numbered ones, and vice versa; 53 improvisation files; 22.05 kHz, hop 128 (5.8 ms).

| Onset function | F @ ±50 ms | P | R | F @ ±25 ms | mean offset (ms) | mean abs offset (ms) | cost (ms per audio s) |
|---|---|---|---|---|---|---|---|
| HFC (positive diff of log HFC) | **0.954** | 0.951 | 0.959 | 0.817 | −8.3 | 13.7 | 1.9 |
| SuperFlux (librosa recipe) | 0.929 | 0.934 | 0.929 | 0.858 | −1.6 | 8.5 | 7.0 |
| Spectral flux on log-mel | 0.925 | 0.929 | 0.927 | 0.859 | +6.0 | 11.7 | 3.8 |
| log-RMS difference | 0.921 | 0.907 | 0.939 | **0.899** | −3.3 | **7.0** | **0.16** |

Reading: all are cheap enough to run in JS on a take. HFC finds the most hits; log-RMS places them most precisely. A practical detector is HFC for detection with each onset refined to the local energy rise (log-RMS), then shifted by the measured input latency.

### 3.2 Transfer of a real-drum ADT model [M]
ADTOF Frame-RNN (PyTorch port in `/mnt/data/Auralize/ext/ADTOF-pytorch`; weights **CC BY-NC-SA 4.0**, so evaluation only), mapped kick ← BD, snare ← SD, hi-hat (hhc + hho) ← HH, ±50 ms:

| | kick F | snare F | hi-hat F |
|---|---|---|---|
| default thresholds | 0.0005 | 0.023 | 0.113 |
| best global threshold scale (0.05) | 0.091 | 0.111 | 0.470 |
| oracle per-file channel | 0.274 | 0.289 | 0.452 |
| "any onset" (all classes merged), threshold scale 0.1 | 0.51 | | |

The model mostly stays silent on vocal kicks and snares. This matches Delgado's finding that instrument-level supervision transfers poorly across vocalisation styles.

### 3.3 Per-hit classification [M]
`features.py` (session 1, finished in session 2) computed per-hit features for all 9,221 AVP events: hand-crafted (MFCC, spectral and envelope, ~60-d), a 40×24 log-mel patch, the EfficientAT mn04 embedding and CED-tiny AudioSet logits. `classify_eval.py` classifies each participant's **improvisation** hits (ground-truth onsets; 4 classes kd/sd/hhc/hho) and reports the **mean per-participant accuracy**. Only the **Personal** subset (28 participants, own vocalisations) finished; the Fixed half was cut off by a time limit. Log: `spikes/vocal-percussion/classify_log.txt`.

| Features | Classifier | A: calibrated on own isolated takes | D: K-shot own examples (1 / 3 / 5 / 10) | B: zero-shot, other participants | C: others + own | E: zero-shot from the other subset |
|---|---|---|---|---|---|---|
| **hand-crafted** | k-NN | **0.821** | 0.666 / 0.787 / **0.802** / 0.805 | 0.559 | 0.725 | 0.558 |
| hand-crafted | logistic reg. | 0.819 | 0.668 / 0.784 / 0.803 / 0.805 | **0.632** | 0.734 | 0.545 |
| log-mel patch | k-NN / LR | 0.806 / 0.812 | – | 0.575 / 0.596 | 0.693 / 0.734 | 0.605 / 0.519 |
| EfficientAT mn04 | k-NN / LR | 0.754 / 0.780 | k-NN 0.573 / 0.635 / 0.667 / 0.699 | 0.533 / 0.515 | 0.663 / 0.655 | 0.532 / 0.563 |
| CED-tiny logits | k-NN / LR | 0.673 / 0.725 | – | 0.527 / 0.512 | 0.593 / 0.648 | 0.532 / 0.502 |
| hand + EfficientAT | k-NN | 0.789 | 0.615 / 0.674 / 0.700 / 0.740 | 0.549 | 0.697 | 0.556 |

Adding a zero-shot prior to the K-shot logistic regression *hurt* (hand-crafted, K = 5: 0.712 with the prior vs 0.803 without).

**Reading:**
- **Per-user calibration is worth ~+20–25 points** over zero-shot (0.80–0.82 vs 0.56–0.63), confirming Delgado et al. **5 examples per sound reach ~98% of the full-calibration accuracy.**
- **Cheap hand-crafted features beat the generic AudioSet embeddings** for this task (0.82 vs 0.75–0.78 EfficientAT, 0.67–0.73 CED), and combining them didn't help. Delgado's .899 used embeddings *trained on vocal-percussion syllables*; generic sound-event embeddings are not a substitute.
- Our 0.82 is a strict number: 4 classes including closed vs open hi-hat (a common confusion), amateur vocalisations on a laptop mic, improvisations scored against isolated-take calibration.
- **Design consequence:** start Perform-drums with **hand-crafted features + k-NN, 5 calibration examples per sound**; drop the zero-shot prior once the user has calibrated; treat embeddings as optional. This also keeps the design far from both patents (no neural network at all).

## 4. Recommended pipeline for Perform-drums

1. **Record against the click** with count-in; AGC, noise suppression and echo cancellation off; measured round-trip latency subtracted.
2. **Onsets:** HFC detection, refined by log-RMS rise; minimum inter-onset gap ~40 ms. Optionally a "delayed decision" window of ~20–50 ms after each onset for classification features (Stowell & Plumbley).
3. **Per-hit features:** hand-crafted (MFCC means and deltas, spectral centroid/flatness, envelope attack/decay, low-band energy ratio). A frozen generic embedding did *not* help on AVP (§3.3); keep it optional.
4. **Classification:**
   - zero-shot prior: a small model trained on AVP (CC BY 4.0) over the four classes, used only before calibration;
   - **calibration:** the user records ~5 examples of each sound they use; prototype / k-NN classification in feature space; every correction the user makes in the UI becomes a new labelled example.
   - Labels are *the user's own sound classes*, mapped to Strudel sample names (`bd`, `sd`, `hh`, `oh`, plus `rim`, `cp`, `lt`… when users add more).
5. **Quantise** to the project grid (16ths by default; triplets per bar if they fit better), keeping velocity from peak loudness (`.gain()` or `.velocity()`).
6. **Emit Strudel**: one `s("…")` line per class or one combined mini-notation line, e.g. `s("bd ~ sd ~, hh*8").bank("RolandTR909")`; choose the bank by embedding similarity between the user's hits and each bank's samples (track 3).

### Failure cases to test
- Kick vs closed hi-hat confusion is low; **snare vs open hi-hat** and **"k" vs "t"** confusions are the common ones.
- Hits faster than ~60 ms apart (rolls), flams, and hits overlapping a hum or bass line.
- Breath noise and mic-handling thumps detected as kicks.
- Laptop mics with built-in AGC compress dynamics and flatten velocity.

## 5. Open questions / TODO
- Finish the Fixed-subset half of §3.3 (cut off by a time limit; same script).
- Contact Ramires about an LVT licence (evaluation only for now).
- Measure the zero-shot vs 5-shot gap on the owner's own recordings, with their mic.
