# 04: Sound matching and inverse synthesis for voice targets, aimed at Strudel/superdough

*Research note for Auralize. Compiled 2026-10-05.*

**Scope.** Finding synth parameters, or a small synth program, whose render matches a recording of a human voice making a noise. The program here is Strudel code rendered by superdough.

**Verification tags**
- **[V]**: verified in this session from the cited primary source (paper, proceedings, repo page or source file).
- **[V2]**: verified only second-hand, e.g. quoted in another paper we fetched.
- **[R]**: recalled or snippet-only; not verified.
- **[M]**: measured in this session on the owner's laptop (i5-13420H, 12 threads, no GPU). The machine was shared with other jobs (load average 15–25), so timings are pessimistic.
- **[C]**: computed locally from a verified formula or source.
- **[E]**: our estimate or inference.

**Licence fields.** These are the SPDX ID that GitHub reports, read through the API, plus the LICENSE text where the API said NOASSERTION. Dates are the last commit on the default branch and the latest release or tag, as of 2026-10-05.

**How the research was done.** Five parallel literature sweeps plus our own repo-metadata checks, source reading and a small CPU pilot (§5.5). The session's WebSearch quota (200 calls) ran out midway. Later lookups used the arXiv API, Crossref, Semantic Scholar citation lists and direct fetches. Coverage of 2024–2026 work is good but not exhaustive.

---

## 0. TL;DR

1. **Every comparable system that works on real-world sounds is analysis plus search, not pure inversion:**
   - Synplant 2 Genopatch is "educated guesses → listening to outcomes → iteratively refining", run in four parallel strands on the CPU [V].
   - Caren et al. 2024 is a feature match over an enumerated grid [V].
   - Bogdan 2026 is DSP-informed initialisation plus CMA-ES [V].
   - ST-ITO is CMA-ES over at most 1,600 renders [V].
   - Masuda & Saito 2023 set f0 from a tracker and fine-tune on unlabelled target-domain audio [V].

   Networks trained on random synth renders **fail on voices**. FlowSynth: "models fail to reproduce natural sounds (voices, instruments)" [V]. In SynthRL's re-test, the in-domain best had the worst out-of-domain MOS [V].
2. **Spectral losses are pitch-blind and FM-blind** (Turian & Henry 2020; Hayes et al. review; Masuda 2023; DiffMoog) [V]. Pitch, oscillator ratios and FM ratios must be **set by analysis or chosen discretely**, never left to gradients on an MSS loss.
3. **Renders per match in the literature:**
   - about 10³–10⁴ for black-box search on 10–30 parameters. Bogdan: "90% of improvement occurs in the first 10K evaluations" at 28 parameters; ST-ITO ≤1,600; Synth-JEPA comparisons at 2,048 [V].
   - 10⁵–10⁶ for open-ended genetic programming of topologies (Garcia: 22–100 h; Macret: 3.75×10⁶ evaluations) [V].
4. **Measured here** [M]: Strudel's pure-JS engine **supradough** renders a 1.2 s single voice in **8–26 ms on one core of the target laptop**, about 50–150× real time. So roughly 2,000 candidate renders per segment fit in seconds with a few worker threads.
   - supradough lacks `vowel`, `room` and `partials`, and its filter and envelope maths differ from superdough's Web Audio graph [V, source].
   - Search must therefore run on superdough itself (OfflineAudioContext) or on a validated port. Alternatively, Auralize could play back through the same engine it optimises against.
5. **Superdough specifics that change the method** [V, source; C]:
   - `vowel` is five fixed bandpass biquads with Q 40–140, i.e. bandwidths of only ~7–29 Hz. It is a pitch-dependent resonance, not a formant model. Literal formants need a `stack` of `bandf`/`bandq` layers, which a band-pass envelope (`bpenv`) can make glide.
   - Superdough also has additive `partials`, an oscillator `noise` mix, generic `lfo`/`env` modulators, multi-operator FM and wavetables. These are the levers for compact but literal matches.
6. **Compactness vs fidelity has been measured:**
   - Smoothed or few-segment control curves lose little fidelity on low-dimensional synths, while frame-wise curves overfit (Mitcheltree et al., WASPAA 2025) [V].
   - ADSR-only control matches worse than frame-wise (Masuda 2023) [V].
   - For Strudel itself, a literal MIDI→Strudel converter scored 0.95 onset F1 but 0.09 on readability, while frontier LLMs scored 0.22–0.28 F1 (Decomposer 2026) [V].
7. **LLMs propose structure well and numbers badly:**
   - LLM2Fx-Tools: effect-type accuracy 78–80%, but acoustically far behind a trained regressor [V].
   - LatentScore: LLM-written configs scored about the same as random configs on CLAP [V].
   - No paper yet has an LLM write synth code to match a *recording* with a render-and-revise loop. That is open territory.
   - StruSpec shows that **localised, executable counterexamples** are the feedback format that works [V].
8. **Recommendation** (§9). Analyse the take (segment → f0, loudness, formants, noisiness). Pick among a handful of **Strudel templates** with fixed, role-ordered layer slots. Initialise them from DSP mapping, then refine with **CMA-ES on the true or validated renderer**. Use a multi-term loss: level-normalised multi-resolution log-spectral, plus descriptor trajectories (f0 cents, loudness, centroid, flatness), plus an envelope or formant term. Finish with a **simplify-and-quantise pass** that picks the shortest program within ε of the best loss. LLMs are optional, for structure proposals and readable refactoring, gated by re-render checks. An amortised network or retrieval index is a phase-2 accelerator, not the core.

---

## 1. Problem framing for Auralize

| Aspect | What it means here |
|---|---|
| Target | A short amateur take on a laptop mic: hum, vowel, whistle, "shh", "tss", beatbox kick/snare/hat, "pew", "boing", growl, breath, fry. Literal replication means the room and mic colour are part of the target (§9.4). |
| Program space | Strudel patterns of events. Each event has: an oscillator, noise, FM, sample or ZZFX source; ADSR; lp/hp/bp filters with envelopes; `vowel`; pitch envelope; vibrato; distortion/crush; delay/reverb. Events can be stacked into layers and sequenced in time. |
| Inverse-problem difficulties | Non-identifiability (many programs give the same sound); permutation symmetry (stacked layers are interchangeable); discrete structure choices; pitch and ratio non-convexity; domain gap (voice ≠ synth); and a fidelity–readability trade-off. |
| Budget | Seconds for "convert", minutes acceptable for "refine". CPU only (i5-13420H, 15 GB). Runpod is possible for offline training or dataset rendering. |

---

## 2. Literature: methods, numbers and failure modes

### 2.1 Classic evolutionary and black-box matching

**Horner, Beauchamp & Haken 1993**, "Machine Tongues XVI: Genetic algorithms and their application to FM matching synthesis", *CMJ* 17(4):17–29, DOI 10.2307/3680541.
- **Method.** GA finds FM parameters for harmonic tones. Best results came from "invariant modulation indices and a multiple carrier formant FM synthesis model" [V, abstract].
- **Numbers.** The error values and generation counts are behind a paywall and were **not found**.
- **Error measure.** This lineage uses *relative spectral error* Σ(T−S)²/ΣT². It was chosen because it "delivers the best correspondence to average discrimination data" [V2].
- **Follow-up.** Horner 1998 (*IEEE TSAP* 6(4), nested-modulator and feedback FM) matched a trumpet, a **tenor voice** and a pipa [V, abstract].
- **Relevance.** Static spectra × fitted envelopes is a compact, editable decomposition. Multi-carrier "formant FM" maps onto superdough `fm`/`fmh` stacks.

**Garcia 2001/2002**: AGeSS, GP-evolved synthesis topologies. MIT MS thesis 2001 and AES 113 preprint 5654.
- **Method.** Expression trees of oscillators, add and multiply blocks. An inner GA fits the constants ("Lamarckian"). Fitness is spectrogram least squares or a masking-based perceptual measure.
- **Budget and results** [V]:
  - Rediscovered an FM-like structure for an FM woodwind target.
  - Population 50 × 220 generations took **22 h**. Other runs took 36–100 h; "20–200 hours per experiment".
- **Limitation.** "No guarantee that a solution with the desired performance will be found" [V].
- **Code.** None public.
- **Relevance.** Shows "synthesise a small program" is possible but far beyond a laptop budget. Constrain the grammar.

**Macret & Pasquier, GECCO 2014**, "Automatic design of sound synthesizers as Pure Data patches using coevolutionary mixed-typed Cartesian genetic programming", DOI 10.1145/2576768.2598303.
- **Method.** Cartesian GP graphs of Pure Data objects are co-evolved with a standard GA over their inputs; this is **not CMA-ES**, which corrects the brief. Fitness is 1/(1 + MFCC distance).
- **The amplitude envelope is copied from the target by an envelope follower**, not searched [V].
- **Budget.** "At most 3.75×10⁶ evaluations", 5 h on 50 cluster nodes [V].
- **Results.** Recorded targets reached mean fitness 0.37–0.42 (clarinet 0.4183, cello 0.3748); contrived targets 0.15–0.26 [V].
- **Failure modes** [V]:
  - "Unable to perfectly replicate the target sound in any of the experiments."
  - "Less successful for sounds with time-varying spectrum such as piano sounds, **voice sounds** or synthesized sounds involving LFO".

**Mitchell & Creasey, ICMLA 2007** (FM, relative spectral error) [V]:
- **Contrived targets.** A clustering ES (CES) solved 50/50 single-FM targets but only 10/50 double-FM and 2/50 triple-FM.
- **Real muted trumpet.** Error fell with model size (0.199 → 0.137 → 0.119).
- **Lesson.** On contrived targets, error grows with model size because search fails. On real targets, error shrinks with model size because synth capacity limits. Niching (keeping several basins) matters.

**SynthBot** (Yee-King & Roth, ICMC 2008) [V]:
- GA over all VSTi parameters, MFCC fitness, population 100 × 100 generations = 10⁴ renders, about 3 min. It levels off at about 30 generations.
- Beat human programmers' MFCC error by an order of magnitude in a pilot.
- **Warning for literal matching** [V]: for real instruments, the "spectra … did not look anywhere near as similar … even when the perceived similarity was quite compelling".

**Related classic work:**
- Heise et al. 2009 (AES, PSO "cloning") and PresetGen (Tatar, Macret & Pasquier 2016, NSGA-II on the OP-1) [V2]. PresetGen took "5 hours on a 50 core supercomputer to match a 2 second sound" [V2].
- Roth & Yee-King 2011: "the GA, with the MFCC fitness function, outperformed all the other optimization techniques" [V2].

**Hagiwara, Cusimano & Liu 2022**, "Modeling Animal Vocalizations through Synthesizers", arXiv 2210.10857 [V].
- The only optimiser comparison on **natural vocal sounds**: TorchSynth Voice (78 parameters) on ESC-50 animals, with an auraloss mel-MRSTFT objective.
- Final loss (lower is better):

  | Optimiser | Loss |
  |---|---|
  | GA | **0.633** |
  | MCMC | 0.658 |
  | TPE (Bayesian optimisation) | 0.737 |
  | Differential evolution | 0.738 |
  | Random search | 0.861 |
  | CMA-ES | 0.891 |
  | Adam (gradient) | 1.553 |
  | Amortised encoder | 2.131 |

- Budgets were **not equalised** (CMA-ES ≤200 iterations vs MCMC 10⁴), so the ranking is budget-confounded.
- Interpretable outcome: fitted f0 and duration cluster by species.

**Bogdan 2026**, "Instrumental", arXiv 2603.15905 [V]. A weak but relevant single-author preprint.
- **Setup.** CMA-ES with λ = 40 on a 28-parameter differentiable subtractive synth; pitch from torchcrepe.
- **Budget** [V]: "90% of improvement occurs in the first 10K evaluations". 10⁴ evaluations took 18 s at 553 evaluations/s, batched on an Apple M4 CPU.
- **Search findings** [V]:
  - CMA-ES beat Adam, which "plateaus at loss 4.60".
  - Analysis-based initialisation "places the initial point in the correct basin". It maps rolloff → cutoff, even/odd harmonic ratio → saw vs square, flatness → noise level and RMS → gain.
  - Multi-start with a split budget was worse (+29% loss).
- **Range matters** [V]: unconstrained ranges let CMA-ES "cheat", e.g. detune +24 semitones and reverb mix 43%. Constraining detune to ±2 st fixed it.
- **Synth limits** [V]: subtractive-only synthesis left harmonics H4–H8 2–5× too weak.

### 2.2 Amortised inverse networks (trained on synthetic renders)

| Paper | Synth / parameters / data | Headline numbers | Failure modes |
|---|---|---|---|
| **Yee-King, Fedden & d'Inverno 2018**, IEEE TETCI 2(2) [V] | Dexed, 22–132 unfrozen parameters, 60k training pairs; hill climber (HC), GA, MLP, LSTM, LSTM++ | Total MFCC distance: LSTM++ 3765, HC 3769, GA 5399. A distance of "10–15 or less" sounds very similar; above 20 is unlikely to. GA took ~2 h and HC ~7 h per match; networks run near real time | "Less than 25% of the matches can be considered close"; HC finds local minima |
| **InverSynth** (Barkan et al., **IEEE/ACM TASLP** 27, 2019, not TETCI) [V] | JSyn, 23 parameters each quantised to 16 classes; 200k samples | STFT Pearson 92.04 (Conv6XL); MOS 4.81 (Conv6) vs 3.18 for hand-crafted features | In-domain only; decay and sustain barely identifiable (MPR ~53–54) |
| **FlowSynth** (Esling et al., DAFx 2019 / Appl. Sci. 2020) [V] | Diva, ~11k presets, 16–64 continuous parameters | Spectral convergence (test, 16 parameters) 0.752 for flows vs 1.372 for CNN; out-of-domain 1.101 | "**Fail to reproduce natural sounds (voices, instruments)**", though temporal shape is kept. Vocal-sketch control was proposed but not evaluated |
| **Le Vaillant, Dutoit & Dekeyser**, DAFx20in21 [V] | Dexed, 30k presets, 144 parameters, VAE + RealNVP | Categorical accuracy 63.4 → 86.0% and MFCC MAE 19.2 → 14.7 when categoricals are one-hot ("NumCat++") | Spectral convergence was misleading (best for poor models); voice inputs left as future work |
| **Sound2Synth** (Chen et al., IJCAI 2022) [V] | Dexed, 155 parameters; **one model per DX7 algorithm (32), picking the one with the smallest audio loss** | MFCCD 6.32 (multimodal 5.36), against baselines copied from other papers, so not like-for-like | In SynthRL's re-test: best in-domain, **worst out-of-domain MOS (1.94)** |
| **Bruford, Blang & Nercessian**, DAFx 2024 LBR [V] | Massive, 16 parameters (2 wavetable oscillators, noise, LP/HP, 2 envelopes, reverb); 1M samples (22 GB, ~24 h to render on a Mac mini) | Parameter MSE 0.031, spectral convergence 0.616 vs MLP 0.077 / 4.608 | **Vocal imitations shown only as qualitative audio examples**; an oscillator ends up detuned; pitch not varied in training |
| **Hayes, Saitis & Fazekas**, ISMIR 2025, symmetric parameter spaces + flow matching (arXiv 2506.07199) [V] | Surge XT, 92 / 165 parameters, 2M renders; conditional flow matching with learned PARAM2TOK symmetry breaking | Surge Simple MSS 3.18 vs AST regression 6.51 vs VAE+RealNVP 26.23; out-of-domain NSynth MSS 11.04 vs 24.04 | Regression degrades under permutation symmetry "even when using a permutation-invariant loss" or sorting; parameter metrics are "uninformative and possibly misleading" |
| **Synth-JEPA** (Hayes, Tian & Lattner, arXiv 2609.31024, Sept 2026) [V] | Surge XT, 139 parameters; learned audio↔parameter embeddings; search without rendering | Same 2,048-evaluation search: MSS 8.44 with the Synth-JEPA objective vs 15.86 with log-mel L1. Preferred in 85.1% of A/B trials (18 listeners) | Not trained on non-synth audio, which is a voice-domain risk; 1M training steps |
| **Combes, Weinzierl & Obermayer**, JAES 2025, neural proxies [V] | Dexed, Diva, TAL-NoiseMaker; preset → audio-embedding proxy | NSynth out-of-domain improves modestly (Diva mSTFT 2.132 → 1.773) | "Achieving high imitation quality remains difficult" |
| **SynthRL** (Shin & Lee, IJCAI 2025) [V] | Dexed, 144 parameters; RL with audio reward; out-of-domain = Surge presets | Out-of-domain MOS: Sound2Synth 1.94, PresetGenVAE 2.09, SynthRL-o 3.01 | Categorical changes cause big timbre jumps |
| **DDSynth-RL** (Wu et al., ISMIR 2026, arXiv 2608.03032) [V] | Dexed; discrete diffusion over parameter tokens, then GRPO with audio rewards | NSynth wMFCC 10.04 → 5.96 | **In-domain gets worse** (6.65 → 10.92) |

*SynthRL citation note:* Crossref also lists a duplicate DOI 10.24963/ijcai.2024/1129 [V]. The paper itself is at ijcai.org/proceedings/2025/1129.

**Takeaway.** Amortised models give one-shot speed. For voices they need target-domain adaptation (Masuda's "Real" strategy, SynthRL-o, DDSynth-RL), and even then they are initialisers.

### 2.3 Differentiable synthesis and hybrids

**Masuda & Saito, ISMIR 2021** ("Synthesizer sound matching with differentiable DSP") [V].
- **Setup.** A differentiable 2-oscillator saw/square morph synth with a resonant low-pass and frame-wise controls. 20k in-domain pairs; NSynth as out-of-domain.
- **Results** (out-of-domain):

  | Strategy | LSD | Multi-scale loss |
  |---|---|---|
  | P-loss (parameter loss only) | 19.60 | 8.84 |
  | Synth (in-domain spectral) | 19.13 | 5.79 |
  | Real (spectral fine-tuning on unlabelled out-of-domain audio) | 17.27 | 3.90 |

  Listening test, 25 listeners: Real > Synth > P-loss.
- **Failures** [V]:
  - "Training only with spectral loss was ineffective."
  - The P-loss and Synth models "failed to estimate the pitch".
- **Code.** hyakuchiki/diffsynth (MIT).

**Masuda & Saito, DAFx20in21** ("Quality Diversity for Synthesizer Sound Matching") [V].
- **Method.** Novelty search with a behaviour space of centroid × flatness. It beats a GA on LSD: Diva in-domain 9.55 vs 11.47.
- **Budget.** 40,000 renders, 20–25 min.
- It returns **a set of diverse alternative matches** ("noisy" vs "pure"). That is a good user-experience precedent, like Genopatch's strands.

**Masuda & Saito, IEEE/ACM TASLP 31, 2023** ("Improving semi-supervised differentiable synthesizer sound matching for practical applications", open access) [V].
- **Loss sweeps.** Oscillator-frequency gradients are "chaotic" with local optima at harmonic ratios. The chorus-delay gradient is "mostly zero".
- **What helps:**
  - f0 from CREPE ("FX-f0").
  - Keeping some parameter loss throughout, for effects.
- **What hurts:**
  - ADSR-envelope synths matched worse than frame-wise control.
  - Unordered oscillators matched worse; the authors liken this to the "permutation problem".
- **Listening test.** 150 crowd listeners, paired comparison with Thurstone scaling.
- **Code.** hyakuchiki/SSSSM-DDSP (MIT).
- **Relevance.** **The most transferable recipe for a superdough-like synth.**

**DiffMoog** (Uzrad et al., arXiv 2401.12570, 2024) [V].
- **Setup.** A differentiable modular synth (oscillators, FM, LFO, filter, ADSR). Gumbel-softmax for categorical choices; a "signal-chain loss".
- **Findings:**
  - FM chains "refused to converge".
  - Spectrogram losses are near chance for frequency at ±300–600 cents.
  - A Wasserstein-in-time spectral loss helps a little: 0.733–0.748 vs 0.676–0.70.
- **Code.** aisynth/diffmoog (MIT).

**Hayes et al., DDSP review** (*Frontiers in Signal Processing* 2024, arXiv 2308.15422) [V].
- **Frequency.** "Non-convexity of the sinusoidal oscillators with respect to their frequency parameters … does not appear to be directly solvable by straightforward gradient descent". FM "continues to be an open challenge".
- **Other hard cases.** ADSR segment times and delay times are hard to estimate.
- **Voice.** Sine-based sources give artefacts on creaky or breathy voice.
- **Losses.** No consensus on spectral-loss configuration.
- **Parameter loss.** Sub-optimal alone, but it helps avoid bad minima when combined with an audio loss.

**Hayes et al., "Sinusoidal frequency estimation by gradient descent"** (ICASSP 2023) [V].
- **Method.** Damped-complex-sinusoid surrogate optimised with Wirtinger gradients.
- **Results.** Approaches the Cramér–Rao bound; beats the real-sinusoid baseline in all multi-sinusoid configurations.
- **Cost.** 50k–100k optimiser steps.
- **Code.** ben-hayes/sinusoidal-gradient-descent (Apache-2.0).
- **Relevance.** Only relevant for free inharmonic partials. Peak-picking is the pragmatic route on a laptop.

**DDSP** (Engel et al., ICLR 2020) [V].
- **Model.** CREPE-f0 harmonic plus filtered noise plus learned reverb.
- **Resynthesis.** Loudness L1 0.07, F0 L1 0.02 for the supervised model.
- **Voice → violin timbre transfer.** Qualitative only.
- **CPU.** Real-time factor (RTF) 0.363 (full) / 0.215 (tiny) for 4 s on an i5-1038NG7 [V, via NEWT].

**NEWT** (Hayes et al., ISMIR 2021): RTF 0.194, or 0.074 with FastNEWT lookup tables, on the same CPU [V]. Neither is expressible as Strudel code.

**DDX7** (Caspe, McPherson & Sandler, ISMIR 2022) [V].
- **Method.** Differentiable 6-operator FM with **fixed routing and fixed ratios** taken from factory patches; only envelopes are learnt.
- **Results.** Beats harmonic-plus-noise only on flute.
- **Failure.** Ratio mismatch causes "an unwanted vibrato-like effect".
- **Implication.** Choose FM ratios discretely; bound the modulation index.

**SawSing** (Wu et al., ISMIR 2022) [V]. Almost exactly superdough's recipe: sawtooth plus a time-varying filter.
- **Model.** 256-tap linear time-varying FIR plus a noise branch.
- **Results.** In the low-data scenario (3 min of data), FAD 0.38 / 0.59 vs HiFi-GAN 3.50 / 10.5.
- **Failure.** "Buzzing" on breathy sounds and on unvoiced /s/, /t/. It "cannot be reflected in any training loss".
- **Mitigation.** Voiced/unvoiced gating.
- **Code.** AGPL-3.0.

**GOLF** (Yu & Fazekas, ISMIR 2023) [V].
- **Model.** Glottal-flow wavetables plus order-22 differentiable LPC.
- **Results.** CPU RTF 0.023 vs 0.237 for DDSP.
- **Failure.** Noise-gain flutter "not captured by the training loss".
- **Interspeech 2024 follow-up.** Tracker voiced/unvoiced errors turn into breathy artefacts.

**Differentiable all-pole filters** (Yu et al., DAFx 2024) [V].
- **Setup.** A time-varying biquad 303-style synth: oscillator → time-varying biquad → distortion.
- **Cost.** 29–32 ms per forward+backward step on one M1 Pro core, vs 57–1795 ms with frequency sampling.
- **Code.** torchlpc / philtorch (MIT).
- **Relevance.** The nearest published differentiable twin of superdough's subtractive chain.

**Südholt et al., DAFx 2023** (differentiable Pink Trombone) [V].
- **Result.** On 6 real male vocalisations, 100 gradient steps after inverse filtering were rated higher (p < 0.001, 18 listeners) than GA, PSO or neural baselines.
- **Failure.** Non-identifiability: "visibly different area functions can have very similar frequency responses".

**Shier et al., Forum Acusticum 2023** (percussive transient + spectral) [V].
- **Method.** Sinusoids come from a **non-differentiable peak tracker**, because gradients cannot find frequencies; filtered noise and a transient network are added.
- **Result.** Sinusoids + noise has the best LSD everywhere.
- **Failure.** The transient network adds artefacts to decays.
- **Code.** Demo only.

**Shier et al., NIME 2024** ("Real-time timbral remapping with differentiable DSP") [V].
- **Synth.** A differentiable TR-808 snare, 14 parameters: 2 sines with a pitch envelope, a high-passed noise biquad, decays, tanh. All are superdough-like primitives.
- **Loss.** A *feature-difference* loss: loudness, centroid, temporal centroid, flatness.
- **Training.** About 2 min on a 2080 Ti, **about 13 min on an M1 CPU**.
- **Latency.** A 2048-sample window is too slow.
- **Code.** jorshi/ddsp-timbre-remap (Apache-2.0). Also torchdrum-plugin (Apache-2.0).

**Shier et al., NIME 2025** [V]. A GA on black-box synths (25 × 100 renders, about 21 min for 267 hits) plus nearest-neighbour lookup. Unique solutions were found for about 40% of targets.

**SerumRNN** (Mitcheltree & Koike 2021) [V].
- **Method.** Greedily adds one effect per step; "tolerate one bad step" is the best stopping rule.
- **Results.** LSD −53.6% on Serum's "Advanced Modulating Shapes"; most of the gain comes in the first two steps.
- **Code.** AGPL-3.0.
- **Relevance.** A template for incrementally building Strudel chains.

**Modulation extraction** (Mitcheltree et al., DAFx 2023) [V]. LFO L1 error 1.8–4.9% (baseline ~27–32%); vocals only marginally worse.

**Modulation discovery** (Mitcheltree, Tan & Reiss, WASPAA 2025) [V].
- Compares frame-wise, low-passed (8 Hz) and spline (24-segment Bézier) control curves.
- "A low-pass filter parameterization best balances expressive sound matching with human readability, while a spline parameterization maximizes interpretability." Frame-wise curves "overfit each timestep".
- Code MPL-2.0.

**DiffVox** (Yu et al., DAFx 2025) [V]: a differentiable vocal effects chain; 20–40 min per track on an RTX 3090.

**ST-ITO** (Steinmetz et al., ISMIR 2024) [V].
- **Method.** CMA-ES (population 64 × ≤25 steps, ≤1,600 renders) in a learned effects embedding.
- **Time.** About 1 min per match, vs about 1 s for a direct-prediction network.
- **Embedding test.** Zero-shot style classification: AFx-Rep 86%, MFCCs 74%, **CLAP 56%**.
- **Failure.** Fails on guitar tone matching.
- **Code.** Apache-2.0.

**Salimi, Hindle & Zaïane 2025** (arXiv 2506.22628) and **Salimi et al. 2026** (arXiv 2608.27698) [V]:
- "Loss function performance is highly dependent on the synthesizer."
- For out-of-domain targets: SIMSE-spectrogram is best at filter cutoff, DTW-envelope at amplitude modulation, JTFS at smooth pitch trajectories.
- A "partial parameter distance" agreed with blinded listening in 5 of 7 scenarios.

### 2.4 Embedding-guided (CLAP) and LLM-driven programming

**SynthAX** (Cherep & Singh, AES 155, 2023) [V].
- **What it is.** A JAX modular synth.
- **Speed.** "Over 80,000× faster than real time" at peak on a V100; about 750–1,250× real time on a desktop i7 CPU (read off Fig. 2).
- **Licence.** MIT.

**CTAG** (Cherep, Singh & Shand, ICML 2024) [V].
- **Setup.** SynthAX "Voice", 78 parameters; objective = CLAP text–audio cosine; optimiser = Learned Evolution Strategies.
- **Budget.** Population 50–100 × 300 iterations = **15k–30k renders**, 27.6–49.9 s per prompt on a V100.
- **Results.** Human identification 56% (AudioGen 59.5%); "artistic" rating 3.54 vs 2.32.
- **Over-optimisation.** CTAG's CLAP score is *higher than that of real sounds* (0.573 vs 0.416).
- **Character.** It captures "essential conceptual features over fine-grained acoustic details", which is the opposite of literal Replicate.
- **Code.** MIT.

**Text2FX** (Chu et al., ICASSP 2025) [V].
- **Setup.** CLAP-guided Adam over differentiable EQ and reverb; 600 steps × 3 restarts.
- **Results.** About 45–53% positive ratings for any single variant. The quoted "67–74%" is an oracle that picks the better variant per evaluation.
- **Time.** 165–197 s per sample on an RTX 3090, as measured by FxSearcher.
- **Licence.** None stated.

**FxSearcher** (Ki et al., arXiv 2511.14138, ICASSP 2026) [V].
- **Setup.** GP Bayesian optimisation over a 26-parameter Pedalboard chain including 4 on/off toggles; ≤100 evaluations, about 72 s on a 3090.
- **Result.** MOS 3.48 vs 2.28 (Text2FX) and 1.77 (LLM2Fx) on speech.
- **CLAP trap.** CLAP correlation with human preference "diminishes at higher score ranges". Removing the negative "guide" prompt raised CLAP but lowered MOS (3.47 → 2.99).
- **Judges.** An LLM judge disagreed with humans.

**LLM2Fx** (Doh et al., WASPAA 2025) [V].
- Text → EQ/reverb parameters with no audio loop. MMD (lower is better):

  | Effect | GPT-4o zero-shot | Optimisation baseline | Mistral-7B, few-shot + context |
  |---|---|---|---|
  | EQ | **0.22** | 0.55 | — |
  | Reverb | 0.70 | **0.45** | 0.27 |

- Adding DSP code to the prompt *hurt* reverb (0.45 → 0.77).

**LLM2Fx-Tools** (Doh et al., ICLR 2026) [V].
- **Model.** A fine-tuned Qwen3-4B audio-LLM emits effect-chain tool calls.
- **Structure.** Effect-type accuracy 80%; Gemini 2.5 Flash 78%.
- **Acoustics.** MRS distance 3.13 vs **1.75** for the DeepAFx-ST regressor, so acoustically worse.
- **Listening.** Best MUSHRA (62.8).

**InstructFX2FX** (arXiv 2606.22005, 2026) [V]. An LLM proposes; CLAP gradient or BO refines. MMD drops by about 10–14% versus the LLM's initialisation alone. This is the only direct evidence that "LLM proposes, optimiser refines" beats the LLM.

**LatentScore** (NIME '26, arXiv 2607.00309) [V].
- **Setup.** Text → 34-field synth configuration.
- **CLAP scores.** Sentence-BERT retrieval 0.163, Gemini 0.158, Claude Opus 0.137, *random* 0.139.
- **Code.** Apache-2.0, CPU-only, provider-agnostic via LiteLLM.

**Decomposer** (Kim et al., arXiv 2607.01849, July 2026) [V]. MIDI → **Strudel**.

| System | Compile rate | Onset F1 | Readability |
|---|---|---|---|
| Frontier LLMs | 0.63–0.82 | 0.22–0.28 | — |
| Heuristic converter | — | 0.95 | 0.09 |
| Fine-tuned Qwen3-8B (SFT on 21k Claude-generated pairs + RL on onset-F1 and readability rewards) | — | 0.60 | 0.61 |

- Renders with headless Node Strudel.
- Code Apache-2.0.

**StruSpec, "Executable but Wrong"** (engrXiv 2026, CC BY 4.0) [V].
- **Generation.** LLM Strudel: 81% compile, but only 16% satisfy all hard constraints.
- **Repair.** Localised counterexamples beat generic feedback by +10.8 to +14.8 percentage points. A symbolic-first repair layer cut LLM calls by 78.7%.
- **Up-front contracts hurt first attempts** (23.2% → 18.7%).

**Other code-generation evidence** [V]:
- **Zhang et al. 2024** (arXiv 2409.00856): GPT-4 pass@1 was 76% for Web Audio JavaScript vs 34–53% for Max/graph JSON.
- **Anbazhagan et al. 2025:** LLM-written numpy synthesis produced **no successful speech**.
- **Kouteili et al. 2025:** code-embedding vs audio-embedding correlation ≈ 0.016 before alignment.
- **Strudel FAQ:** community tracks "must not … be used to train AI models without permission"; ChatGPT "generally give[s] wrong answers".

**No paper found** has an LLM write synth code (SuperCollider, Faust, Csound, Strudel, Web Audio or ZzFX) to match a *target recording* in a render-compare-revise loop and report numbers. This was checked through citation graphs but is not exhaustive.

### 2.5 Cross-cutting lessons

1. **Pitch, ratios and delays.** Set them from analysis (CREPE/pYIN/SwiftF0, peak picking) or choose them from a discrete grid. Gradient and spectral-loss search on them fails (§2.3).
2. **Out-of-domain gap.** Every amortised model degrades on real sounds. Fine-tuning with an audio-domain objective on unlabelled target audio is the proven fix.
3. **Black-box search on the true renderer is competitive or best for natural targets.** Examples: Hagiwara (GA), Bogdan (CMA-ES), Südholt (gradient beats GA, but on a white-box tract model), ST-ITO, Genopatch. The knee is about 10³–10⁴ renders for ≤30 parameters.
4. **Discrete structure.** Enumerate a few structures and pick by audio loss (Sound2Synth), or use toggles in BO (FxSearcher), one-hot heads (Le Vaillant) or Gumbel-softmax (DiffMoog). Open-ended GP costs 10⁵–10⁶ renders.
5. **Permutation symmetry.** It hurts amortised and regression models (Masuda 2023, Hayes 2025). Fixed role-ordered slots remove it for search; parameter-space metrics mislead.
6. **Objective matters as much as optimiser.** Synth-JEPA: the same JADE search gives MSS 15.86 with log-mel vs 9.48 with a learned embedding. CLAP is a semantic objective that gets gamed (CTAG, FxSearcher).
7. **Voice-specific failure classes documented:**
   - time-varying spectra in a single patch (Macret)
   - buzz on breath and fricatives from periodic sources (SawSing)
   - creak and breath artefacts (Hayes review)
   - voiced/unvoiced tracker errors (GOLF)
   - non-identifiable vocal-tract shapes (Südholt)

---

## 3. Voice-specific prior art

### 3.1 What a voice can and cannot carry
These findings matter because they define which properties of the take are worth matching literally.

| Source | Finding |
|---|---|
| Lemaitre et al. 2016, JASA 139(1) | Imitators reproduce **absolute pitch and tempo** faithfully. **Sharpness (brightness) is transposed into the imitator's register.** Onsets collapse into two discrete profiles [V]. |
| Lemaitre et al. 2016, PLoS ONE | The best imitations are about as identifiable as "auditory sketches" and sometimes as the referents. They fail on "complex patterns of many overlapping elements", polyphony and arbitrary spectral envelopes [V]. |
| Mehrabi, Dixon & Sandler 2017, JASA | 19 musicians imitated ramps and modulations of pitch, loudness and centroid accurately, even two at once. Mean pitch-ramp error was about 23 cents [V]. |
| Friberg et al. 2018, JASA (SkAT-VG) | Imitations classify from audio into **phonation / supraglottal myoelastic vibration (trills) / turbulence** with 96.8 / 90.8 / 89.0 % cross-validated accuracy (84 features) [V]. This maps directly onto a superdough source choice: oscillator, AM- or low-ratio-FM oscillator, or noise. |
| VocalSketch (Cartwright & Pardo, CHI 2015) | Human 10-way identification from imitations of recordings: everyday sounds 0.80; a single 15-parameter synth 0.54; acoustic instruments 0.45; commercial synth presets 0.42. The best-recognised sounds have salient time variation, such as a siren [V]. |

**Implication for Replicate.** The take's own f0 contour, loudness envelope, voicing/noise class and coarse brightness trajectory are reliable and literal targets. Its detailed spectral envelope is *voice colour*. The owner wants that colour too, so it must come from formant and envelope analysis, not from assumptions about the imitated source.

### 3.2 Query-by-vocal-imitation (QBV): retrieval baselines

**SynthAssist** (Cartwright & Pardo, NIME 2014; ACM MM 2014 demo) [V]:
- **Library:** 10,000 renders of a 15-parameter synth.
- **Features:** 7 descriptor time series (pitch, loudness, inharmonicity, clarity, centroid, spread, kurtosis), each also z-scored ("relative"), giving 14 series.
- **Distance:** a weighted sum of per-feature DTW distances.
- **Feedback:** relevance feedback via Prioritized Shape Averaging.
- **Evaluation:** none quantitative.
- **Motivation (quoted):** "the human voice has a limited timbral range … it is very expressive with respect to how it changes in time".

**Metrics reported by later QBV systems** [V]:

| System | Data | MRR |
|---|---|---|
| TL-IMINET (Zhang, Pardo & Duan, TASLP 2019) | VocalSketch, within category | 0.25–0.46 |
| Kim & Pardo (ICASSP 2019): VGGish, no training | VocalSketch | 0.40–0.46 |
| Kim & Pardo + one positive and one negative imitation as feedback | VocalSketch | 0.49–0.55 |
| CR-IMINET (CHIIR 2020) | VimSketch | 0.348 |
| Greif et al. (DCASE 2024), MobileNetV3 contrastive | VimSketch (coarse) | **0.631** |
| Greif et al., fine-grained, same-class hard negatives | VocalImitationSet | 0.513 (2DFT baseline 0.489) |
| QVIM challenge winner (2025, arXiv 2608.19174) | qvim-dev | 0.29 |

**Takeaway.** Retrieval gets the *category* right but not fine acoustic detail. Use it only as an initialiser, never as the answer. Code:
- Jonathan-Greif/QBV: no licence file [V].
- qvim-aes/qvim-baseline: no licence file [V].

### 3.3 Vocal sketching (SkAT-VG, miMic, SkAT-Studio)

**SkAT-VG.** EU FP7 FET-Open project 618067, 2014–2016, run by IUAV, IRCAM, KTH and Genesis [V].
- **miMic** was published at **TEI '16**, not NIME. It is a microphone with an IMU and buttons; imitations select a sound model, then voice plus gesture control it [V].
- **SkAT-Studio** (Baldan, Delle Monache, Rocchesso & Lachambre, SMC 2016) [V]:
  - Structure: select, then play.
  - The imitation is classified to pick a sound-model family.
  - Hand-made maps: pitch → RPM, centroid → size, spread → resonance, onsets → impacts, ZCR → graininess.
  - It drives only a few descriptors at once, because imitations "cannot be consistently and reliably controlled all together".
  - "Not fully evaluated."
- **Sound Design Toolkit:** GPL-3.0-or-later [V].

**Lesson.** Mapping a handful of robust descriptors onto a parametric model gives a usable direct-mapping baseline. Fine timbre is left to the user.

### 3.4 Vocal percussion → drums
- **AVP** (Delgado et al., Audio Mostly 2019): 28 amateurs, 9,780 utterances, **recorded on built-in MacBook Pro microphones**, CC BY 4.0 [V].
- **Delgado et al. 2022**, per-user calibration [V]:
  - per-user k-NN on CNN embeddings: participant-wise accuracy **0.899 ± 0.025**
  - user-agnostic HMM: 0.725
  - conclusion: few-shot per-user calibration beats generic models.
- **Delgado et al., Interspeech 2022:** drum-sample retrieval from vocalisations, MRR 39.6–42.1% with convolutional autoencoder (CAE) variants vs 34.7% with heuristics. Code Apache-2.0 [V].
- **Mehrabi et al., ICASSP 2018:**
  - CAE features best predicted perceived imitation–drum similarity.
  - "Preservation of temporal information" mattered more than spectral resolution [V].
- **Stowell & Plumbley, JNMR 2010:** in a MUSHRA-type test, an acceptable classification delay for drums is "12–35 ms" [V].
- **Shier et al., NIME 2024:** voice/drum → differentiable 808 snare. See §2.3.

### 3.5 Caren et al. 2024 and Sketch2Sound

**Caren, Chandra, Tenenbaum, Ragan-Kelley & Ma**, "Sketching with your voice: 'non-phonorealistic' rendering of sounds via vocal imitation", SIGGRAPH Asia 2024 (arXiv 2409.13507) [V].
- **Synth:** a Faust source-filter vocal tract (impulse train + noise → resonant formant bank, plus plosive envelopes).
- **Search:** five controls (F0, loudness, vowel, plosive gate, voicedness) × 11 temporal patterns each give an **enumerated grid of 11⁵ = 161,051 utterances**. Selection is a softmax over the cosine similarity of 19 summary features. The full model adds Rational Speech Acts (RSA) pragmatic reasoning.
- **Agreement with human imitation behaviour:** R² of phone-feature distributions vs humans was 0.568 for the baseline and 0.809 for the full model.
- **Preference:** N = 60, 2AFC. The full model beat the baselines and was chosen over real human imitations about 25% of the time.
- **Compute:** all 51,197 FSD50K clips in 14 min on an M1 laptop.
- **Limitations:** stationary textures only; no higher-order temporal structure.
- **Code:** matthewcaren/vocal-imitation, **no licence (all rights reserved)** [V].
- **Relevance:**
  - Exhaustive matching over a *small, discrete, structured* control grid is cheap enough for a laptop.
  - The "baseline" (pure feature matching) is our Replicate case.
  - The RSA layer models *intent*, which fits Perform.

**Sketch2Sound** (Flores García, Nieto, Salamon, Pardo & Seetharaman; ICASSP 2025; arXiv 2412.08550) [V]. The author list corrects the brief.
- **Controls, all at 40 Hz:**
  - A-weighted loudness
  - spectral centroid on a MIDI-like scale
  - CREPE-tiny pitch probabilities, thresholded at 0.1

  These feed a text-to-audio diffusion model.
- **Results** (VimSketch imitations):

  | Configuration | Loudness error | Centroid error | Pitch error | CLAP |
  |---|---|---|---|---|
  | Text only | 13.41 dB | 10.34 st | 13.91 st | 0.273 |
  | Controls, 10-frame median filter (default) | 3.60 dB | 4.43 st | 1.49 st | 0.211 |
  | Controls, no filter | 1.87 dB | 3.21 st | 0.45 st | 0.152 |

  The unfiltered output becomes "speechlike".
- **Limitation:** the centroid control drags the room tone into the output.
- **Code:** none.
- **Relevance:**
  - These three curves are the right extraction set.
  - The median-filter width is a ready-made **compactness knob**: more smoothing gives fewer events and breakpoints and higher semantic fit, but lower literal fit.

**Other voice → sound work** [V, abstracts]:
- Okamoto et al. 2023: imitation + label → environmental sound (VQ + Tacotron2).
- Südholt et al. 2023: vocal-tract gradient inversion (§2.3).
- Mo, Cherep, Singh, Langford & Maes, "Articulatory synthesis of speech and diverse vocal sounds via optimization" (NeurIPS 2024 workshop). Listed, but **full text not found**.

### 3.6 Products

| Product | Verified mechanism | Relevance |
|---|---|---|
| **Synplant 2 Genopatch** (Sonic Charge, 2023) | The user guide describes "making educated guesses about optimal synth settings, listening to the outcomes, and iteratively refining them". Specifics [V]: four parallel strands that converge; source segment ≤2 s; 48-gene patch "DNA"; CPU-only, offline, uses all cores; detected pitch for "Correct Tuning"; a "neural net" mentioned in the changelog | **The closest analogue to Replicate.** Analysis-informed guesses plus iterative render-and-compare search, offering several candidates |
| Krotos Reformer Pro | Real-time mic/audio input drives curated libraries. An Analysis Tool marks transients; libraries are browsable by frequency/amplitude. The matching algorithm is not documented [V/R] | Descriptor-driven concatenative control; sample-based |
| Krotos Dehumaniser 2 | Node-based real-time voice effects (pitch, granular, vocoder, ring mod) reacting to amplitude, pitch and energy [V] | Voice transformation, not matching |
| Vochlea Dubler 2 | Real-time pitch → MIDI; percussive triggers trained on the user's own sounds; vowel → CC [V] | Perform-mode analogue; per-user calibration |
| Imitone | Voice → MIDI with "resonator technology", <30 ms latency; patent US 20170098112 (expired) [V] | Perform-mode pitch tracking |
| RAVE / Neutone / DDSP-VST | Neural timbre transfer [V]. RAVE is **CC BY-NC 4.0**; the Neutone SDK is LGPL-2.1; DDSP-VST is Apache-2.0 and archived | Not code-expressible; research baselines only |

### 3.7 Analysis-resynthesis we can express as Strudel parameters

| Method / tool | Licence (verified) | CPU | Maps onto superdough as… |
|---|---|---|---|
| **LPC** (librosa `lpc`, numpy) | librosa ISC | [C] order 18 at 16 kHz with root-finding: 0.237 s per 10 s of audio (~42× real time) | Pole angle and radius → formant frequency F and bandwidth B. **Use `bandf`=F and `bandq`≈F/B on parallel layers, not `vowel`** (§3.8). Residual energy → voicing/noise layer |
| **Praat / Parselmouth** formants, pitch, HNR | Praat GPL-2+/3+; Parselmouth GPL-3.0 | Fast [R] | As LPC, with more robust tracking. A Python sidecar or port is needed |
| **WORLD / pyworld** (f0, CheapTrick envelope, D4C aperiodicity) | Modified BSD / MIT | Designed for real time | f0 → `note`/`freq` + pitch envelope + vibrato. Envelope peaks → band-pass layers or `partials`. Band aperiodicity → `noise` mix or a separate noise-layer gain and filter |
| **SMS / sms-tools** (harmonic + stochastic) | AGPL-3.0 | Cython available | Harmonic amplitude profile → oscillator choice or **`partials` array**. Stochastic envelope → filtered noise layer. Inharmonic peaks → `fm`/`fmh` or sine layers |
| **f0 trackers** | pYIN (ISC); CREPE / torchcrepe (MIT); PESTO (LGPL-3.0); RMVPE (Apache-2.0); FCPE (MIT); **SwiftF0 (MIT)** | SwiftF0: 14,386 parameters, "180× real time on a single laptop CPU core", range 46.9–2093.8 Hz, ONNX-Web demo. CREPE (full): 12 min for a 2 m 51 s file on an i7 (per the PESTO README) [V] | `note` per event, `penv` glides, `vib`/`vibmod`. Voicing confidence → oscillator vs noise. SwiftF0 tops out near 2.1 kHz, which misses high whistles |
| **Klatt** (klatt-syn, TypeScript) | MIT | Light | A useful **intermediate representation** (F0, AV, AH, AF, F1–F6, B1–B6). Its parallel branch maps 1:1 onto a `stack` of band-pass layers. It can serve as a JS reference renderer |
| Articulatory (Pink Trombone, VocalTractLab) | MIT-style / GPL-3.0 | – | **Not expressible** in superdough. Use only for data, priors or Caren-style inversion |

### 3.8 Superdough facts that matter for voice matching
Read from the source at uzu/strudel main `0a6d61e`, 2026-10-04 [V]. The capability-audit agent owns the full list.

1. **`vowel` is a weak formant model** (`packages/superdough/vowel.mjs`):
   - 15 vowels (a e i o u ae aa oe ue y uh un en an on), each **5 parallel `BiquadFilter` band-passes** with fixed frequency, gain and Q; Q = 40–140; makeup gain 8. The frequencies are hard-coded per vowel, e.g. 'a' = 660/1120/2750/3000/3350 Hz.
   - Using the Web Audio band-pass definition (bandwidth ≈ f/Q), the −3 dB bandwidths are **~6.7–29 Hz** [C]. Natural formants are ~50–150 Hz wide [R].
   - On a harmonic source, output level depends on whether a harmonic happens to hit the centre. For 'a' F1: 0 dB at f0 = 110 Hz, −22.9 dB at 120 Hz, −19.5 dB at 100 or 140 Hz [C, Fork 3].
   - **For literal formants, use `bandf`/`bandq` layers with Q ≈ F/B (~5–15).**
2. **Additive waveforms.**
   - `s("user").partials([...])` builds a `PeriodicWave` from harmonic amplitudes, with optional `phases`.
   - With `s("sawtooth"|"square"|"triangle")`, `partials` scales that waveform's series (`synth.mjs` `waveformN`).
   - A static harmonic spectrum, i.e. a vowel colour *at one f0*, can therefore be written literally per event.
3. **Oscillator `noise` mix.** A dry/wet blend of noise into the oscillator *before* the filters (`synth.mjs`, `noise.mjs`). This gives breathy voice in one event.
4. **Modulators.**
   - Generic `lfo`, `env` and `bmod` controls target node parameters.
   - Per-filter LFOs (`lprate`, `bprate`, …).
   - Multi-operator FM (`fmi`…`fmi8`, `fmh`…`fmh8`).
   - Wavetable position and warp with LFOs; pulse-width LFO; phaser; tremolo; compressor (`superdoughdata.mjs`).
5. **Signals.**
   - Continuous Strudel signals are sampled **at the event's start** (`signal.mjs`: `func(state.span.begin)`).
   - So a parameter is constant within an event unless an envelope, LFO or modulator moves it.
   - Formant or brightness trajectories must therefore be **(a) envelopes/LFOs, (b) split into several events, or (c) approximated**.
6. **ZZFX.**
   - `s("z_sine"|"z_triangle"|"z_sawtooth"|"z_tan"|"z_noise"|"z_square")` with `zrand`, `slide`, `deltaSlide`, `pitchJump`, `pitchJumpTime`, `znoise`, `zmod`, `zcrush`, `zdelay`, `tremolo`, ADSR, or a raw `zzfx` array.
   - It is rendered by a pure-JS `buildSamples` (`zzfx_fork.mjs`), so it is trivially renderable offline. Good for "pew/boing/zap".
7. **Three engines exist:**
   - **superdough:** Web Audio nodes plus worklets; the default.
   - **supradough:** "platform agnostic synth … a reimplementation of superdough", a pure-JS per-sample `Dough` class (AGPL-3.0, v1.2.4). It ships a Node WAV-export proof of concept.
   - **@strudel/dough:** a WASM "dough-synth" engine integration ("Uses dough as the audio engine").

   At this commit supradough has **no `vowel`, `room`, `partials`, wavetable or ZZFX**. Its band-pass envelope is `bandf·(1 + 2^bpenv·env)` and its filters are two-pole state-variable filters, **not Web Audio biquads** (`dough.mjs`).
   - **Consequence:** a supradough-based search proxy must be validated against superdough output. Alternatively, Auralize could play back through the engine it optimises against (open question §10).

---

## 4. Losses and similarity measures

### 4.1 Spectral losses are pitch-blind (and partly level-blind)

**Turian & Henry 2020**, "I'm sorry for your loss" (arXiv 2012.04572) [V].
- **Setup:** stationary sinusoids at 30–4000 Hz; tests whether each distance ranks the closer pitch as closer.

  | Distance | ε→0 | ±30 cents | ±600 cents |
  |---|---|---|---|
  | Mel | 0.511 | 0.479 | 0.580 |
  | log-spectrogram | 0.548 | 0.541 | 0.679 |
  | log-MSS | 0.532 | 0.665 | 0.879 |
  | MSS (linear, 6 windows) | 0.771 | 0.905 | 0.978 |
  | log₂ spectral centroid | 0.515 | 1.000 | 1.000 |

  Level accuracy for MSS: 0.53–0.55, near chance. MFCC is best on level (0.93–1.0).

**Schwär & Müller 2023**, IEEE SPL [V].
- **Cause:** MSS irregularity comes mostly from spectral leakage.
- **"Smooth MSS"** (flat-top window, log(1+x), squared L2): an unsupervised DDSP autoencoder reached a mean f0 error of **27±35 cents** vs **838±647** for the original MSS. Raw pitch accuracy on MDB-melody-synth was 0.81 vs 0.01.

**DiffMoog** [V]:
- Mel losses are at chance for the direction of square/saw frequency.
- A Wasserstein-in-time linear spectrogram reaches only 0.71–0.75.

**Practical rules:**
- Set f0 from a tracker and keep it out of the spectral loss, or restrict it to ±50 cents.
- Add explicit f0, loudness and centroid trajectory terms.
- Prefer smooth-MSS settings.
- Level-normalise both signals, or include an MFCC or loudness term for level.

### 4.2 Scattering / JTFS
- **Lostanlen et al.**, EURASIP JASMP 2021 [V]:
  - 31 participants clustered 78 playing-technique notes.
  - **JTFS + LMNN metric learning: AP@5 99.0%**; Euclidean JTFS 92.9%; MFCC 81.8%.
  - The top score relies on a metric learned from the human data.
- **Vahidi et al.**, "Mesostructures" (JAES 2023) [V]:
  - MSS is insensitive to amplitude modulation, has many local minima and is unstable under time shifts.
  - JTFS gradients point at the target for an AM/FM arpeggiator.
  - Code cyrusasfa/meso-dtfa (MIT).
- **Han, Lostanlen & Lagrange** (ICASSP 2023; TASLP 2024), PNP loss: a quadratic approximation of JTFS, 100× faster than DDSP-style gradient descent [V].

  | Method | JTFS distance / MSS (AM/FM arpeggiator) | JTFS distance / MSS (drum synth) |
  |---|---|---|
  | PNP | 3.2 / 0.26 | 32 / 0.78 |
  | DDSP-MSS | 47 / 1.1 | 87 / 1.3 |

- **SCRAPL** (2026): random scattering paths make JTFS affordable [V, abstract].
- **Kymatio:** BSD-3; JTFS supports NumPy and PyTorch backends [V].
- **Use for Auralize:** vibrato, tremolo, growl/roughness and trills (myoelastic vibration) are mesostructure. A JTFS or modulation-spectrum term helps exactly where MSS fails. It is too heavy for a 10⁴-render inner loop, but fine for re-ranking.

### 4.3 DTW-aligned descriptor trajectories
- **SynthAssist** uses a weighted DTW over 14 descriptor series [V].
- **Salimi, Hindle & Zaïane** (TASLP 2025) [V]:
  - Four Faust synths × four losses, blinded ratings (ρ = 0.86 between raters).
  - **Spectrogram SIMSE won on band-pass noise; JTFS on the additive synth; soft-DTW on the amplitude envelope won on both AM synths.**
  - MSS and parameter-loss rankings disagreed with listeners in 3 of 16 cases.
- **Salimi et al. 2026** (out of domain, ICC = 0.86 between raters) [V]: SIMSE is best for filter cutoff; DTW-envelope for AM and pulsating pitch; JTFS for smooth glides.
- **Hayes et al. 2025** report wMFCC (L1-DTW between MFCC series) and RMS-envelope cosine alongside MSS [V].
- **Mehrabi et al. 2018** [V]. Imitation–drum similarity, 63 listeners, 9,126 ratings. Share of sounds where the feature predicted the ratings:

  | Feature | Share of sounds |
  |---|---|
  | CAE features | 83.3% |
  | Drum-similarity measure (PK08) | 53.3% |
  | MFCC statistics | 46.7% |
  | Temporal descriptors | 40.0% |

### 4.4 Learned perceptual metrics: DPAM and CDPAM
- **DPAM** (Interspeech 2020) and **CDPAM** (ICASSP 2021): trained on speech JND and triplet data, with good correlation on speech datasets (e.g. DPAM Spearman 0.61–0.71) [V].
- **No evidence they transfer to non-speech or synth sounds.** Tian et al. 2025 found CDPAM "does not adapt well to musical timbre" [V].
- MIT licence; 22.05 kHz input. **Not recommended** as a main loss.

### 4.5 Embedding distances
- **Tian, Lattner & Saitis**, ISMIR 2025 [V]. 21 timbre-dissimilarity datasets, 2,614 pairwise ratings, 334 samples.
  - **CLAP "style" embeddings** (mean and variance of internal features) aligned best.
  - **MFCC stayed competitive** and beat many trained models.
  - MSS and CDPAM underperformed; JTFS was moderate.
- **Thoret et al.**, Nature Human Behaviour 2021 [V]. 17 timbre datasets.
  - A learned spectrotemporal-modulation metric explains a median 78% of variance.
  - The *unweighted* modulation representation explains 11%; the averaged auditory spectrum 19%.
  - Learned weights transfer poorly between datasets (median Spearman 0.25).
  - Energy below a 15 Hz rate and around 1 cycle/octave matters.
- **Tailleur et al.**, EUSIPCO 2024 (environmental sounds, FAD vs ratings) [V]: **PANNs best (Spearman > 0.5), VGGish < 0.1**; music embeddings worse.
- **Gui et al.**, ICASSP 2024 (music) [V]: CLAP best at musical quality, EnCodec at acoustic quality, VGGish barely above chance. Toolkit: fadtk (MIT).
- **Vinay & Lerch**, ISMIR 2022 [V]: no significant correlation between MSE/MAE and listening ratings for neural-synth output.
- **CLAP as an optimisation target is gamed:**
  - CTAG's CLAP scores exceed those of real sounds.
  - FxSearcher: CLAP correlation with preference "diminishes at higher score ranges".
  - ST-ITO: CLAP gets 56% on production-style classification vs MFCC 74% [V].
- **Licences** [V]:
  - LAION-CLAP code CC0 (Hugging Face weights Apache-2.0); MS-CLAP MIT.
  - **MERT weights CC BY-NC 4.0 (research only).**
  - EnCodec, DAC and PANNs inference: MIT.
- **Sizes:** PANNs CNN14 ~80M parameters; CLAP ~158M [V].

### 4.6 Which measures agree with humans, on what data

| Data | Best-correlated | Poor | Evidence |
|---|---|---|---|
| Instrument timbre (pitch- and loudness-normalised) | CLAP-style embeddings; learned modulation metric; MFCC is a good cheap baseline | MSS, CDPAM, unweighted modulation | Tian 2025; Thoret 2021 |
| Playing techniques / mesostructure | JTFS (+ learned metric) | MFCC | Lostanlen 2021; Vahidi 2023 |
| Vocal imitation vs drum target | Temporal learned features (CAE) | MFCC stats, raw temporal descriptors | Mehrabi 2018 |
| Simple-synth matches | Depends on the task: spectrogram SIMSE for filters, DTW-envelope for AM, JTFS for glides | L1 spectrogram rarely best | Salimi 2025/2026 |
| Generative sets (FAD) | PANNs for environmental sound, CLAP for music | VGGish | Tailleur 2024; Gui 2024 |
| Pitch | Explicit f0 / centroid / optimal-transport terms | Mel, log-MSS | Turian 2020; Schwär 2023 |

**Gap.** **No published human-similarity ratings exist for "synth render vs. the voice recording it imitates".** Auralize will have to collect its own (§8.3).

**Recommended composite loss for Replicate** [E, from the evidence above], computed per segment after level normalisation:
- f0 error in cents on voiced frames, plus voicing agreement;
- loudness envelope in dB (L1 or soft-DTW);
- smooth-MSS / log-mel with a scale-invariant term;
- wMFCC or MFCC-statistics term;
- a coarse spectral-envelope term (LPC or cepstral envelope distance), which is pitch-independent colour;
- optionally a modulation or JTFS term for vibrato, growl and trills;
- PANNs/CLAP cosine **only for re-ranking** the final handful of candidates.

Calibrate the weights with a small 2AFC panel.

---

## 5. Search strategies compared for a CPU laptop

### 5.1 Strategy comparison

| Strategy | Per-match cost on the i5 laptop | Quality on voice / real targets (evidence) | Needs | Discrete choices | Main failure modes | Role in Auralize |
|---|---|---|---|---|---|---|
| **A. Direct DSP analysis → parameter mapping** (SkAT-Studio maps; SynthAssist / Sketch2Sound descriptors; Macret's envelope follower; Bogdan's analysis-based init; Klatt-style intermediate representation, IR) | ms. LPC ~42× real time [C]; SwiftF0 180× real time on one core [V] | Literal for f0, timing and loudness. Coarse for timbre. Bogdan: init "places the initial point in the correct basin" [V] | Nothing to train | Rules or a small classifier, e.g. Friberg's phonation / myoelastic / turbulence at 89–97% [V] | Mapping errors from engine semantics (`vowel` Q, filter and envelope definitions); no fine colour; tracker errors (octave, voicing) | **Always first.** Initialiser plus the "instant" answer |
| **B. Retrieval from a pre-rendered library + local refinement** (SynthAssist DTW; SynthScribe CLAP over 3.5k presets; QBV embeddings; Caren's 161k-utterance grid; Shier 2025 k-d tree; Braun & Finkelstein GNN) | Lookup ms to 100 ms after an offline render of 10⁴–10⁶ patches. Caren: 51k queries in 14 min on an M1 [V] | Category-level: QBV MRR 0.29–0.63; fine-grained 0.51, barely above a 2DFT baseline [V]. Good starting points | Library rendering (local overnight or Runpod), a descriptor or embedding index | Natural: the library spans structures | Coverage of continuous space; the embedding must reward *literal* closeness (render vs recording) rather than category | Phase 1.5: extra CMA-ES starting points; Perform-mode preset ranking |
| **C. Black-box optimisation on the true renderer** (GA, CMA-ES, BO, novelty search, Nevergrad portfolios) | 10²–10⁴ renders. supradough at 8–26 ms per 1.2 s voice per core [M] gives seconds to a minute with 8 workers | **Best-supported family for natural targets**: Hagiwara (GA best on animal vocalisations), Bogdan (CMA-ES ≫ Adam), ST-ITO, FxSearcher (BO, MOS 3.48), Genopatch, Masuda QD [V] | A fast deterministic renderer and a good loss | Enumerate templates (one run each, Sound2Synth-style); BO handles on/off toggles (FxSearcher); GA handles integers | Local minima in frequency-like parameters (pitch, high-Q band centres, FM ratios); range "cheating" (Bogdan); stochastic noise sources; loss gaming | **Core refine engine** |
| **D. Gradients through a differentiable re-implementation** (DDSP, Masuda, DiffMoog, torchlpc/philtorch, Shier 808, Südholt vocal tract) | 100–2,000 steps × 10–30 ms on a CPU core [V: DiffAPF 29–32 ms/step on M1] | Good for amplitudes, filter gains and cutoffs and envelopes **given f0**. Bad for frequencies, FM, delays and ADSR times (Hayes review; DiffMoog; Masuda 2023) [V] | A PyTorch/JAX twin of the superdough subset with verified parity | Gumbel-softmax or enumeration | Parity drift between twin and Web Audio; pitch and ratio non-convexity; slow to engineer | Optional later: polish of continuous parameters within a fixed template |
| **E. Amortised inverse network on synthetic renders (+ refine)** (InverSynth, FlowSynth, AST, Hayes flow matching, SynthRL, DDSynth-RL) | Inference ms (small CNN) to ~1 s (100-step flow); training on Runpod with 10⁵–10⁶ renders | In-domain strong. **Voices are out-of-domain and fail** (FlowSynth; Sound2Synth MOS 1.94) unless fine-tuned on unlabelled target audio (Masuda "Real", SynthRL-o MOS 3.01, DDSynth-RL) [V] | Dataset rendering plus GPU training; voice-domain fine-tuning data (VimSketch, AVP, own takes) | One-hot heads, flows, discrete diffusion; **symmetry needs equivariance or ordering** (Hayes 2025) | Domain gap, symmetry, maintenance whenever superdough changes | Phase 2: speed-up and robust init if C is too slow or gets stuck |
| **F. LLM proposes code with render feedback** | 1–8 LLM calls (seconds each) plus renders; API cost or local model RAM | Structure: effect choice 78–80% [V]. Numbers: poor (LatentScore ≈ random on CLAP; Decomposer F1 0.22–0.28 for frontier LLMs) [V]. **No recording-matching study exists** | Provider-agnostic adapter (LiteLLM/OpenAI-compatible/Ollama) | Strong: picks layers, sources, effects | Compile-but-wrong (81% vs 16% for StruSpec); hallucinated controls; drift; slow | Optional structure proposer and refactorer behind a re-render gate; feedback as localised diffs (StruSpec) |
| G. Renderer-free learned objective (Synth-JEPA) | 0 renders per candidate, 2,048 objective evaluations | Beat render-in-the-loop JADE in-domain (MSS 8.44 vs 15.86 with log-mel); 85% A/B preference [V] | 1M-step training per synth | — | Not trained on voices; per-synth training | Watch; not for a prototype |

### 5.2 Renders per match reported in the literature

| System | Optimiser | Parameters | Renders per match | Wall-clock |
|---|---|---|---|---|
| FxSearcher 2025 | GP-BO | 26 (incl. 4 toggles) | ≤100 | ~72 s on RTX 3090, CLAP-dominated [V] |
| Südholt 2023 | Gradient | vocal-tract areas | 100 steps | — [V] |
| Salimi 2026 | RMSProp | small | 200 steps | — [V] |
| ST-ITO 2024 | CMA-ES | 36–73 | ≤1,600 | ~1 min [V] |
| Synth-JEPA 2026 | JADE + Adam | 139 | 2,048 objective evaluations | GPU, figure only [V] |
| Shier 2025 | GA | per synth | 2,500 (25 × 100) | ~21 min for 267 hits [V] |
| SynthBot 2008 | GA | 16–40 | 10⁴ | ~3 min [V] |
| Bogdan 2026 | CMA-ES (λ=40) | 28 | 10⁴ (90% of the gain); 10⁵ total | 18 s per 10⁴ on an M4 CPU [V] |
| CTAG 2024 | LES | 78 | 15k–30k | 28–50 s on V100 [V] |
| Masuda QD 2021 | Novelty search | 30–61 | 4×10⁴ | 20–25 min (Dexed), 95% rendering [V] |
| Yee-King 2018 | GA / HC | 22–132 | ~2×10⁵ / ~6.6×10⁵ | ~2 h / ~7 h [V] |
| Mitchell 2007 | ES | 4–12 | 2.8×10⁵ | — [V] |
| Garcia 2001 | GP + inner GA | topology | up to ~4×10⁵ | 22–100 h [V] |
| Macret 2014 | CGP + GA | topology | ≤3.75×10⁶ | 5 h on 50 nodes [V] |
| Hayes 2023 sinusoids | Adam (surrogate) | K sinusoids | 50k–100k steps | — [V] |

**Rule of thumb** [E]. With f0 fixed by analysis and ≤20 continuous parameters per template:
- about 300–1,000 renders gives a usable "convert" result;
- about 2,000–10,000 renders is a "refine".

### 5.3 Discrete choices and permutation symmetry

**Handling discrete choices.** What the literature does [V], and what we recommend:
- **Enumerate structures and pick by audio loss.** Sound2Synth trains 32 models, one per DX7 algorithm. Caren enumerates a full grid.
  - *For Auralize:* a small library of 6–12 templates. Run each that the analysis cannot rule out, and pick by loss + complexity.
- **One-hot / categorical heads** (Le Vaillant: categorical accuracy 63→86%), **Gumbel-softmax** (DiffMoog) and **discrete diffusion** (DDSynth-RL). These are needed only for amortised models.
- **Binary toggles in BO** (FxSearcher: 4 on/off effect switches).
  - *For Auralize:* use for optional modules: noise layer on/off, distortion, delay, room.
- **Integer grids for ratio parameters.** DDX7 fixes FM ratios; NAS-FM searches them.
  - *For Auralize:* `fmh` ∈ {0.5, 1, 2, 3, …}, `vowel` ∈ the 15 letters, oscillator ∈ {saw, square, triangle, sine, user+partials}. Use the outer loop, not a gradient.

**Handling permutation symmetry.** Interchangeable stacked layers create K! equivalent optima.
- It does not hurt black-box search's loss, but it does hurt:
  - amortised models (Masuda 2023 "Unordered"; Hayes 2025 "even with permutation-invariant losses") [V];
  - parameter-space evaluation (Hayes: parameter metrics "uninformative and possibly misleading") [V].
- **Fix:** role-ordered slots. Layer 1 is the voiced source; formant layers are parametrised as F1 < F2 < F3 via cumulative log-gaps, e.g. F2 = F1·(1 + softplus(u)); the noise layer is last.
- **Our pilot confirms the evaluation trap.** In-domain parameter error was almost the same with and without the best layer permutation (0.264 vs 0.268), because the search was far from recovering parameters at all (§5.5).

### 5.4 Renderer options: the inner loop decides feasibility

| Renderer | Fidelity to what users hear | Speed | Notes |
|---|---|---|---|
| **superdough in OfflineAudioContext** (Electron/Chromium) | Exact, if the same browser engine plays back | Faster than real time [R]; not measured here | Rendering in the app itself avoids parity problems. Parallelism needs several contexts or windows. Noise sources are not seedable, so use repeated renders or seed patches |
| superdough in **node-web-audio-api** (v2.2.0, BSD-3-Clause, Rust) | Near-exact, if its node implementations match Chromium (unverified) | Not measured | A separate agent's render proof-of-concept exists under `/mnt/data/Auralize/ext/render-poc` (superdough 1.3.0 + node-web-audio-api 2.2.0) |
| **supradough** (pure JS `Dough`, AGPL) | **Different engine**: 2-pole SVF filters, different `bpenv` formula; no `vowel`, `room` or `partials` | **8–26 ms per 1.2 s single voice on one core** [M] (sine+FM+penv 7.8 ms; saw+LPF env 10.1 ms; saw+BPF+vibrato 12.4 ms; white+HPF 9.2 ms; supersaw 26.1 ms) | Worker-thread parallel, deterministic if `Math.random` is seeded. **Option: make it, or the WASM `@strudel/dough`, Auralize's playback engine for Replicate output**, so optimiser and playback match |
| Custom NumPy / JS proxy of the template subset | Approximate; must be validated | Fast (vectorised) | Risk of semantic drift |
| Differentiable twin (PyTorch + torchlpc/philtorch biquads) | Approximate | 10–30 ms per gradient step | Only if strategy D is pursued |
| SynthAX / torchsynth | Not superdough | ~1,000× real time on CPU (SynthAX) [V] | Templates for a vectorised proxy only |

**Measured feasibility** [M]. supradough's single-voice cost implies about 50–150 single-voice renders per second per core. That is about 400–1,000/s on 8 workers for a ~1 s, 1–4-layer segment, so about **2–10 s for 2,000 renders**.
- In the pilot, on a heavily shared machine (load average ~20) with the Python-side loss included, 2,000 renders of a 4-layer, 0.9 s patch took **~80 s**. That is ~40 ms per candidate end-to-end.
- Faster options: compute the loss in the JS workers, cache target features, and downsample to 24 kHz for search.

### 5.5 Pilot (session 1): CMA-ES on supradough against synthetic voice targets
Partial results so far [M] (scratchpad `bench/pilot2.py`; 3 band-passed saw layers + band-passed white-noise layer, shared ADSR + vibrato, 18 normalised parameters; loss = level-normalised 5-scale STFT (spectral convergence + log-magnitude L1); 2,000 renders per run; 8 Node workers; machine shared, load ~20):
- **In-domain** (target rendered by the same template, random hidden parameters), random init → CMA-ES: loss 2.339 → 1.680 (250 renders) → 1.402 (1,000) → **1.353 (2,000)**; parameter MAE 0.264 (best layer permutation) vs 0.268 (as ordered) on a 0–1 scale — i.e. **even in-domain, a naive 18-D search from random init does not recover the patch in 2,000 renders** (high-Q band-pass centres on a harmonic source behave like frequency parameters: rugged landscape). 78 s wall.
- **Synthetic voice, static /a/** (impulse-train glottal source with −12 dB/oct tilt, jitter, 5.5 Hz vibrato, aspiration noise, 4-formant cascade 700/1150/2600/3500 Hz): DSP analysis found f0 MIDI 49.32 (true 49.65 at start; target drifts +0.3 st), LPC formants 703/1142/2648 Hz. DSP-init alone: loss 4.697. Random init + CMA-ES: 4.659 → 2.240 (250) → 1.828 (1,000) → **1.724 (2,000)**, 104 s.
- **Completed from the saved log** (`/mnt/data/Auralize/ext/prev-scratchpad/bench/pilot2.log`, read in session 2) [M]: static /a/ DSP-init + CMA-ES 4.697 → 1.996 (250) → 1.829 (1,000) → **1.694 (2,000)**, slightly better than random init (1.724). Glide /a/→/o/: DSP-init alone 3.583; random init + CMA-ES 2.909 → 2.112 → 1.891 → **1.828**. The remaining glide runs (DSP-init, `bpenv` glide template, two segments) never ran because the session ended.
- Superseded by the session-2 spike on the real renderer and real voices (§5.6).

### 5.6 Session-2 spike: CMA-ES on the REAL superdough renderer, 10 real vocal sounds [M]
**Setup.** `render-poc/cmaes_vocal.py` + `render-server.mjs` (8 headless-Chromium pages, deterministic renders, page recycling; track 5 §4.5–4.8).
- **Targets:** 4 sustained sung notes from vocadito (117, 168, 366, 394 Hz; CC BY 4.0), 2 one-second hum excerpts from HumTrans (CC BY-NC 4.0, evaluation only), and 4 beatbox hits from AVP participant 1 (kick, snare, closed hat, open hat; CC BY 4.0).
- **Template:** the pilot's: 3 band-passed `sawtooth` layers at the analysed pitch + 1 band-passed `white` layer, shared ADSR, vibrato, pitch envelope and a ±1 semitone detune; 21 normalised parameters. It emits readable Strudel, e.g. the fitted kick:
  ```js
  stack(
    note(53.90).s("sawtooth").bandf(476).bandq(2.45).gain(1.000).vib(8.00).vibmod(0.416).penv(12.93).pdecay(0.014),
    note(53.90).s("sawtooth").bandf(150).bandq(2.35).gain(0.536).vib(8.00).vibmod(0.416).penv(12.93).pdecay(0.014),
    note(53.90).s("sawtooth").bandf(683).bandq(30.00).gain(0.271).vib(8.00).vibmod(0.416).penv(12.93).pdecay(0.014),
    s("white").bandf(300).bandq(8.00).gain(0.577)
  ).attack(0.022).decay(0.125).sustain(0.137).release(0.429)
  ```
- **Initialisation:** onset/offset from RMS, f0 by pYIN, LPC formants, spectral centroid, voiced/unvoiced decision.
- **Loss:** level-normalised multi-resolution STFT (spectral convergence + log-magnitude L1, FFT 2048–128). Budget 1,500 renders per run; population 16.
- **Conditions:** DSP-init only; DSP-init + CMA-ES (σ0 = 0.15); random init + CMA-ES (σ0 = 0.3).
- **Extra metrics on the best fit:** log-mel L1 (dB, 64 bands) and median f0 error (cents, pYIN on both).

**Results** (`/mnt/data/Auralize/renders/cmaes/results.json`, `summary.md`; target and fit WAVs and `.strudel` files are next to them for listening):

| target | f0 (Hz) | DSP-init loss | DSP+CMA @250 | DSP+CMA @1500 | random+CMA @250 | random+CMA @1500 | log-mel L1 dB: init → DSP+CMA | f0 err (cents) | wall (s) |
|---|---|---|---|---|---|---|---|---|---|
| sung_vocadito_4 | 117 | 2.80 | 2.06 | 1.85 | 2.20 | 1.85 | 9.9 → 6.8 | 10 | 34 |
| sung_vocadito_39 | 168 | 2.70 | 1.96 | 1.82 | 2.08 | 1.83 | 9.9 → 6.3 | 35 | 36 |
| sung_vocadito_2 | 394 | 2.41 | 1.86 | 1.67 | 1.87 | 1.78 | 9.3 → 8.4 | 10 | 36 |
| sung_vocadito_37 | 366 | 1.84 | 1.62 | 1.45 | 1.61 | 1.50 | 8.6 → 9.5 | 20 | 36 |
| hum_F01_0143_0002_1 | 520 | 2.77 | 2.40 | 2.33 | 2.67 | 2.38 | 12.7 → 11.6 | 20 | 35 |
| hum_F01_0195_0002_1_D | 392 | 2.77 | 2.41 | 2.25 | 2.42 | 2.30 | 13.7 → 10.6 | 20 | 36 |
| beatbox_Kick | (175) | 2.40 | 1.74 | 1.44 | 1.75 | 1.47 | 13.8 → 7.8 | – | 18 |
| beatbox_Snare | (188) | 2.72 | 2.21 | 2.05 | 2.49 | 2.29 | 13.4 → 8.5 | – | 18 |
| beatbox_HHclosed | – | 3.86 | 2.82 | 2.40 | 2.49 | 2.22 | 18.8 → 9.4 | – | 19 |
| beatbox_HHopened | (213) | 3.16 | 2.54 | 2.21 | 2.50 | 2.26 | 15.6 → 8.4 | – | 18 |

**What it shows:**
1. **The loop is affordable on the laptop:** 1,500 real superdough renders + losses take ~35 s for a 1 s sound and ~18 s for a beatbox hit (≈ 43 candidates/s end to end; the Python loss, not rendering, is now the bottleneck: 0.23 s vs 0.12 s per batch of 16). 30,110 renders in total for this spike.
2. **CMA-ES always helps:** loss falls 16–40% (mean 29%) from the DSP initialisation; **73% of that gain arrives within 250 renders (~6 s)**. A user-facing "quick" setting of ~250–500 renders is realistic.
3. **DSP initialisation helps, modestly:** it beats random init at 1,500 renders on 9/10 sounds and at 250 on 7/10, with the biggest early gaps on the snare and the first hum. It also lands on interpretable values (pitch from analysis, formant-like band centres). The exception, the closed hat, had a bad pitched/unpitched initialisation (f0 = 1,000 Hz, the search ceiling), which is a fixable analysis bug.
4. **The template, not the search, limits fidelity.** Final log-mel errors are still 6–12 dB; several parameters sit on their bounds (bandf 150 Hz, bandq 30, vib 8 Hz); hums fit worst (a hum is mostly a strong fundamental with nasal resonances, which sawtooth band-passes imitate poorly). The pilot's in-domain run (target made by the same template) also plateaued around 1.35, so part of the remaining error is search difficulty with high-Q band-passes on a harmonic source.
5. **Pitch is held by analysis:** median f0 errors of 10–35 cents on sung and hummed targets with the ±1 st detune parameter free. Keep pitch out of the search, or bound it to ±30 cents.
6. **Loss and metric disagree sometimes** (vocadito_37: STFT loss improved, log-mel L1 got worse). The production loss needs a perceptual component and a listening check (§8).

**Not done in this spike** (next steps, see §9): oscillator-type choice (sine/triangle/saw/pulse) as a discrete outer loop; multi-segment fits for glides and attacks; a transient layer for consonant onsets; per-parameter quantisation for readable code; listening tests.

---

### 5.7 Session-3 Step A: fast scoring (in-page loss, cached target, 24 kHz) [M]
**What changed** (`spikes/render-poc/`: `src/score.mjs`, `scoreCodes` in `src/render-core.mjs`, `score-server.mjs`, `fastfit.py`, `step_a.py`, `bench/bench_score.py`):
1. **Target cached once per page** (`setTarget`): its STFT magnitudes, norms and log-magnitudes at each resolution. The spike recomputed them for every candidate.
2. **Scoring moved into the render page.**
   - A JS real FFT (radix-2, n/2 complex + split) computes the loss next to the render, so only numbers leave the page, not audio.
   - The JS loss equals the Python `mss()` to ≤ 2.4e-7 on identical audio (fast `log` approximation included).
   - Every page scores its own share of the batch, so scoring runs in parallel.
3. **24 kHz renders and 3 resolutions** (FFT 1024/256/64 = the 43/11/2.7 ms windows of the 48 kHz 2048/512/128 set).
4. **Render/score overlap:**
   - Inside a page, render i+1 is scheduled and started before render i is scored; each context gets its own audio controller, reset explicitly.
   - Gain: +40% on 1 page (76 → 106 candidates/s), nothing measurable on 4 pages, which already overlap each other.
5. **Fast analysis:** a vectorised YIN at 16 kHz replaces `librosa.pyin`.
   - 4–10 ms instead of 33–55 ms per sound, with the same f0 to < 1 Hz.
   - It also fixes the spike's closed-hi-hat analysis bug: pYIN called it pitched at 1,000 Hz; YIN calls it unpitched.

**Throughput** (laptop, 4 pages at `nice 10`, batches of 16 as CMA-ES uses; `bench/bench_score.py`):

| target | session-2 path (48 kHz render → audio to Python → 5-res loss) | in-page, 24 kHz, 3-res |
|---|---|---|
| 1.03 s sung note | 45.5 candidates/s | 239 (pipelined 220–281) |
| 0.43 s beatbox kick | 96 | 389 |

**Per-candidate cost in one page** (1 s target): evaluate code 0.9 ms, schedule 1.4 ms, render 5.3 ms (1.7 ms of it not hidden when pipelined), score 4.0 ms.
- The score is now FFT-bound: 2.8 of 3.7 ms in Node, ~10 µs per 1,024-point frame.
- The next 2× would come from fewer frames (hop n/2) or dropping the 64-point resolution. That changes the loss, so it's left to the Step B loss.

**Time to quality.** `step_a.py`: 10 spike sounds × {CMA-ES, CMA-ES 304 + LM} × 2 seeds × 3,000 renders. Clock starts when recording finishes, so analysis and target caching are included. Mean best loss (24 kHz 3-res scale):

| | @1 s | @2 s | @5 s | @10 s | @250 | @500 | @1000 | @1500 | @3000 | stall rule fires at |
|---|---|---|---|---|---|---|---|---|---|---|
| CMA-ES | 2.154 | 2.043 | 1.927 | 1.852 | 2.081 | 1.998 | 1.917 | 1.869 | 1.816 | 1,433 renders / 7.9 s |
| CMA-ES + LM | 2.150 | 2.016 | 1.886 | 1.823 | 2.081 | 1.917 | 1.874 | 1.835 | 1.794 | 1,291 renders / 7.8 s |

What the table shows:
- **First draft after ~1 s, refined result after ~5–8 s, on 4 laptop pages.**
  - 1 s gives roughly the spike's 250-render quality, which took ~6 s in session 2.
  - 2 s gives its 500-render quality.
  - The stall rule (< 0.5% gain over the last 400 renders) stops at ~1,300–1,400 renders, ~8 s.
  - The session-2 loop needed ~35 s for 1,500 renders.
- **LM polish helps a little at equal budget:**
  - −4% at 500 renders, −2% at 1,000, −1% at 3,000 on the search loss;
  - better on 6/10 sounds and worse on 4;
  - The Jacobian is finite differences on a pooled log-band residual: 1 + n + 4 renders per iteration, with 4 damping values tried in parallel and steps accepted on the true loss.
  - Worth keeping as a cheap final stage, not a game changer.
- **Caveat:**
  - **Percussive targets:** the 24 kHz/3-res proxy transfers to the 48 kHz/5-res loss (kick 1.46–1.54 vs session-2 1.44; closed hat 2.26–2.34 vs 2.40; open hat 2.08 vs 2.21).
  - **Sustained sung notes:** it doesn't (e.g. vocadito_4 2.17–2.24 vs 1.85), because content above 12 kHz and the 85 ms resolution are invisible to it.
  - This matters only for the old literal loss. Step B's feature loss (§5.8) is defined at 24 kHz, and its final check scores the 48 kHz superdough render resampled to 24 kHz.

Results: `/mnt/data/Auralize/renders/step_a/` (results.json with traces; fit WAVs and `.strudel` per method).

### 5.8 Session-3 Step B: synth-target Replicate (L8), imitation-feature loss, synth-only templates [M]
**Goal change (DECISIONS L8):** the patch should sound like *the synth the voice was imitating*, so the
loss compares what imitations carry, not spectra.

**Feature loss** (`featuresOf` / `featLoss` in `src/score.mjs`, computed in the page at 24 kHz; the
target's features are cached once). Weights in `FEAT_W`:

| term | definition | weight |
|---|---|---|
| loudness envelope | 20 ms frames, 5 ms hop, dB re peak (floor −60); mean abs. difference / 10 over frames where either is above −50 dB | 1.0 |
| pitch contour | YIN on 8 kHz audio (25 ms frame, 15 ms hop, threshold 0.15) with an octave-error fix (§ below); mean semitone error / 2 on jointly voiced frames, clipped at an octave | 1.5 |
| voicing | fraction of frames where exactly one of the two is voiced | 0.5 |
| relative brightness | spectral centroid (log2 Hz, 90 Hz–10 kHz) per 1024-point frame, each sound's power-weighted mean removed; mean abs. difference in octaves on frames where the target is above −40 dB | 1.0 |
| absolute brightness | difference of the mean centroids beyond a ±0.5 octave dead zone | 0.5 |
| noisiness | log spectral flatness per frame, mean abs. difference / 3 | 0.7 |
| attack | −30 dB → −3 dB rise time, abs. log ratio / log 4 (floor 5 ms) | 0.5 |

The least-squares residual for the LM polish uses masks from the target only, so it has a fixed
layout across candidates.

**Octave errors.** Plain YIN locked onto the 2nd harmonic of a sung "ee" for 14 of 66 frames
(vocadito_2), and the search then "matched" the octave errors.
- **Fix:** split the voiced track at jumps > 600 cents between adjacent frames, and fold back runs
  shorter than 120 ms that sit 1200 ± 350 cents from a longer neighbour. Continuous glides are
  untouched.
- **Effect:** vocadito_2's final loss went from 2.83 to 0.65 (local run).

**Templates** (`synthtpl.py`): a `Structure` is a tone layer (wave ∈ sine / triangle / sawtooth / square; supersaw is supported but not tried yet because it is a slow AudioWorklet) plus optional parts:

| part | parameters |
|---|---|
| tone layer | amplitude ADSR; a 3-point pitch contour (start / peak / end) mapped exactly onto superdough's pitch envelope (`penv`, `panchor`, `psustain` — which may be negative — `pattack`, `pdecay`); vibrato; low-pass with resonance and envelope; FM (index, harmonicity, decay, sustain); oscillator noise mix |
| noise layer | white / pink, with its own envelope, high-pass, low-pass and filter envelope |
| click | a short high-passed white burst |
| effects | `distort`, `crush`, `room`, `delay` |
| optional | a 2-segment glide (implemented, not yet chosen by the planner) |

Deliberately excluded:
- `vowel` and formant band-pass stacks (L8).
- `coarse`, which holds every Nth sample, so it sounds different at 24 and 48 kHz (and at 44.1 kHz playback).

**Search** (`step_b.py`):
1. **Analysis.** Fast YIN, loudness and attack (same definition as the page), centroid and flatness. It picks 4 structures: the four waves if pitched; noise-led variants if not; a click if the attack is under 20 ms.
2. **Round 1.** CMA-ES for R1 renders per structure, stepped in lockstep so one batch carries every population (`RESTARTS` seeds per structure).
3. **Round 2.** The best 2 structures continue, plus an `+fx` variant of the winner, for R2 renders each.
4. **Round 3.** LM polish of the winner on the feature residual (R3 renders).
5. **Simplification.** Greedily switch off optional parts and reset leftovers (effects, noise layer, click, vibrato, FM, envelopes, resonance, long release) while the loss stays within +3%.
6. **Final check.** The patch is rendered at 48 kHz on real superdough, resampled to 24 kHz, and scored with the same features.

Takes that end in silence get 150 ms of padding, so release tails are scored.

**Runs** (10 spike sounds; laptop = 4 pages; pod = Runpod `cpu3c`, 32 vCPU, 24 pages; total pod cost $0.24):

| run | config | mean loss (48 kHz render) | median | wall per sound |
|---|---|---|---|---|
| pod seed 0 / 1 / 2 | v1 (no lockstep, no simplification), R1/R2/R3 = 160/640/480 per search, 1 restart | 1.208 / 1.238 / 1.159 | 0.92 / 1.23 / 0.94 | 7 s |
| best of those 3 seeds | — | 0.992 | | |
| pod 3× budget | v1, 480/1920/1440 | 1.065 | 1.08 | 19 s |
| pod final (`b2_r2`) | v2: lockstep, 2 restarts per structure, simplification, tail padding | 1.078 | 1.04 | 10 s (3,600 renders) |
| pod final 2× (`b2_r2x2`) | v2, 320/1280/960 | 1.240 | 1.12 | 17 s |
| laptop | v1, 1 restart | 1.132 | | 20 s (2,900 renders) |

Scaling of the feature-loss loop on the pod (`bench/bench_feat.py`, candidates/s at 8/16/24/32 pages):

| template | 1 s sung note | 0.43 s kick |
|---|---|---|
| plain | 696 / 1115 / 1196 / 1151 | 1185 / 1603 / 1636 / 1591 |
| with `distort` / `crush` (worklets) | 229 / 351 / 382 / 424 | 288 / 446 / 469 / 541 |

What it shows:
1. **The search is multimodal; restarts beat budget.**
   - Across 3 seeds the per-sound standard deviation of the final loss is 0.18 (mean ≈ 1.2).
   - Taking the best of 3 seeds gives 0.99. Tripling one search's budget gives only 1.07.
   - Doubling the budget of the final pipeline made 6/10 sounds *worse* through different structure choices and local minima.
   - The simplification pass sometimes *lowered* the loss (switching a part off is a jump CMA-ES doesn't make), which is another sign of local minima.
   - **Next:** multi-start from analysis, more restarts per structure, and "switch-off" moves inside the search rather than only at the end.
2. **LM matters with the feature loss.** The polish cut the loss by 32% on average (it was 1–4% with the Step A spectral loss). Its residual is smooth in the envelope, contour and centroid terms.
3. **Simplification is almost free.** It removes 1–12 optional parts per sound for ≤ +3% loss, so the code shrinks to the parts that matter (e.g. the kick became a single sawtooth with a pitch envelope and a filter envelope).
4. **24 vs 48 kHz is not fully solved.** For some patches the 48 kHz render scores clearly worse than the 24 kHz search predicted, e.g. open hi-hat 1.97 → 2.77 and vocadito_4 0.33 → 0.52. The likely causes, all harmless at 48 kHz but different at 24 kHz:
   - FM sidebands and `distort`/`crush` harmonics alias differently;
   - low-pass cutoffs set above the 12 kHz Nyquist are clamped.

   **Next:** run the LM polish and the simplification on 48 kHz renders (decimated in the page to the same 24 kHz features), keeping 24 kHz for the broad rounds.
5. **Not yet within the speed goal for Step B.**
   - **Pod:** mean best loss after 2 s 1.92, after 5 s 1.67, after 10 s 1.14 (final 0.98 at 24 kHz).
   - **Laptop:** ~20 s per sound.
   - Feature scoring is ~2× the cost of the spectral loss per candidate (the JS YIN), and worklet effects cost 3× in rendering.
   - **Next:**
     - show the best round-1 patch as the first draft;
     - only try worklet effects when analysis or a text hint (L15) asks for them;
     - prune structures with better analysis;
     - start the LM earlier.
6. **The loss weights are guesses until the listening test.** Pitch contour and loudness behave well. Brightness and noisiness can be "explained" by distortion or crush, which the simplification pass removes only when cheap. `listen.html` (below) is the first calibration point.

Results: `/mnt/data/Auralize/renders/pod1/` (all pod runs), `/mnt/data/Auralize/renders/step_b_final/` (best of the two final runs per sound, chosen by the 48 kHz check, with `listen.html`), and `spikes/render-poc/results/step_b_*.json`.

### 5.9 Listening round 1 (owner, 2026-10-05) and the fixes it led to
**Ratings** ("Could the voice be imitating this synth?" 1–5, on the preview page, i.e. the laptop
Step B run before simplification; raw JSON in `spikes/render-poc/results/listen_round1_preview.json`):
- **5:** closed hat, kick, vocadito_4.
- **4:** snare, vocadito_2, vocadito_37, vocadito_39.
- **2:** open hat, hum 0143.
- **1:** hum 0195.
- **New fit vs the session-2 literal fit:** new preferred 7 times, old once (vocadito_2), "same" once.

What the comments said, and what was changed (`synthtpl.py`, `step_b.py`, `score.mjs`):

| comment | cause | fix |
|---|---|---|
| "voice was two discrete clear notes, fit had significant vibrato and legato slide" (both hums) | one-event templates can't play two notes, so the search faked the step with vibrato and slides | **note segmentation**: stable pitch plateaus (±0.6 st for ≥ 80 ms) become separate notes when they differ by ≥ 1 st and the change takes < 120 ms (a step, not a glide), or when the voice re-articulates (unvoiced gap > 50 ms or a > 9 dB loudness dip). The tone layer then plays `note("69.08@0.32 72.25@0.6 ~@0.075")` with one shared patch; a single-event structure still competes in case the split is wrong |
| "new seems to consistently read voices as wavering far more than they do" (vocadito_2) | vibrato was initialised from the std of detrended f0, which is mostly jitter; octave errors in the analysis's own YIN inflated it further | vibrato only when a 3.5–9 Hz peak clearly dominates the contour spectrum (> 4× median) and is > 0.12 st deep; depth capped at 1.2× the measured value (0.1 st if none), rate at ±1.5 Hz of the measured rate; octave fix in the analysis too; a 3-frame median on both f0 tracks so jitter isn't a target |
| "static sound because the clip cuts off … read as a high pitch spike at the end" (vocadito_37) | test excerpts end mid-note; the cut is a click with a garbage pitch | 20 ms fade-out when a take doesn't end in silence; pitch ignored in the last 30 ms of both tracks |
| "would want the fit to bend a bit more like her 'ehwhyyy'" (vocadito_39) | the simplification pass can drop a pitch envelope worth < 3% of the loss | `no pitch env` is protected when the take bends ≥ 0.7 st inside a note; `no vibrato` is protected when vibrato was detected |

Plus the **48 kHz final stage** from §5.8 point 4: the LM polish and the simplification now score 48 kHz renders (the playback rate, pages initialised at 48 kHz), decimated in the page by a 63-tap low-pass to the 24 kHz features. The broad rounds stay at 24 kHz.

**Ratings of the final round-1 page** (pod v2, best of 2 runs; `results/listen_round1_final.json`):
- **5:** closed hat, kick, snare, vocadito_2, vocadito_37, vocadito_4.
- **4:** open hat, vocadito_39.
- **3:** hum 0143.
- **2:** hum 0195.
- **Mean 4.3**, against 3.6 on the preview page.
- New preferred over session 2 on 8/10; the rest "same".

Remaining comments:
- the hums still slide instead of stepping;
- "she is doing 'da da' so the sting on each synth note should be more";
- vocadito_37 "sounds more like 'oh/ooh' than the audio's bright 'ee'";
- vocadito_39 "voice 'eh-whyy', fit just 'whyyy'".

**v3/v4 changes** (`results/step_b_local_v3.json`, `_v4.json`):
- **v3** = the table above.
- **v3 → v4, from the second set of comments:**
  - **No single-event fallback once clear notes are found.** In v3 the fallback won hum 0143 on the loss: a slide costs the pitch term very little but sounds wrong.
  - **Re-triggered layers.** In multi-note takes the click and noise layers fire on every note (`s("white@0.32 white@0.6 ~@0.075")`), giving each "da" its own onset; multi-note takes always get a click option.
  - **Absolute brightness:** dead zone ±0.5 → ±0.3 octave, weight 0.5 → 0.8.
- **v4 result:** both hums now play discrete notes, e.g. `note("67.25@0.58 63.76@0.28 ~@0.14")`. The listening page compares v4 against the version rated above.
- **Costs and caveats:**
  - Laptop wall time with 2 restarts, the 48 kHz final stage and per-note layers is 14–117 s per sound, which is too slow; speed work is listed in §5.8 point 5.
  - Some drum losses came out worse than the rated v2 versions: run-to-run variance and the stricter brightness term.
  - vocadito_37 reaches "ee" brightness with `distort(2)` on a triangle, which may sound harsh. A brighter wave would be the more natural fix, and it's a listening question.

### 5.10 Listening round 2 (v4) and the 3-option design [M]
**Ratings on the v4 page** (`results/listen_round2_v4.json`, compared with the version rated in round 1):
- **Scores:** 5 for vocadito_2, vocadito_37 ("improvement on the ee noise!") and vocadito_4; 4 for both hats, the snare and hum 0143; 3 for the kick, hum 0195 and vocadito_39. **Mean 4.0.**
- **v4 preferred:** 6 times; the previous version 2 times; "same" once.

| comment | cause | fix (v5) |
|---|---|---|
| kick: "voice was going for more thud … the m in 'bumm'. The old one captured this better; this one is a bit piercing" | brightness was averaged with *power* weights, so the loud plosive "b" burst outweighed the long "mm" | frames weighted by perceived loudness (power^0.3); on pitched frames absolute brightness is measured *relative to the note* (octaves of centroid above f0) |
| hum 0143: "click at the start too forced … fine to have it just be the natural note" | multi-note takes were always given a click layer | no forced click (only when the attack is sharp and the take is not multi-note) |
| hum 0195: "the repeated note twice at the same pitch wasn't picked up … the synth played through them" | plateaus on the same pitch were merged; the dip check only looked inside the short gap between plateaus | plateaus are split at deep loudness dips (> 12 dB below both sides); the dip check spans mid-plateau to mid-plateau; quiet gaps between notes become rests (`~@…`). Result: `67.3, 67.1, 63.8` with rests at 0.27–0.32 s and 0.57–0.63 s |
| vocadito_39: "too 'synthy', not smooth like the last one" | a different local optimum (triangle + FM + distortion instead of a filtered square) | addressed by the 3-option design below |

**3 options per take, and learning from picks** (owner's design note: when a fit isn't clearly right, run restarts or variants and let the user choose; the choice should tune the fitter):
- `step_b.py`, `NOPT=3`:
  - after the rounds, every structure's and restart's best patch is in a pool;
  - if the best loss is above `POOR` (1.0), 4 extra restarts run around the two best structures first;
  - option 1 is the best patch; options 2 and 3 are the most *different* patches within +25% of the best loss, by greedy farthest-point on a sound-character descriptor (wave, brightness, grit = distortion/crush/FM, noise level, attack, tonal vs noise-led);
  - each option gets its own 48 kHz LM polish and simplification;
  - options are re-ranked by final loss, so option 1 stays the default.
- `make_pick.py`: a blind page with options A/B/C shuffled per take, "closest to what the voice was imitating" (or none), a 1–5 rating and a note. The export includes the option tags.
- `prefs.py`: each pick is "chosen beats the other two". Two models are learned with Bradley–Terry and L2 priors:
  - the feature-loss weights, pulled towards the defaults;
  - a style vector over the descriptors, pulled towards 0.

  The check is leave-one-out: train on all picks but one and predict the held-out pick, against "lowest loss wins" (option 1) and chance (1/3). In the app the learned weights would go into `featW`, and the style vector would bias which structures and options are tried first. The next step is conditioning on the take's own character (pitched/percussive/bright), so "this kind of noise" maps to "the sound this user means".

### 5.11 Per-user calibration, real takes, 1–8-bar lines, speed (session 3, later) [M]
**Calibration profile (L16)** (`calib.py` → `recordings/<session>/profile.json`; owner's copy in `spikes/render-poc/profiles/`). Every number comes from the same in-page feature code as the loss.

| measure | from | owner (2026-10-05) |
|---|---|---|
| brightness scale: **upper-band energy ratio** (1.5–6 kHz vs 0.09–10 kHz, "alpha") | ooh / ahh / eee | −26.7 / −20.6 / −14.7 dB. The power centroid ordered ee < ah (the strong low F1 of "ee"), so it was replaced for this purpose |
| noisiness scale: median log flatness | mmm / hhhh | −6.3 / −2.9 |
| comfortable pitch, range | vowels, siren | MIDI 44.2, 40.2–63.9 (E2–D#4) |
| wobble baseline | steady "aah" | jitter 12.5 cents, no vibrato, drift −0.05 st/s |
| timing offset | ta/ma against the click | **+230 ms** (mostly Bluetooth headphone latency; spread 26 ms) |
| attack scale | ta / ma | 75 / 102 ms |

**Optional profile mapping in the loss** (`setTarget(..., {profile})`):
- **Absolute brightness:** compared against a synth target, −40 + 28·p dB, where p is the take's position on the user's ooh → eee scale. Measured synth range: dark saw / triangle ≈ −40 dB, open saw ≈ −12 dB.
- **Noisiness:** frame flatness is mapped from the user's mmm → hhhh scale to synth flatness −8 → −1, compared with a ±1.5 dead zone.
- **No profile:** the loss is unchanged. One user's profile is never wired in (owner).

**Real takes and lines** (`replicate_lines.py`):
- **Trim:** remove the 1-bar count-in using the click times plus the device latency (applied in both conditions, because latency is the device's, not the voice's).
- **Onset-first notes:** a loudness rise of > 12 dB starts a note; pitch steps start one too; same-pitch neighbours without a > 9 dB dip are merged; notes < 120 ms are folded into the previous one; pitch is pYIN over the middle 60% of each note; unvoiced notes borrow a neighbour's pitch.
- **Grid:** the phase is aligned to the take's onsets (±80 ms), then snapped to 16ths.
- **Bar-based code:** 1 cycle = 1 bar, `setcps(bpm/60/4)`, `note("<[...] [...]>")`.
- **Fit:** on a ≤ 1.5 s excerpt around a typical note (with that excerpt's notes), then the whole line is rendered once at 48 kHz per option.

**Transcription check on the 50-clip HumTrans benchmark** (`spikes/notes-bench/eval_lines_seg.py`, same shifted protocol as session 2):

| variant | onset F | onset+pitch F (octave-invariant) | notes found / real |
|---|---|---|---|
| first version (YIN, rise 9 dB, no merging) | 0.657 | 0.48 | 1.83 |
| + same-pitch merging, rise 12 dB | 0.797 | 0.614 | 1.20 |
| + mid-note pitch, fold < 120 ms | 0.808 | 0.631 | 1.13 |
| + pYIN (default now) | **0.815** | **0.648** | 1.11 |
| session-2 pYIN + note HMM, for reference | 0.825 | 0.685 | 0.96 |

**Speed** (owner: "will 2-bar takes always take long?"; no, the cost is the search, not the take length):
- 3 template shapes picked by brightness instead of 4–5;
- the effects round only on request (worklet effects render ~3× slower);
- full 48 kHz LM polish only for option 1.

imit_02 (2 bars): **27 s for all 3 options, first draft after 7 s** (was ~100 s). Across all 7 takes: first drafts 2.5–15 s, totals 19–98 s on 4 laptop pages.

Runs: `/mnt/data/Auralize/renders/lines_v1/` (with and without profile; `pick.html` has 6 blind options per take plus a "notes/rhythm right?" question).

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
| JS side | — | — | No vetted JS CMA-ES was checked. A ~150-line standard implementation (as in our pilot) is easy; otherwise run Python as a sidecar. Open: check npm options. |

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

---

## 8. Evaluation and datasets
_Session 2. Session 1's draft of §8–11 was lost when the session ended; this is rewritten from §2–7 and the §5.6 spike._

### 8.1 Objective metrics (computed automatically on every fit)
- **Multi-resolution STFT loss** (the search loss) and **log-mel L1 in dB** (a less tuned check).
- **Descriptor trajectories:** f0 error in cents (voiced frames), loudness-envelope correlation, spectral centroid and flatness trajectories.
- **Embedding distance** (EfficientAT mn04 or CED-tiny; ~1–3 ms per clip, track 7), as a perceptual proxy and re-ranking term.
- **Code cost:** number of layers, parameters and characters; the Pareto front of loss vs code size is the real output (§6).
- **Render time per fit** and renders to reach 90% of the final improvement.

### 8.2 Listening tests (the deciding evidence)
- **MUSHRA-style** with webMUSHRA or BeaqleJS (§7.4): hidden reference = the take; anchors = a 1-layer fit and a low-passed take; conditions = fits at different code budgets and loss variants. 10–15 listeners are enough to rank conditions.
- **"Which is closer?" pairwise test** between two candidate fits, which also produces data to tune the loss weights.
- **Identification test:** can listeners tell which vocal sound a fit was made from, among 5 of the same type?

### 8.3 Datasets for Replicate evaluation
| Set | Content | Licence | Use |
|---|---|---|---|
| Owner's own test set (PROTOTYPE.md protocol) | whooshes, hums, buzzes, vowels, clicks, beatbox hits on the target mic | own | **primary** |
| vocadito | sustained sung notes | CC BY 4.0 | sung tones |
| AVP | isolated beatbox hits | CC BY 4.0 | percussive noises |
| VocalSketch / VocalImitationSet | imitations of everyday and synth sounds | CC BY 4.0 (VIS reference sounds keep their per-file Freesound licences; track 3) | the closest public match to "make a whoosh" |
| HumTrans | hums | CC BY-NC 4.0 | evaluation only |
| Nonspeech7k, VIVAE, ESC-50-Voice, HUME-VB | non-speech vocalisations | restricted (§7.5) | evaluation only, if at all |

## 9. Recommendation and first prototype
1. **Keep analysis-by-synthesis on the real renderer** (headless Chromium in the prototype; a hidden Electron window in the app). Measured: ~130 renders/s on 8 pages for this template, deterministic, ~6 s for 250 renders.
2. **Make the template richer before making the search smarter** (§5.6 point 4):
   - a discrete outer loop over the source type of each layer: `sine`/`triangle`/`sawtooth`/`square` with optional `noise` mix, and white/pink noise for breath;
   - a **transient layer** (short noise burst with its own band-pass and decay) for consonant attacks and beatbox hits;
   - **time segments** (attack / body / release, or 2–4 segments for glides), each a separate `stack` slice, or band-pass envelopes (`bpenv`) for formant glides;
   - `vowel` only as a cheap option for "vowel-like" targets; literal formants use explicit `bandf`/`bandq` layers.
3. **Initialise from DSP analysis and hold pitch out of the search** (§5.6 points 3 and 5).
4. **Loss:** the multi-resolution STFT loss plus f0-cents, loudness-envelope and an embedding term for the final re-rank; weights tuned with pairwise listening data.
5. **Readable output:** a final simplification pass that quantises values (2–3 significant digits), removes layers whose gain is < −30 dB, and picks the shortest program within ε of the best loss.
6. **Port the loss to the renderer side** (JS or WASM in the page, or OfflineAudioContext + AnalyserNode-free FFT in a worker) to remove the Python bottleneck and the PCM transfer.
7. **Phase 2:** an amortised network (trained on renders, on Runpod) to propose initial patches, and/or a retrieval index of pre-rendered patches; LLMs only for structure proposals and refactoring, always gated by re-rendering (§2.4).

**Prototype success / kill criteria** are in [PROTOTYPE.md](../PROTOTYPE.md).

## 10. Open questions
- How much fidelity do listeners need before a Replicate result feels "like my sound"? (MUSHRA in §8.2 answers it.)
- Is superdough expressive enough, or does Auralize need its own registered synth voice (e.g. a formant/glottal oscillator in an AudioWorklet), which would make the code less portable to plain strudel.cc?
- Can the loss run fast enough inside the page to make ~2,000 renders take < 5 s?
- Does fitting at a fixed pitch generalise when the patch is played at other pitches (re-pitchability test: fit at the take's pitch, then render ±1 octave and judge)?
- Glides and diphthongs: segments vs `bpenv` vs pitch envelopes; which is most readable?

## 11. References
All references are given inline at first mention in §2–7 (author, year, venue, and DOI or arXiv ID where known), with evidence tags. Session-2 additions: none beyond the measurements in §5.6.
