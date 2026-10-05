# 02 — Melody transcription for Auralize: hum, sing or whistle → quantized notes → Strudel (WORK IN PROGRESS)

_Snapshot saved 2026-10-05 ~01:20 EDT, on the coordinator's instruction, because the session may end._

**Status of this file**
- **Complete:** Section 3 (datasets, Fork C), Section 7 (tools, Fork E) and the cross-cutting part (X: recording front-end, runtimes, metrics, calibration evidence).
- **In progress (partial text below):** Section 1 (f0 estimators, Fork A, local CPU benchmark running), Section 2 (note-level transcription, Fork B) and Sections 4–6 (rhythm, pitch cleanup, expression and Strudel API, Fork D).
- **Draft only:** Section 8 (pipeline recommendation), as preliminary bullets at the end of this header.
- Tags throughout: **[V]** verified against a primary source this session; **[R]** recalled and unverified; **[D]** derived here; **[V-snippet]** seen only in a search-result summary; **[V-secondary]** checked against a third-party page.
- Benchmark scripts and results: `/mnt/data/Auralize/ext/f0bench/` (bench.py, estimators.py, setup_venv.sh, results/, logs/) and `/mnt/data/Auralize/ext/notes-bench/`, both in progress by Forks A and B.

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

## Section 8 — preliminary recommendation (DRAFT; to be finalised once Forks A, B and D report)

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

## TODO / leads not yet checked (for a later session)
- Fork A f0 benchmark (RTF on i5-13420H; vocadito RPA/RCA): see `/mnt/data/Auralize/ext/f0bench/results/`, if present.
- Fork B:
  - Tony TENOR-2015 accuracy and efficiency numbers
  - ROSVOT, SOME, VOCANO and MusicYOLO licences and ONNX status
  - MT3 / YourMT3+ CPU cost
  - Sheet Sage weights licence
  - MuScriptor (NeuralNote v2, CC BY-NC 4.0 weights) on hums
  - the 2026 paper "A Noise-Robust Melody Transcription Model Optimized for Humming Signals Using AI" (DOI 10.1109/INSECT68872.2026.11663753), unchecked
  - Dynamic HumTrans code licence (repo has no LICENSE file)
- Fork D: Strudel parameter names and semantics (vib/vibmod, penv/pattack/pdecay/prelease/pcurve/panchor, legato/clip, velocity/gain, any glide/portamento control, swingBy, mini-notation for triplets and ties); Nakamura and Cemgil quantizer code licences; key finding from short phrases.
- Unverified items:
  - the Chromium AEC reference-signal behaviour (issue 40445233 body not retrievable)
  - Bluetooth A2DP output-latency figures
  - children's singing f0 range sources
  - the MIR-QBSH README and licence (.rar not unpacked)
  - the IOACAS licence
  - the Annotated-VocalSet annotation method
  - the SingStyle111 licence
  - Hum On!, BandLab, Udio
  - Melodyne prices
  - Ableton's audio-to-MIDI technology vendor

---
