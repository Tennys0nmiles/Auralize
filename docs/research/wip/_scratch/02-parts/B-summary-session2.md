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

## References (B)
Cited inline in the working notes below (Mauch et al. TENOR 2015; Molina et al. ISMIR 2014; Bittner et al. ICASSP 2022; Hsu & Su ISMIR 2021; Yong, Su & Nam ICASSP 2023; Li et al. ACL 2024; Guo et al. ACL Findings 2025; Wang et al. TASLP 2023; Chang et al. MLSP 2024; Donahue et al. ISMIR 2022; Liu et al. arXiv 2309.09623; Gupta et al. ANNPR 2024; Rouard et al. arXiv 2607.08168).
