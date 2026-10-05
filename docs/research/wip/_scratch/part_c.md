## 6. Code compactness vs fidelity

### 6.1 What others found
| Evidence | Finding |
|---|---|
| **Mitcheltree, Tan & Reiss, WASPAA 2025** (modulation discovery) [V] | Compared frame-wise, low-passed and spline (24-segment Bézier) control curves. "A low-pass filter parameterization best balances expressive sound matching with human readability, while a spline parameterization maximizes interpretability." Frame-wise curves "overfit each timestep". **Going from granular to smooth curves costs much less for synths with low-dimensional controls** than for a harmonic-plus-noise synth. |
| **Masuda & Saito, TASLP 2023** [V] | ADSR-envelope synths ("Raw-Env") match worse than frame-wise control, "as the dynamics … is restricted by the simplistic envelope model". Frame-wise estimates have to be converted to ADSR afterwards. |
| **Macret & Pasquier 2014** [V] | Copy the amplitude envelope from the target (envelope follower) and evolve only the timbre network. Evolved patches were smaller than the generating patches. Time-varying spectra (voice, LFO) failed with a static patch. |
| **Sketch2Sound** [V] | A median filter on the control curves trades literal fit against "speechlike" over-following. Unfiltered: loudness error 1.87 dB, pitch error 0.45 st. With a 10-frame (250 ms) filter: 3.60 dB, 1.49 st. **This is a compactness knob.** |
| **Decomposer 2026** (MIDI → Strudel) [V] | A literal heuristic converter scores onset F1 0.95 but readability 0.09. The RL-tuned model scores 0.60 and 0.61. **Readability and literalness pull against each other even for note data.** |
| **Caren et al. 2024** [V] | Each control follows one of only 11 temporal patterns. This compact representation was enough for recognisable imitations of textures, but has "no higher-order temporal structure". |
| **Horner FM matching** [V abstract] | Fixed modulation indices plus fitted amplitude envelopes, i.e. a compact "static spectra × envelopes" decomposition. |
| **SMS / DDSP** [V] | Frame-rate harmonic and noise parameters (≈100–250 Hz) give a fidelity ceiling, but the result is not a "program" in any editable sense. |

### 6.2 A representation ladder for Strudel
Each level is a superset of the one before. Parameter names were verified in the source (§3.8). The exact behaviour of each control should be confirmed against the capability audit. Approximate size counts the numbers in the emitted code.

| Level | Strudel form | Approx. size | Captures | Misses |
|---|---|---|---|---|
| **L0: one event, static timbre + envelopes** | `note("d3").s("sawtooth").noise(.1).lpf(1800).lpenv(2).lpd(.3).attack(.06).decay(.2).sustain(.7).release(.15).vib(5.5).vibmod(.2)` | 10–20 numbers | Pitch, vibrato, loudness ADSR, one brightness sweep, breathiness | Formant colour, glides beyond one envelope, fast articulation |
| **L1: one event, literal colour** | `stack(` one voiced layer per formant, e.g. `note("d3").s("sawtooth").bpf(700).bpq(8).gain(1)`, `...bpf(1150).bpq(12).gain(.5)`, `...bpf(2600).bpq(20).gain(.2)`, plus a noise layer `s("white").bpf(3000).bpq(1).gain(.05)` `).attack(.06).release(.15)`. Alternatively `s("user").partials([...])` for a harmonic spectrum at one f0 | 20–40 numbers | Formants (F1–F3), aspiration noise, static vowel colour at that pitch | Moving formants; `partials` colour does not track pitch changes |
| **L2: one event + modulators** | L1 plus `bpenv`/`bpattack`/`bpdecay` on formant layers, `lfo`/`env` modulators on gain or filter, `penv` pitch glide | 30–60 numbers | Single-direction formant glides ("wah", "yoy" halves), one pitch slide | Multi-turn trajectories, consonant–vowel sequences |
| **L3: a few segments** (split at onsets or voicing changes; 2–8 events) | `note("<d3 e3>")` or `seq(...)` with per-segment `.bpf("<700 450>")`, or `stack` per segment, with tied envelopes | 50–200 numbers | Diphthongs, beatbox sequences, "pew"-type multi-part sounds, rhythmic takes | Continuous micro-variation; transitions between segments may click |
| **L4: frame-by-frame** (10–50 ms events with per-frame `bandf`, `gain` and `note`, e.g. via `.segment(n)` with long mini-notation arrays) | Hundreds to thousands of numbers | Near-vocoder fidelity | Unreadable; heavy Web Audio node churn; overlapping-envelope artefacts |
| **L5: sample playback of the take** (`s("take").begin().end().speed()`) | Trivial | Upper bound | Not the goal (brief) |

### 6.3 Recommended selection rule
1. Search each template at its natural level, then try **simplifications**:
   - drop a layer or modulator;
   - merge adjacent segments;
   - round parameters to readable grids: frequency to 2–3 significant figures, times to 5–10 ms, gains to 0.05, notes to the nearest semitone where the f0 error stays under ~15 cents.
2. Accept a simplification if the loss rises by less than ε (e.g. 2–5%). This is an MDL/Pareto knee: the shortest program within ε of the best.
3. Expose a **"detail" slider** (Sketch2Sound's filter-width idea) that walks the Pareto front L0→L4.
4. Keep the code interpretable:
   - Use musical units: note names, Hz, seconds.
   - Put comments with analysis provenance, e.g. `// F1≈700 Hz from LPC`.
   - Use one `stack` per segment and shared envelopes via chained methods.
   - Avoid long `partials` arrays; ≤8–16 entries is a reasonable cap [E].
   - Name the roles of layers: `$voiced`, `$breath`, `$F1`.

---

## 7. Reusable open-source assets

Licence = GitHub SPDX, or the LICENSE text where SPDX said NOASSERTION. Dates are the last commit / latest release as of 2026-10-05, via the GitHub API [V]. Size = repository size, plus model weights where known. "CPU" = our feasibility judgement [E] unless a number is cited.

### 7.1 Rendering, synths and search frameworks
| Asset | Licence | Last commit / release | Size | CPU | Relevance |
|---|---|---|---|---|---|
| Strudel (Codeberg uzu/strudel; GitHub mirror tidalcycles/strudel **archived** 2025-06) | AGPL-3.0 | main 2026-10-04; `@strudel/core` 1.2.4 (2025-09) | 408 MB repo | — | Target language; superdough source of truth |
| superdough (npm) | AGPL-3.0-or-later | 1.3.0 | — | Web Audio | The renderer to match |
| **supradough** (npm, in the Strudel repo) | AGPL-3.0-or-later | 1.2.4 | ~1.1k lines JS | **8–26 ms per 1.2 s voice per core [M]** | Headless pure-JS engine: inner-loop renderer or alternative playback engine |
| node-web-audio-api (ircam-ismm) | BSD-3-Clause | 2026-09-14, v2.2.0 | 12 MB | Native | Headless Web Audio for superdough in Node (parity unverified) |
| ZzFX | MIT | 2026-10-01, v1.3.0 | 1.5 MB | Trivial (pure JS) | Superdough's `z_*` voices; renderer is a pure function |
| DawDreamer | GPL-3.0 | 2026-10-02, v0.9.0 | 497 MB | Yes | Offline VST/Faust rendering for comparison synths and datasets |
| SpiegeLib | MIT | 2021-02-10 (pushed 2023) | 40 MB | Yes | Classic sound-matching framework (GA, MLP, LSTM baselines); dormant |
| Syntheon | Apache-2.0 | 2026-06-15, v0.1.0 (2023) | 27 MB | Yes (inference) | Vital/Dexed parameter inference; Bogdan found it 138× worse than CMA-ES on his target [V] |
| torchsynth | Apache-2.0 | 2024-10-07, v1.0.2 | 2.7 MB | Yes (fast batched) | Fast modular synth; Synth1B1; template for a vectorised proxy |
| SynthAX | MIT | 2024-03-29, v0.2.2 | 5.3 MB | ~1,000× real time on an i7 [V] | JAX synth proxy template |
| CTAG | MIT | 2024-09-26, v0.1.0 | 0.1 MB (+ ~1.8 GB CLAP weights) | Heavy because of CLAP | ES-loop template (semantic objective) |
| DiffMoog | MIT | 2024-06-18 | 56 MB | Training is GPU-ish | Differentiable modular synth; Gumbel-softmax |
| Masuda diffsynth / SSSSM-DDSP | MIT / MIT | 2021-11 / 2022-06 | 1–1.5 MB | Small conv+GRU [R] | Semi-supervised recipe (f0 + "Real" fine-tune) |
| synth-permutations (Hayes) | MIT | 2025-10-10 | 0.6 MB (+ ~40M-param models) | Training needs GPU; CPU inference cost unknown | Equivariant flow-matching inversion |
| tinaudio/synth-setter | GPL-3.0 | 2026-09-28, v11.0.0 | 29 MB | — | Engineering wrapper around synth-permutations, Surge XT data pipeline |
| magenta/ddsp | Apache-2.0 | 2026-09-29 (maintenance), v3.5.1 (2023) | 16 MB | RTF 0.2–0.36 on an i5 [V] | Harmonic+noise resynthesis baseline |
| ddsp_pytorch (acids) | Apache-2.0 | 2023-09 | 2.4 MB | Yes | PyTorch DDSP |
| DDX7 | Apache-2.0 | 2022-08-15 | 0.3 MB | Yes | Differentiable FM with fixed ratios |
| torchlpc / philtorch (DiffAPF) | MIT | 2025-09 / 2026-10 [V Fork 2] | — | 29–32 ms/step on one core [V] | Differentiable time-varying biquads (superdough-twin building block) |
| dasp-pytorch | Apache-2.0 | 2023-12-04, v0.0.1 | 1.2 MB | Yes | Differentiable EQ, reverb, dynamics |
| pedalboard | GPL-3.0 | 2026-09-23, v0.9.25 | 29 MB | Yes | Effects for experiments |
| ddsp-timbre-remap / torchdrum-plugin (Shier) | Apache-2.0 / Apache-2.0 | 2024-11 / 2025-08 | small | 808 snare training ~13 min on an M1 CPU [V] | Beatbox → drum-synth template |
| drumblender (Shier) | **none** | 2023-09 | 15 MB | — | Reference only |
| SerumRNN | AGPL-3.0 | 2022-09 | 434 MB | — | Step-by-step effect programming |
| mod_extraction / mod_discovery (Mitcheltree) | MPL-2.0 | 2026-03-25 | 281 MB | — | LFO and control-curve extraction |
| ddsp-singing-vocoders (SawSing) | AGPL-3.0 | 2022-08 | 318 MB | GPU RTF 0.003 | Saw + time-varying filter voice model |
| golf (Yu) | MIT | 2024-11, v1.1 | 649 MB | CPU RTF 0.023 [V] | Glottal wavetable + LPC voice model |
| flow_synthesizer (FlowSynth) | MIT | 2020-08 | 488 MB | — | Needs Diva (commercial) |
| preset-gen-vae (Le Vaillant) | MIT | 2026-07-22 | 38 MB | — | 30k DX7 preset DB |
| inver-synth (unofficial InverSynth) | Apache-2.0 | 2026-07-24 | 27 MB | — | Baseline |
| Sound2Synth | **none** | 2022-07 | — | — | Reference only |

### 7.2 Optimisers
| Asset | Licence | Last commit / release | Notes |
|---|---|---|---|
| pycma | BSD-3-Clause (LICENSE text; SPDX NOASSERTION) | 2026-09-13, r4.5.0 | Reference CMA-ES, bounds and noise handling |
| cmaes (CyberAgent) | MIT | 2026-08-21, v0.13.1 | Lightweight CMA-ES, margin variant for mixed-integer problems [R] |
| nevergrad | MIT | 2026-03-16, 1.0.12 (2025-04) | Optimiser portfolio (NGOpt), discrete and mixed spaces |
| optuna | MIT | 2026-09-30, v5.0.0 | TPE/BO; used by Hagiwara |
| evosax | Apache-2.0 | 2026-08-17, 0.3.1 | JAX ES zoo incl. LES (CTAG) |
| evotorch | Apache-2.0 | 2025-05, v0.6.1 | PyTorch ES |
| JS side | — | — | No vetted JS CMA-ES was checked. A ~150-line standard implementation (as in our pilot) is easy; otherwise run Python as a sidecar. TODO: check npm options |

### 7.3 Analysis (DSP) for the "direct mapping" stage
| Asset | Licence | Last commit / release | CPU | Notes |
|---|---|---|---|---|
| librosa | ISC | 2026-09-29, 1.0.0 | Yes | pYIN, LPC, onsets, features |
| SwiftF0 | MIT [V Fork 3] | 2026-09-25, v0.3.0 | 180× real time on one core; ONNX-Web demo | Best-licensed fast f0 (46.9–2093.8 Hz) |
| PESTO | LGPL-3.0 | 2025-10-15, v0.1.0 | ~12× real time (i7) | f0 |
| CREPE / torchcrepe | MIT / MIT | 2024-08 / 2025-05 | Full CREPE slow (12 min per 171 s on an i7) | f0; tiny variant faster |
| WORLD / pyworld | modified-BSD / MIT | 2025-02, v1.0.1 / 2026-08, v2.9 tag | Real time | f0, spectral envelope, aperiodicity |
| Parselmouth (Praat) | GPL-3.0 (Praat GPL-2+/3+) | 2026-08-21, v0.4.7 | Fast [R] | Formants, HNR |
| sms-tools | AGPL-3.0 | 2026-03-19, v1.2 | Yes | Harmonic + stochastic models |
| Essentia / essentia.js | AGPL-3.0 | 2026-10-02 / 2022-07 (essentia.js v0.1.3) | Yes (WASM) | In-app JS descriptors (pitch, onsets, LPC, …) |
| Meyda | MIT | 2024-04, v5.6.3 | Yes (JS) | Lightweight JS features |
| klatt-syn | MIT [V Fork 3] | 2026-06-26 | Trivial | Klatt intermediate representation and reference renderer (TypeScript) |
| basic-pitch | Apache-2.0 | 2025-11, v0.4.0 | Yes | Perform-mode note transcription |

### 7.4 Losses, metrics and evaluation
| Asset | Licence | Last commit / release | Size / CPU | Notes |
|---|---|---|---|---|
| auraloss | Apache-2.0 | 2024-02, v0.4.0 | Tiny | MR-STFT, SI-SDR and others |
| kymatio | BSD-3-Clause | 2026-06-09, 0.3.0 | — | Scattering / JTFS (NumPy, PyTorch) |
| meso-dtfa | MIT | 2026-06-30 | — | JTFS mesostructure losses |
| PerceptualAudio (DPAM/CDPAM) | MIT | 2021-08 | 140 MB repo | Speech-trained; not for timbre |
| LAION-CLAP | CC0-1.0 code (HF weights Apache-2.0) | 2025-05 | ~158M params (~1.8 GB checkpoint) | Re-ranking only |
| microsoft/CLAP | MIT (archived 2024) | 2024-09 | — | Alternative |
| panns_inference | MIT | 2023-03 | CNN14 ~80M params | Best FAD correlate for environmental sound |
| EnCodec / DAC | MIT / MIT | 2023 | — | Latent distances (acoustic quality) |
| fadtk | MIT | 2025-08, 1.1.0 | 149 MB | FAD with many embeddings |
| openl3 | MIT | 2023-05, v0.4.2 | 704 MB | Embedding baseline |
| timbre-dissimilarity-metrics (Hayes) | **none** | 2021-12 | — | Reference |
| webMUSHRA | Fraunhofer custom (free redistribution, source with binaries, no fees) | 2026-05 (release v1.4.3, 2020) | 7 MB | Listening tests |
| BeaqleJS | GPL-3.0 | 2019-02, v0.3 | 9 MB | ABX/MUSHRA/preference |

### 7.5 LLM, Strudel tooling and retrieval
| Asset | Licence | Last commit / release | Notes |
|---|---|---|---|
| Decomposer | Apache-2.0 | 2026-09-15 | MIDI→Strudel; headless Node Strudel renderer (weights and dataset licence unverified) |
| live-coding-music-mcp | AGPL-3.0 | 2026-09-22, v4.0.0 | Strudel MCP server (Playwright); analysis tools |
| latentscore | Apache-2.0 | 2026-05, v0.1.8 | LiteLLM provider-agnostic pattern; CPU synth |
| st-ito | Apache-2.0 | 2026-07-17 | CMA-ES-in-embedding reference |
| ADIFF | MIT | 2025-02 | Audio-difference explanation (critic idea) |
| QBV (Greif) | **none** | 2025-09, v1.0.0 | QBV embeddings (reference) |
| caren vocal-imitation | **none** | — | Faust tract + grid search (reference only) |
| text2fx / LLM2Fx / InstructFX2FX / faust-mcp | **none shown** | 2025–2026 | References only (ask permission to reuse) |

**Non-commercial or restricted (research and evaluation only):**
- RAVE (CC BY-NC 4.0)
- DeepAFx-ST (Adobe Research non-commercial)
- MERT weights (CC BY-NC 4.0)
- HumTrans, VIVAE (CC BY-NC 4.0)
- ESC-50-Voice (research only)
- HUME-VB (EULA)
- Nonspeech7k (conflicting licence fields)
