# Section 2 — Note-level transcription & segmentation for singing / humming (Fork B)

_Status: in progress (skeleton created first so partial results survive). Tags: [V] = verified from a primary source fetched this session (2026-10-05); [R] = recalled, unverified._

## Key takeaways
(to be filled)

## 2.0 Metrics primer
(to be filled)

## 2.x Systems
(to be filled)

## Results table
(to be filled)

## Asset table
(to be filled)

## Implications for amateur humming
(to be filled)

## References (B)
(to be filled)

---
## WORKING NOTES (raw, verified as gathered; will be restructured above)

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
