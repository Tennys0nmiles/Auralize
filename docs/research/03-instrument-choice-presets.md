# Topic 03: Choosing the preset instrument for a voiced phrase, and preset sources (free libraries, Strudel built-ins, user packs)

Auralize research, compiled 2026-10-05.

- **Authors.** A parent research agent wrote the label space, mapping, evaluation design and synthesis. Three parallel sub-agents contributed Part A1–A2 (human studies and computational approaches), Part B5/B7 (Strudel's built-in sources and user-pack formats) and Part B6 (free libraries).
- **Scope.** Perform mode only: picking which preset should play the notes a user hummed, whistled, sang or beatboxed, and which preset sources are legally and technically usable.

**How to read this document**
- **Evidence tags**, unified across parts:
  - **[V]** verified at the primary source in this session
  - **[S]** secondary source only (abstract, metadata, port README)
  - **[O]/[C]** own analysis of released data or code; scripts were run this session
  - **[I]** inferred from code that was read but not executed
  - **[R]** recalled, not verified
  - **[U]** tried and could not verify
  - **[P]** design proposal
- **Citations.** Each part keeps its own numbered reference list:

  | Prefix | Covers |
  |---|---|
  | **[A#]** | Part A1–A2 |
  | **[B#]** | Parts B5 and B7 |
  | **[C#]** | Part B6 |
  | **[D#]** | Parts A3–A4 and the summary |

  All lists are at the end.
- **Search budget.** The shared WebSearch budget for this session (200 calls) ran out midway. Later checks used direct fetches of official pages, licence files and APIs: arXiv, OpenAlex, Crossref, Zenodo, Hugging Face, GitHub core, Codeberg, npm and archive.org. Anything those could not reach is marked [U] or [R].
- **Local artefacts** (downloads and working copies) are in `/mnt/data/Auralize/ext/03-presets/`. They include the VocalSketch and VocalImitationSet metadata CSVs, SF2 INFO-chunk dumps, a sparse clone of Strudel's `packages/` at `0a6d61e14a`, and EULA PDFs. Working tables are in the scratchpad folder `research/03-parts/`.
- **Session 2 (2026-10-05) note.** This file is unchanged from session 1 apart from scratchpad paths, which now point to the SSD backup `/mnt/data/Auralize/ext/prev-scratchpad/`. The open measurement TODOs are listed under "Status, TODOs and leads". One is now answered by track 5: rendering a candidate preset for a ~1 s phrase costs ~5–15 ms in-page on one Chromium page, and 8 pages render ~190 short candidates per second, so ranking ~128 GM presets for a 2 s phrase takes well under 2 s once the sample files are cached locally ([05 §4.4](05-strudel-audit.md)) [M/D].
- **No compute was launched.** No Runpod pods were started and nothing under `~/projects/Auralize` was modified.

## Contents

- **0. Executive summary**
- **Part A: the decision problem**
  - A1. Human studies: how people vocally imitate instruments; which cues carry identity
  - A2. Computational approaches, with accuracies; reusable assets; implications
  - A3. Proposed label space and mapping to concrete presets
  - A4. Evaluation design and datasets
- **Part B: preset sources**
  - B5. Strudel's built-in sound sources: provenance, licences, sampler semantics, full `gm_*` table
  - B6. Free, redistributable multisampled libraries: licence audit, coverage, shortlist, avoid list
  - B7. User-pack formats, native loading, conversion tools
- **C. Recommendations, trade-offs and failure cases**
- **D. Open questions**
- **References** (A, B, C, D)

---

## 0. Executive summary

### 0.1 Key findings

1. **Hearing which instrument someone is imitating is hard, even for people.**
   - **What VocalSketch measured:** listeners picked one of 10 options for each imitation of one of 40 acoustic instruments (chance 10%). They got it right 45% of the time when the imitator had heard the instrument, and 35% when the imitator only saw its name. The name-only case is the Perform-mode situation [A1].
   - **Family level is better:**
     - re-analysing the released trials, the right family was chosen 51–59% of the time, against about 14–21% chance [A2][D1];
     - sustained families blur together: wind is heard as brass 22–28% of the time;
     - piano (0.14) and guitar (0.19) are nearly unrecognisable [A §1.2].
   - **Implication:** commit automatically only at role or family level, show a top-3 that spans families, and let context and the user's history decide piano, guitar and similar cases.
2. **Some cues survive imitation; others are lost.**
   - Reproduced well:
     - pitch and tempo, in absolute terms [A10];
     - brightness, but only relative to the imitator's own voice [A10].
   - Partly lost:
     - onsets collapse to about two classes, abrupt or gradual [A10];
     - sung pitch drifts toward each person's habitual pitch, while whistling is more precise [A28]. Register must therefore be judged relative to the user's range, and output octaves set by role.
   - Strongest identity cue:
     - the articulatory **source type** (phonation, lip/tongue buzz, turbulence, whistle, clicks) is detectable from audio at 89–97% [A17];
     - it is probably the strongest family cue (buzz → brass, breath → flute, whistle → flute or sine lead, clicks → percussion or plucks) [A §1.6, inference].
   - Syllables:
     - they mostly encode articulation (legato vs detached) [A26];
     - some encode effects: "wah-wah" is a formant sweep, not an instrument [D2].
3. **Machines reach roughly human level only coarsely.**
   - Within VocalSketch's acoustic-instrument category (20 candidates), MRR (mean reciprocal rank: 1.0 means always first, 0.5 means second on average):

     | Method | MRR (20 candidates) |
     |---|---|
     | TL-IMINET | 0.462 |
     | Off-the-shelf AudioSet (VGGish) features | 0.459 |
     | VGGish + one round of user imitation feedback | 0.545 |

     A 20-way classifier reached 35.5% top-1 [A31][A33].
   - Contrastive dual MobileNet (JKU 2024): MRR 0.631 on coarse VimSketch [A34].
   - QVIM 2025 challenge:
     - eval MRR was only 0.21–0.36, after dev-set overfitting [A35];
     - its data has no instruments.
   - **CLAP:** no published zero-shot evaluation on imitations exists [A §2.3]. It is cheap to test on CPU: q8 ONNX audio encoder, 34 MB, about 63 ms per 10 s [A56][A68].
4. **Context and personalisation are strong, cheap priors.**
   - Pitch-range "zones" alone assign instruments at 57% vs a 42.5% majority baseline [A50].
   - Track-role prediction (bass, pad, melody, …) reaches 84–87% [A48]. Its ComMU data is non-commercial.
   - User-specific vocal-percussion classifiers reach 0.83–0.90 vs 0.725 for a one-size model [A44].
   - One extra user imitation as feedback adds about 0.05–0.10 MRR [A33].
5. **No public dataset has people voicing melodies for an intended instrument.**
   - The public imitation sets are of single notes or gestures, and imitators were told to avoid onomatopoeia [A1].
   - Auralize needs its own prompted corpus, E1 (A4.3).
6. **Strudel's General MIDI defaults are a licence hazard.**
   - With `n` unspecified, `gm_*` plays a JCLive preset for 66 of 125 names. JCLive's embedded licence forbids commercial use and says it contains E-mu data [B §5.3.3].
   - Other source banks:
     - Aspirin (37 defaults) and Chaos claim "Public Domain" with undocumented origin;
     - Soul Ahhs (E-mu), LesPaul (Sonic Network), SBAWE32, Stratocaster and a CDxtract-built "Acoustic Guitar" bank are also referenced.
   - Clean options:
     - FluidR3_GM (MIT) and GeneralUser GS (permissive) variants exist for 122 of 125 names;
     - `gm_fretless_bass`, `gm_bagpipe` and `gm_tinkle_bell` have no clean variant.
   - Two variant names are typos that return 404 [B17][D4].
   - **Fix:** always emit an explicit `.n(k)` that selects FluidR3 or GeneralUser, or self-host a vetted map (about 83 MB) via `setSoundfontUrl()`. Self-hosting also avoids the loader `eval`-ing remote preset JavaScript [B16].
7. **Other Strudel defaults:**
   - **Clean:** VCSL (CC0), the Salamander piano (CC BY 3.0, only the v8 velocity layer), uzu-drumkit (Unlicense) and the AKWF wavetables (CC0).
   - **Share-alike:** mridangam (CC BY-SA).
   - **Unknown, so do not bundle:** tidal-drum-machines, Dirt-Samples and `wt_digital` [B §5.2].
8. **Free libraries split cleanly into tiers [C §0, §4].**
   - **Tier A, CC0, host freely:** VSCO-2 CE, VCSL and VCSL Keys, Karoryfer's free libraries (except Marie Ork), most FreePats instruments, Virtuosity Drums, Upright Piano KW, Sonic Pi samples.
   - **Tier B, CC BY, host with credits:** Salamander Grand V3 (16 layers), DrumGizmo kits, TinySOL, Good-sounds and others.
   - **Tier C, full-GM fallback:** MuseScore_General v0.2 (shipped by MuseScore 4 as "MS Basic", MIT), FluidR3/FluidR3Mono (MIT), GeneralUser GS v2.0.3 (permissive, with a provenance caveat).
   - **Tier D, copyleft packs:** Salamander Drumkit and AVL (CC BY-SA), the FreePats GM set (GPLv3+ with exception).
   - **Never host:**
     - **orchestral sets:** Sonatina Symphonic Orchestra (Sampling Plus 1.0, retired; verbatim sharing only non-commercially), Virtual Playing Orchestra, Philharmonia ("must not be … made available 'as is'");
     - **other sample sites and soundfonts:** Pianobook, Arachno, Timbres of Heaven, FatBoy, Musyng Kite;
     - **restricted single instruments and data:** jRhodes3 (non-commercial; its BY-SA grant names "Strudel software" only), Maestro Concert Grand, OrchideaSOL audio.
   - **Remaining gaps with no CC0 or CC BY multisample:** choir aahs/oohs, celesta, music box, clavinet, slap bass, muted trumpet, English horn, pan flute/shakuhachi, shamisen/koto, and drum machines. Fill them from the MIT GM banks or superdough synth patches.
9. **Formats and loading.**
   - **What Strudel loads natively:**
     - `samples()` maps as an object, a `strudel.json` URL, `github:`, `local:`, `shabda:`, or the desktop app's `~/music`;
     - REPL folder import, as unpitched lists;
     - webaudiofont presets;
     - an experimental SF2 player (`loadSoundfont`) that bypasses the effects chain.
   - **Not loaded at all:** SFZ, DecentSampler and Kontakt. Kontakt is also proprietary and its commercial libraries are encrypted.
   - **Factory content:** the Ableton, Apple, Image-Line (FL Studio) and NI EULAs forbid repackaging it as sample libraries [B §7.2].
   - **Sampler limits:** nearest key wins and is repitched; velocity is gain only; loop points are per pattern; no release samples [B §5.4].
   - **Best converters to build on:**
     - spessasynth_core (Apache-2.0, pure JS): SF2/SF3/DLS;
     - @sfz-tools/core (CC0): SFZ;
     - DecentSampler: a plain XML parse;
     - ConvertWithMoss (LGPL-3.0, Java CLI) for the long tail.
   - **No existing tool emits pitched `strudel.json`,** so Auralize must write that step [B §7.3].

### 0.2 Recommended approach, in one screen [P]

1. **Route.** A small AudioSet tagger labels each take as hum, whistle, beatbox or sung syllables. CED-tiny ONNX (Apache-2.0 weights) takes about 25 ms per 10 s [A58][A68]. Beatbox goes to the drum pipeline, with per-user calibration.
2. **Extract interpretable cues per note and phrase:**
   - source type;
   - onset class;
   - duration and decay;
   - relative brightness;
   - register percentile within the user's range;
   - glide and vibrato;
   - syllable class, from a small phoneme/syllable recogniser.
3. **Score candidates.** Candidates are built-ins plus installed and hosted packs, all tagged by role, family, range, style and licence. Fuse four terms in a log-linear ranker (A3.8):
   - descriptor rules;
   - **render-and-compare**: render the transcribed notes with each candidate preset offline using Strudel's `renderPatternAudio`, then compare each render with the take in an imitation↔sound embedding space;
   - optional zero-shot CLAP;
   - role/context and per-user priors.
4. **Show a family-diverse top-3** with audio previews and cue chips. Auto-commit only when calibrated confidence is high. Learn from accepts and swaps through per-user biases or a Dirichlet/kNN memory.
5. **Emit licence-safe code.** Write explicit `n` (or an Auralize-owned alias map) and explicit octave placement in `note()`, and pin preset file names rather than indices.
6. **Evaluate in order:**
   - **E0:** existing data, same trials as the VocalSketch humans;
   - **E1:** a prompted melodic-imitation corpus, CC BY;
   - **E2:** plausibility ratings;
   - **E3:** human ceiling;
   - **E4:** in-app metrics (A4).

### 0.3 Reusable assets at a glance (licence as stated by source)

| Asset | Licence | Ship? | Notes |
|---|---|---|---|
| CED tiny/mini (AudioSet tagger) [A58] | HF weights Apache-2.0; code GPL-3.0 | Yes | ONNX on HF; ~25–30 ms per 10 s on target CPU [A68] |
| EfficientAT MobileNets [A59] | MIT | Yes | mn10_as 19.7 MB; ONNX export expected [R] |
| LAION-CLAP + Xenova ONNX [A55][A56] | code CC0-1.0; weights Apache-2.0 | Yes | 34 MB q8 audio encoder, ~63 ms per 10 s |
| PANNs [A60] | code MIT; weights CC BY 4.0 | Yes (attribution) | Cnn14 327 MB |
| MS-CLAP [A57] | code MIT; weights MS-PL (HF) vs CC-BY-3.0-US (Zenodo) | Caution | licence inconsistent |
| Greif et al. QBV checkpoints; QVIM baseline [A34][A35] | **no licence file** | No (research with permission) | Best public QBV encoders |
| arranger (automatic instrumentation) [A50] | MIT | Yes | context/zone prior |
| VocalSketch / VIS / VimSketch / FG-VIS [A2][A4][A5][A6] | CC BY 4.0 (VIS references keep per-file Freesound licences) | Eval / training (check refs) | |
| MR20VI (QVIM data) [A36] | CC BY-SA 4.0 | Eval | no instruments |
| AVP (vocal percussion) [A45] | CC BY 4.0 | Yes | drum branch |
| ComMU [A49] / HumTrans [D19] | CC BY-NC-SA 4.0 / CC BY-NC 4.0 | Research only | |
| Lakh MIDI [D21] / Slakh2100 [D22] | CC BY 4.0 | Priors (derived stats) | |
| Strudel `gm_*`, FluidR3 / GU variants [B §5.3] | MIT / GeneralUser licence | Yes (explicit `n` or self-hosted) | JCLive / Aspirin / Chaos / Soul Ahhs / LesPaul / SBAWE32 / Strat / AcGtr: **No** |
| VCSL [B9][C5] | CC0 | Yes | 73 pitched maps in Strudel |
| Salamander Grand V3 [B8][C13] | CC BY 3.0 | Yes (credit) | Strudel uses 1 of 16 layers |
| uzu-drumkit [B11] / AKWF [B12] | Unlicense / CC0 | Yes | |
| tidal-drum-machines, Dirt-Samples, `wt_digital` [B10][B14][B12] | none / unknown | **No (opt-in only)** | |
| VSCO-2 CE, Karoryfer, FreePats CC0, Virtuosity Drums [C §4] | CC0 | Yes | Tier A |
| MuseScore_General v0.2 = MS Basic; FluidR3(Mono) [C27][C28][C23] | MIT | Yes | full-GM fallback |
| GeneralUser GS v2.0.3 [C25] | custom permissive | Yes (provenance caveat) | |
| spessasynth_core [B36] | Apache-2.0 | Yes | SF2/SF3/DLS in pure JS |
| @sfz-tools/core [B41] | CC0 | Yes | SFZ → JSON |
| js-synthesizer + FluidSynth WASM [B37] | BSD-3 + LGPL-2.1 | Yes | SF3 via libsndfile build |
| ConvertWithMoss [B30] | LGPL-3.0 | Optional external CLI | ~65 formats; unencrypted NKI only |
| Polyphone [B39] | GPL-3.0 | Optional external CLI | SF2 ↔ SF3/SFZ |
| smplr [B44] / Tone.js Sampler [B45] | MIT / MIT | Reference implementations | |
| jsPsych [D9] / webMUSHRA [D13] / BeaqleJS [D14] / HeadphoneCheck [D15] / choix [D12] | MIT / Fraunhofer custom / GPL-3.0 / BSD-2 / MIT | Evaluation tooling | |

### 0.4 Main failure cases (details in C4)

- **Sustained instruments get confused.** Brass, reeds, flutes and bowed strings blur; human data shows wind heard as brass 22–28% of the time.
- **Piano and guitar can't be heard in imitations.** Pick them from context and defaults.
- **Hummed bass lines may not sound low.** Without range calibration, "low" is unreliable.
- **Synth sounds are the hardest category for humans and models alike.** For example, "bwaaa" could be a brass section, a saw lead or a growl bass.
- **Public datasets don't match how users imitate.** They hold "wild" imitations, while users make "tame" onomatopoeic ones, and none of them contain melodic phrases.
- **Models can learn the singer's voice instead of the instrument.** Embeddings may encode speaker identity, which is why splits must keep participants disjoint.
- **Small evaluation sets overfit,** as QVIM's dev-to-eval collapse showed.
- **Licences can leak in:**
  - if `n` is left implicit, JCLive plays by default;
  - training on references with non-commercial licences taints the model;
  - a user's imported pack can be non-redistributable, so it must be marked local-only.
- **A WebKit desktop shell may break some presets.** A `gm_synth_bass_1` variant was removed upstream because it doesn't work in Safari, which matters if Auralize uses Tauri on macOS or Linux [D4].


---

## Part A1–A2. Human studies and computational approaches

*Contributed by sub-agent A; headings renumbered and citations prefixed [A#] by the parent. Section A2.12 lists what was verified vs recalled.*

### A0. Decision-relevant takeaways (Part A1–A2)

1. **Identifying the instrument from a voice is hard for humans too.** In VocalSketch, listeners hearing an imitation of one of 40 acoustic instruments picked the right one out of 10 (9 random same-subset distractors) **45%** of the time when the imitator had heard the instrument. When the imitator only got the instrument's *name*, which is the Perform-mode situation, it was **35%**. Chance is 10% [V][A1]. Our re-analysis of the released trials gives **59% / 51%** at *family* level. Errors land in the same family about twice as often as chance (26% vs 14%) [O][A2].
2. **Some cues survive vocal imitation; others don't.** Pitch and tempo are reproduced in *absolute* terms. Brightness/sharpness is only reproduced *relative to the imitator's own voice*. Onsets are collapsed into about two categories (abrupt vs gradual) [V/S][A10]. Sung pitch is biased toward each person's habitual pitch, while whistled pitch is more precise [S][A28]. So **register needs per-user normalisation**, and **fine attack time is not a usable cue. Coarse attack class and duration/decay are.**
3. **Imitators keep only a few category-specific features** rather than mimicking the whole sound [V][A9]. Typical features are timing of elements for impulsive and repeated sounds, and voicing/F0 for stationary sounds. Articulatory "source types" are robustly detectable from audio:
   - phonation: 96.8% cross-validated accuracy [S][A17]
   - supraglottal myoelastic vibration (lip/tongue buzz): 90.8%
   - turbulence: 89.0%
   - Helgason's taxonomy adds whistled and percussive sources [S][A18].

   These map naturally onto instrument families (§1.6).
4. **Machines are roughly at human level on the instrument subset, coarsely.** Retrieval within VocalSketch's acoustic-instrument category among 20 candidates:
   - TL-IMINET MRR 0.462
   - AudioSet VGGish features with no imitation training 0.459, rising to **0.545** after one extra positive and one negative imitation from the user [V][A33]
   - a 20-way SVM classifier 35.5% top-1 (chance 5%) [V][A31]

   The 2024 JKU dual encoder (AudioSet-pretrained MobileNetV3 plus contrastive fine-tuning) reaches MRR 0.631 on coarse VimSketch retrieval [V][A34]. In the 2025 QVIM challenge, the eval-set MRR of all entries was 0.21–0.36, and dev-set leaders overfitted badly [V][A35].
5. **Zero-shot CLAP for "a person imitating a trumpet" has no published evaluation that I could find.** LAION-CLAP weights are Apache-2.0 and already exist as ONNX for transformers.js. The quantised audio encoder is 34 MB and runs about 63 ms per 10 s window on the target laptop [V][A55,A56,A68], so it is cheap to test. A ready-made apples-to-apples protocol exists: VocalSketch ships every human trial's distractor IDs (§2.7).
6. **Context is a strong, cheap prior.**
   - Track-role prediction (main melody / sub melody / pad / riff / accompaniment / bass) reaches 87% from MIDI and 84% from audio on ComMU [S][A48].
   - Assigning instruments to notes from pitch range alone ("zones") gets 57% on 5-instrument pop vs 42.5% majority; an LSTM using context gets 74–77% [V][A50].
7. **Personalisation consistently helps.**
   - User-based vocal-percussion classifiers reach 0.83–0.90 accuracy vs 0.725 for a user-agnostic HMM [V][A44].
   - Imitation feedback adds +0.05–0.10 MRR [V][A33].
   - SynthAssist-style relevance feedback re-weights features [V][A41].

   Top-3 suggestions with learned preferences are well supported.
8. **Dataset/use-case mismatch to watch for.** VocalSketch told imitators to **avoid conventional onomatopoeia** ("meow") [V][A1], and VocalImitationSet reused that protocol [V][A3]. Auralize users will often use "tame" onomatopoeia ("ting ting", "doo", "wah-wah"). Public data under-represents this, so syllable/phoneme cues must come from elsewhere (phoneme recognisers, per-user calibration).
9. **Piano and guitar are among the least recognisable imitations** (10-way: 0.14 and 0.19 when the imitator heard the sound) [O]. Yet they are among the most common presets. For them, rely on priors, context and user choice, not acoustic matching.

---
### A1. Human studies: how people vocally imitate instruments and which cues carry identity

#### A1.1 General findings on vocal imitation (non-instrument referents)

| Study | Design | Key result | Tag |
|---|---|---|---|
| Lemaitre & Rocchesso 2014, JASA 135:862–873 [A8] | Mechanical and synthesized sounds ranging from identifiable to unidentifiable. Imitations and verbalisations were used as cues in a **9-alternative forced choice** (9AFC) | Verbal descriptions work only when the source is identifiable. **Imitation accuracy does not depend on identifiability** and was "as high as with the best verbalizations". VocalSketch's summary: imitations were "no more effective than descriptive language when the sound source is identifiable by name" but "much more effective" otherwise [A1] | S (abstract via HAL) + V (summary in [A1]) |
| Lemaitre, Dessein, Susini, Aura 2011, Ecol. Psych. 23(4) [A12] | Free categorisation of imitations of 12 kitchen sounds | Listeners categorised imitations like the referents (as summarised in [A1] and [A9]) | V (as cited in [A1]) |
| Lemaitre, Houix, Voisin, Misdariis, Susini 2016, PLoS ONE 11(12):e0168167 [A9] | 32 referents (products and mechanical interactions). 10 lay imitators. Yes/no category task against same-morphology distractors (d′) | The best imitations matched the auditory sketches, and sometimes the referents. Examples: an impulsive "switch" imitation reached d′=1.9 (88%) and a stationary interaction d′=2.4 (95%). Complex profiles did poorly. Acoustic distance did not predict success. "Instead of trying to reproduce the referent sound as accurately as vocally possible, vocal imitations focus on a few important features, which depend on each particular sound category." **No single imitator was best at everything** | V (PDF read) |
| Lemaitre, Jabbari, Misdariis, Houix, Susini 2016, JASA 139(1):290–300 [A10] | Pure tones and narrowband noises crossing pitch, tempo, sharpness and onset. 2 expert + 2 lay imitators | 1) Pitch and tempo reproduced in **absolute** value. 2) Sharpness **transposed into the imitator's register**: matched either to one formant or to the overall spectral balance. 3) Onsets **categorised into two discrete morphological profiles**; the 2015 abstract says onsets were "ignored or imitated with crescendos". Conclusion: speakers "may not imitate accurately absolute dimensions of timbre" | S (abstracts via OpenAlex and HAL) |
| Lemaitre et al. 2017, PLoS ONE, "Rising tones and rustling noises" [A11] | Vocalisations combined with gestures | Vocalisations try to reproduce features faithfully; gestures carry one salient feature metaphorically (pitch maps to height) | S |
| Bordonné et al. 2020, JASA [A29] | Imitations of synthesised sounds carrying known "invariants" | Imitators highlight salient elements that partly correspond to the invariants | S |

#### A1.2 Imitation of musical instruments specifically

**VocalSketch (Cartwright & Pardo, CHI 2015) [A1][A2] [V]**

Corpus:
- 240 audio concepts in four subsets: **acoustic instruments (40, "primarily orchestral", single notes on C at an instrument-appropriate octave, from the University of Iowa MIS)**, commercial synthesizers (40 Logic Pro factory presets), single synthesizer (40), everyday (120).
- Two imitation tasks: (a) hear a recording, then imitate; (b) see only a **text label** (for example "trumpet"), imagine the sound, then imitate.
- Imitators were told to avoid conventional onomatopoeia; whistles, clicks and mouth noises were allowed.
- 4,429 included imitations (2,418 recording-stimulus, 2,011 label-stimulus) from 185 MTurk workers.
- Recognition: 9,174 identifications by 329 workers in a **10-way forced choice** (the true item plus 9 random distractors from the same subset; chance 0.10).

Human 10-way accuracy, mean (SD):

| Subset | Imitator heard the recording | Imitator saw only the name |
|---|---|---|
| Acoustic instruments | **0.45 (0.18)** | **0.35 (0.16)** |
| Commercial synthesizers | 0.42 (0.18) | 0.29 (0.19) |
| Single synthesizer | 0.54 (0.22) | n/a |
| Everyday | 0.80 (0.17) | 0.68 (0.20) |

Free-text description accuracy (everyday subset only) was far lower: 0.23 / 0.27. Failures were often "similar or more general" concepts (horn vs boat horn).

**Our re-analysis of the released VocalSketch trials [O]** (`identifications.csv`, acoustic-instrument rows, training trials excluded):
- Recording stimulus: n=831 trials, exact 0.451. Name stimulus: n=842, exact 0.357. These reproduce the paper's numbers.
- **Family-level hit** (chosen item in the target's family, using our 7-family grouping): **0.594** (recording) and **0.513** (name).
- Among errors, a same-family choice occurred in **26.1% / 24.2%** of trials, vs **13.7% / 13.6%** expected from the distractors actually shown.

Family confusion matrix (rows = target family, columns = chosen family). Each cell is observed % with chance % given the options shown in brackets:

| Imitator heard → | brass | wind | bowed | plucked | mallet | metal | wood/shaken | n |
|---|---|---|---|---|---|---|---|---|
| brass | **61** (17) | 17 (13) | 5 (9) | 2 (16) | 4 (14) | 10 (18) | 2 (14) | 84 |
| wind | 22 (9) | **62** (20) | 10 (9) | 2 (15) | 3 (15) | 1 (20) | 1 (11) | 102 |
| bowed | 17 (10) | 15 (12) | **54** (17) | 2 (14) | 7 (14) | 5 (19) | 0 (14) | 82 |
| plucked | 5 (9) | 6 (12) | 6 (11) | **57** (21) | 9 (13) | 9 (21) | 8 (13) | 126 |
| mallet | 6 (9) | 11 (11) | 6 (9) | 13 (15) | **52** (20) | 11 (22) | 0 (13) | 127 |
| metal | 5 (10) | 11 (12) | 8 (10) | 10 (14) | 9 (13) | **52** (28) | 5 (13) | 186 |
| wood/shaken | 1 (9) | 2 (13) | 0 (9) | 4 (13) | 3 (13) | 9 (22) | **81** (22) | 124 |

| Name only → | brass | wind | bowed | plucked | mallet | metal | wood/shaken | n |
|---|---|---|---|---|---|---|---|---|
| brass | **65** (17) | 8 (10) | 5 (8) | 1 (15) | 12 (15) | 8 (21) | 1 (14) | 86 |
| wind | 28 (10) | **41** (19) | 7 (9) | 10 (13) | 6 (14) | 4 (20) | 5 (14) | 107 |
| bowed | 14 (9) | 17 (11) | **31** (16) | 10 (15) | 11 (14) | 12 (20) | 6 (14) | 84 |
| plucked | 5 (10) | 7 (11) | 4 (9) | **56** (22) | 9 (14) | 12 (20) | 6 (13) | 128 |
| mallet | 10 (9) | 8 (12) | 3 (9) | 12 (13) | **42** (21) | 23 (21) | 2 (15) | 125 |
| metal | 3 (9) | 2 (13) | 2 (9) | 5 (14) | 14 (15) | **65** (27) | 9 (14) | 188 |
| wood/shaken | 4 (10) | 4 (11) | 2 (9) | 5 (14) | 15 (15) | 22 (18) | **48** (23) | 124 |

What the matrices show:
- **Sustained families blur into each other.** Wind is mistaken for brass 22–28% of the time, and bowed for brass/wind 14–17%.
- **Struck/plucked families are more separable from sustained ones.**
- **When imitators work from a name only, bowed strings collapse** (31%).

Our 7-family grouping (brass, wind, bowed, plucked incl. piano/guitar, mallet, metal, wood/shaken) is an analysis convenience. It is not a proposed label space; item 3 is the parent's.

Per-instrument human 10-way accuracy [O] (about 20 trials per cell, so the 95% CI is roughly ±0.2):

| Family (our grouping) | Instrument (VocalSketch label) | 10-way acc., heard recording (n) | 10-way acc., name only (n) | Most frequent wrong choice (recording / name) |
|---|---|---|---|---|
| bowed | viola (bowed) | 0.55 (22) | 0.23 (22) | trombone (2) / guitar (2) |
| bowed | violin (bowed) | 0.45 (20) | 0.24 (21) | alto sax (3) / violin (plucked) (2) |
| bowed | cello (bowed) | 0.45 (20) | 0.10 (21) | viola (bowed) (2) / clarinet (3) |
| bowed | bass (bowed) | 0.40 (20) | 0.30 (20) | tuba (4) / tuba (2) |
| brass | trumpet | 0.64 (22) | 0.52 (21) | flute (2) / vibraphone (sustained) (3) |
| brass | tuba | 0.55 (20) | 0.52 (21) | cello (plucked) (2) / trombone (3) |
| brass | trombone | 0.41 (22) | 0.52 (21) | trumpet (3) / violin (bowed) (2) |
| brass | horn | 0.25 (20) | 0.70 (23) | alto sax (4) / trumpet (2) |
| mallet | crotale | 0.64 (22) | 0.19 (21) | guitar (3) / windgong (3) |
| mallet | marimba (hit with a rubber mallet) | 0.57 (21) | 0.29 (21) | thaigong (2) / vibraphone (sustained) (3) |
| mallet | vibraphone (sustained) | 0.38 (21) | 0.33 (21) | flute (4) / tuba (2) |
| mallet | orchestra bells | 0.36 (22) | 0.40 (20) | trumpet (2) / vibraphone (bowed) (2) |
| mallet | vibraphone (bowed) | 0.35 (20) | 0.20 (20) | bass (bowed) (2) / guiro (2) |
| mallet | xylophone | 0.29 (21) | 0.41 (22) | cello (plucked) (3) / trombone (2) |
| metal | hihat | 0.57 (21) | 0.15 (20) | woodblock (2) / tambourine (2) |
| metal | crash cymbal (choked) | 0.50 (20) | 0.40 (20) | hihat (2) / crash cymbal (hit with a stick) (4) |
| metal | crash cymbal (bowed) | 0.50 (20) | 0.38 (21) | viola (bowed) (3) / crash cymbal (hit with a stick) (2) |
| metal | thaigong | 0.38 (21) | 0.59 (22) | flute (2) / guitar (2) |
| metal | crash cymbal (mallet roll) | 0.35 (20) | 0.32 (22) | vibraphone (bowed) (2) / crash cymbal (choked) (3) |
| metal | windgong | 0.25 (20) | 0.35 (20) | cello (plucked) (3) / horn (2) |
| metal | chinese cymbal (hit with a stick) | 0.22 (23) | 0.50 (22) | piano (2) / crash cymbal (choked) (2) |
| metal | triangle | 0.20 (20) | 0.29 (21) | crash cymbal (hit with a stick) (2) / orchestra bells (5) |
| metal | crash cymbal (hit with a stick) | 0.14 (21) | 0.40 (20) | chinese cymbal (hit with a stick) (4) / crash cymbal (choked) (4) |
| plucked | viola (plucked) | 0.60 (20) | 0.35 (20) | bass (plucked) (2) / guitar (2) |
| plucked | violin (plucked) | 0.55 (22) | 0.30 (20) | woodblock (3) / cello (plucked) (3) |
| plucked | cello (plucked) | 0.50 (20) | 0.43 (21) | crash cymbal (hit with a stick) (2) / bassoon (2) |
| plucked | bass (plucked) | 0.41 (22) | 0.58 (24) | cello (plucked) (5) / crash cymbal (mallet roll) (2) |
| plucked | guitar | 0.19 (21) | 0.26 (23) | horn (3) / cello (plucked) (4) |
| plucked | piano | 0.14 (21) | 0.30 (20) | cello (plucked) (5) / violin (plucked) (3) |
| wind | alto sax | 0.45 (20) | 0.27 (22) | flute (3) / piano (2) |
| wind | bassoon | 0.43 (21) | 0.15 (20) | trumpet (3) / tuba (3) |
| wind | oboe | 0.43 (21) | 0.25 (20) | flute (3) / horn (3) |
| wind | clarinet | 0.40 (20) | 0.38 (24) | trumpet (4) / trombone (3) |
| wind | flute | 0.40 (20) | 0.67 (21) | alto sax (3) / horn (2) |
| wood/shaken | castanet | 1.00 (20) | 0.38 (21) | - / marimba (hit with a rubber mallet) (2) |
| wood/shaken | tambourine (shake roll) | 0.86 (21) | 0.40 (20) | crash cymbal (choked) (1) / crash cymbal (hit with a stick) (2) |
| wood/shaken | guiro | 0.64 (22) | 0.20 (20) | woodblock (2) / marimba (hit with a rubber mallet) (3) |
| wood/shaken | woodblock | 0.60 (20) | 0.71 (21) | clave (3) / violin (plucked) (1) |
| wood/shaken | clave | 0.55 (20) | 0.10 (20) | woodblock (2) / marimba (hit with a rubber mallet) (3) |
| wood/shaken | tambourine | 0.52 (21) | 0.14 (22) | crash cymbal (choked) (2) / chinese cymbal (hit with a stick) (4) |

Observations [O]:
- **Easy:** castanet, tambourine roll, trumpet, guiro, woodblock and the pizzicato strings are most recognisable from imitations of heard recordings.
- **Hardest:** **piano (0.14)**, **guitar (0.19)**, struck crash cymbal, triangle and horn.
- **Imitating from the name helps a few instruments with strong conventions:** horn 0.70, woodblock 0.71, flute 0.67, thai gong 0.59, plucked bass 0.58. This plausibly reflects conventional vocal stereotypes ("toot", "doo-doo" bass) [R: interpretation].
- **Name-only imitation hurts others:** bowed cello 0.10, clave 0.10, tambourine 0.14, hi-hat 0.15, bassoon 0.15.

**VocalImitationSet (Kim, Ghei, Pardo, Duan, DCASE 2018) [A3][A4] [V]**
- 11,242 recordings, of which 5,601 are quality-vetted imitations, covering 302 AudioSet classes.
- References are Freesound clips, about 10 per class (one imitated), recording stimulus only, same MTurk protocol as VocalSketch.
- Experts rated each imitation 0–100 for similarity (mean 60.3).
- **Music: 65 classes, 1,247 vetted imitations, 646 originals.** [O, counting from the released tables:]
  - percussion 329, plucked strings 210, woodwind 118, keyboard 114, brass 100, bells 95, bowed 77
  - plus orchestra, bagpipes, harmonica, theremin, choir, singing bowl, ensemble, accordion, didgeridoo, scratching, harp.
- **Classes include** electric guitar, bass guitar, acoustic guitar, strum, steel/slide guitar, guitar tapping, electric piano, Hammond and electronic organ, Mellotron, sampler, drum machine, cowbell, crash, hi-hat, bass drum, snare roll, rimshot, tabla, timpani, glockenspiel, marimba/xylophone, vibraphone, tubular bells, ukulele, banjo, mandolin, sitar and zither.
- The paper reports no human recognition test, only quality ratings.

**Mehrabi, Dixon, Sandler 2017, JASA 141(2):783–796 [A13] [S]**
- 19 experienced musicians/producers imitated 44 synthesised sounds carrying ramp or 2/5 Hz modulation envelopes on pitch, loudness and spectral centroid, singly or in pairs.
- "Experienced musicians can imitate pitch, loudness, and spectral centroid accurately", and accuracy was largely preserved when two features were combined.
- Data on Zenodo (CC BY 4.0) [A13].
- Caveat: participants were musicians, not amateurs.

**Mehrabi, Dixon, Sandler 2019, PLoS ONE (percussion) [A14] [S]**
- 14 musicians imitated 30 drum sounds in 5 categories (cymbals, hats, kicks, snares, toms).
- The imitated sound got the highest similarity rating for **16 of 30**. For snares and toms, some sounds were judged most similar regardless of which one was imitated.
- An auditory-image similarity measure predicted ratings better than purely temporal or spectral features.
- Earlier: a dataset of 420 imitations of 30 drum samples (Mehrabi et al. 2016, AES IMP workshop, as cited in [A3]) [V: citation only].

#### A1.3 Articulatory and phonetic primitives (SkAT-VG and related)

SkAT-VG ("Sketching Audio Technologies using Vocalizations and Gestures") was an EU FP7 FET project, Jan 2014 – Dec 2016. Partners: IUAV Venice (coordinator), IRCAM, KTH, Genesis [S][A23].
- **Helgason 2014** (KTH, SkAT-VG) [S][A18] classified imitation productions by **sound source type: turbulent, myoelastic, whistled, percussive**, crossed with **initiation**: pulmonic, glottalic or velaric, each egressive or ingressive.
- **Friberg, Lindeberg, …, Lemaitre, Ternström 2018, JASA** [S][A17] predicted three articulatory categories from audio, using 84 features and an MLP ensemble. Data: 4 professional imitators and 4 lay speakers, annotated by phoneticians. Cross-validated accuracy: **phonation 96.8%, supraglottal myoelastic vibration 90.8%, turbulence 89.0%**. A reduced set of 22 features gave similar results.
- **Marchetto & Peeters 2015, DAFx** [S][A19] estimated 6 morphological categories (up, down, up/down, impulse, repetition, stable) from imitations of synthesiser sounds. Accuracy: 55.1% for an HMM on standard descriptors, 70.8% for a discrete HMM on slope symbols, and **83.6%** for compact morphological descriptors. The figure of 1,329 samples drawn from an 8,000-imitation SkAT-VG database comes from a search snippet and was not seen in the abstract [S/unverified count].
- A 2017 CMMR follow-up (SI-PLCA + HMM primitives for sound categories) was not readable via HAL. **Results unverified** [A20].
- **Rocchesso, Mauro, Drioli 2016, JAES** [S][A21] showed that prototype vocal sounds can organise a synthesiser's sonic space in 2-D while staying perceptually distinct.
- **Del Piccolo & Rocchesso 2016** [S][A22] catalogue non-speech-voice interfaces for retrieval, synthesis control and sound design.
- Released corpus: Lemaitre's PLoS imitations, CC0, 146 MB [V][A9].

**Beatboxing production.** Proctor et al. 2013 (JASA, real-time MRI) [S][A27]: a beatboxer used **ejectives and clicks absent from his native languages**, alongside many speech mechanisms. The authors propose a unified phonetic-musical formalism. Stowell & Plumbley's 2008 beatboxing-style report is **unverified** (not found via OpenAlex).

#### A1.4 Syllables, vocables and sound symbolism for instruments

- **Tabla bols.** Patel & Iversen 2003, ICPhS [V][A24]. Eight vocables and their strokes were recorded from 6 professional players. Acoustic properties of the strokes are mirrored in the vocables:
  - spectral centroid ↔ formant centroid (Tin vs Tun)
  - amplitude decay rate
  - timing between consonant releases (Tra/Kra)
  - F0
  - aspiration shifting low/high energy balance (Ta vs Dha)

  **7 naive non-Hindi listeners** matched vocables to strokes above chance for 3 of 4 pairs (p<0.0001). The exception, Tra–Kra, differed only in inter-impact timing.
- **Guitar timbre and vowels.** Traube & Lavoie 2008, JASA [S][A25]: guitar tones are "consistently associated with different types of vowels" depending on plucking position and angle. Timbre words such as open, round, thin, nasal and hollow derive from these phonetic gestures, via a comb-filter spectral envelope emphasising formant regions. So **vowel quality is a credible proxy for the brightness of plucked strings**.
- **Scat / nonsense-syllable singing.** Sundberg 1994, Phonetica [S][A26]: 11 orchestra musicians singing instrumental themes chose syllables with phonetic coherence ("duda duda dudaa"). Syllable choice "is used for conveying information about grouping": articulation such as slurs, staccato and micropauses. Implication: **consonant choice encodes articulation (legato vs detached), not necessarily instrument identity.**
- **Cross-linguistic ideophones.** Iwasaki et al. 2007, cited in [A9]: English and Japanese listeners rated Japanese ideophones similarly. [V: citation only]
- **"Tame" vs "wild" imitations** (Rhodes 1994, cited in [A9]). Onomatopoeia are constrained by a language's phonology, while wild imitations are not. The public QBV datasets deliberately collect *wild* imitations [A1].
- **Not found / unverified:** studies of Japanese onomatopoeia for instrument timbre; empirical studies of a cappella "mouth trumpet" / "vocal bass" technique; any study measuring which instrument people *intend* when they hum a melody in a production context. **The last is the largest gap for Auralize.**

#### A1.5 Pitch and register precision of amateur voices

- **Belyk, Johnson, Kotz 2018, R. Soc. Open Sci.** [S][A28]:
  - Sung notes are **systematically biased toward each individual's habitual pitch**.
  - Whistled imitations are **more precise** than sung ones.
  - People who sing more precisely also whistle more precisely.
- Lemaitre et al. 2016 [A10]: pitch is reproduced in absolute terms by both experts and lay imitators (experts more accurately).
- Implication [R, design inference]: a hummed "bass line" may be sung only modestly lower than the same user's melodies. Register must therefore be judged **relative to the user's comfortable range** (calibrate by asking for the lowest and highest comfortable notes) and to the other tracks. Octave placement of the output should be decided by role, not by sung pitch.

#### A1.6 Cue-by-cue synthesis (what can carry instrument identity)

| Cue | What the evidence says | Usable as an identity cue? | Implementation note |
|---|---|---|---|
| **Register / pitch** | Pitch reproduced absolutely [A10][A13]. Sung pitch biased to habitual range; whistling more precise [A28] | **Yes, relative to the user's range.** It separates bass/low-brass/low-string roles from lead roles; within a user's range it is a weak family cue | Normalise against per-user calibration. Combine with role and context priors (§2.5) |
| **Attack / onset sharpness** | Onsets imitated least faithfully: "ignored or imitated with crescendos", or binarised into two profiles [A10]. Morphological profile classes are automatically recognisable at 83.6% [A19] | **Only as a 2–3-way class** (impulsive/plucked vs swelling/sustained) | Derive from consonant onset (plosive /t k p d/ vs nasal/vowel onset) and envelope slope. Do not regress fine attack time |
| **Sustain / decay, note length** | Decay rate mirrored in tabla vocables [A24]. Duration and timing of elements are critical for impulsive and repeated sounds [A9] | **Yes, strong for struck/plucked vs blown/bowed** | Short "dit/ting/plink" notes → plucked/mallet/bell. Long "aah/ooh/mmm" → pad/strings/winds/organ |
| **Brightness / sharpness / centroid** | Transposed into the imitator's register (relative only) [A10]. Musicians follow centroid *changes* accurately [A13]. Vowel ↔ guitar timbre [A25]. Formant centroid tracks drum brightness [A24] | **Relative only** | Use vowel formants (F2, centroid) z-scored within the user's own vowel space. "ee/i" bright vs "oo/u" dark |
| **Articulation (syllables, consonants)** | Syllables convey grouping and articulation [A26]. Syllable-level labels give the most informative embeddings for vocal-percussion classification [A44] | **Yes for articulation; moderate for identity.** Beatbox phonemes are strongly tied to drum classes (kick /b p/, snare /k ts pf/, hat /t ts/ — boxeme conventions per [A44]; specific mappings [R]) | A small phoneme/syllable recogniser is a valuable front end. Expect per-user variation (§2.6) |
| **Source type** (phonation / myoelastic / turbulence / whistle / clicks) | Robustly classifiable, 89–97% [A17]. Helgason's 4 source types [A18]. Clicks and ejectives in beatboxing [A27] | **Yes, likely the strongest family cue** [R, inference] | Lip buzz/raspberry ("bwaaa", "brrr") → brass/growl synth. Turbulence (hiss, "tss", "shh") → hats/shakers/breathy flute/noise pads. Whistle → flute/piccolo/sine-ish lead. Clicks/pops → percussion/plucks. Voiced hum (nasal "mmm") → organ/pad/soft lead |
| **Vibrato / modulation** | Musicians reproduce 2–5 Hz pitch/loudness/centroid modulation [A13]. No study isolates vibrato as an identity cue | **Weak** [R]: more an expression parameter to carry through. Possibly suggests strings, voice or sax | Detect and render as an expression parameter. Do not lean on it for identity |
| **Nasality** | No verified study. AudioSet defines "Humming" as sound emerging from the nose [A61] | **Unknown** [R] (folk mapping: kazoo, oboe, muted trumpet) | Treat as a weak learned feature. Validate on user data |
| **Pitch glides ("wah-wah", "weeoo")** | Glides and siren-like time variation make imitations *more* recognisable; the single-synthesizer subset with strong modulation scored highest of the synth subsets [A1] | **Yes for "special" timbres** (slide guitar, trombone glissando, theremin, synth lead with portamento, wah effect) [R] | Use F0 contour features. A "wah" (formant sweep at constant F0) is distinct from a pitch glide |

---
### A2. Computational approaches: Computational approaches to "which instrument is this voice imitating?"

#### A2.1 Classifiers trained on vocal-imitation data

| System | Data / protocol | Result | Tag |
|---|---|---|---|
| Zhang & Duan (MLSP 2015; JAES 2016) | VocalSketch, recording-stimulus imitations. Half the concepts train the stacked autoencoder; the other half are used for 20-way classification within category (10 imitations/concept, 10-fold CV). Method: stacked autoencoder features + RBF SVM | **Acoustic instruments: 35.5% top-1**, MRR 0.544 (chance 5%). Commercial synths 23.5%. Single synth 43.0%. Everyday 27.5% (60-way) | V (thesis Table 3.2) [A31] |
| Same setup, Timbre Toolbox (472 descriptors) + SVM, after Blancas & Janer 2014 | same | Acoustic instruments **27.0%**, MRR 0.511 | V [A31] |
| Pishdadian, Kim, Seetharaman, Pardo (DCASE 2019) | VimSketch: 542 references, 12,543 imitations. kNN / cosine retrieval over representations | **2DFT-of-CQT and scale-rate features beat all deep representations** (VGGish, M-VGGish, TL-IMINET) at every database size, even at their worst settings | V [A7] |
| Marchetto & Peeters (DAFx 2015) | SkAT-VG imitations, 6 morphological classes | 83.6% | S [A19] |
| Friberg et al. (JASA 2018) | 3 articulatory categories | 89.0–96.8% | S [A17] |
| Greif et al. (DCASE 2024), auxiliary step | Supervised class pretraining of MN on VimSketch imitations | Raised fine-grained MRR (0.476 → 0.513) but slightly hurt coarse retrieval | V [A34] |
| Delgado et al. (SMC 2022): beatbox → 4 drum classes | AVP (28 participants, 9,778 boxemes) + LVT (20 participants, 841). **User-based** kNN on learned embeddings | Participant-wise accuracy **0.899** (syllable-supervised CNN embeddings) vs 0.812 (instrument-supervised) vs **0.725 for a user-agnostic GMM-HMM speech-recognition baseline** | V [A44] |

No public classifier is trained specifically to output *instrument family from a vocal imitation*. The closest are VocalSketch-trained models evaluated per category [A31] and VimSketch-trained retrieval encoders [A34][A35].

#### A2.2 Query-by-vocal-imitation (QBV) retrieval

| System | Train → test, protocol | MRR (and R@k) | Tag |
|---|---|---|---|
| IMISOUND (Zhang & Duan, ICASSP 2016) | VocalSketch, unsupervised SAE features + DTW/KL. Within category, 20 candidates | Acoustic instruments **0.425** (thesis Table 4.1); best unsupervised variant 0.437 | V [A31] |
| SYMM-IMINET (WASPAA 2017) / **TL-IMINET** (TASLP 2019) | VocalSketch, half the concepts for training. Within category, 20 candidates. TL-IMINET pretrains the imitation tower on language ID and the reference tower on UrbanSound8K | **TL-IMINET acoustic instruments 0.462**, commercial synths 0.349, everyday 0.246, single synth 0.390 (paper numbers as tabulated in [A33]). Fusion with IMISOUND up to about 0.53 (thesis Table 4.1; garbled PDF extraction, so read with care) | V [A33], V* [A31] |
| TL-IMINET on VocalImitationSet, fine-grained (within class, about 10 candidates) | trained on VocalSketch | MRR 0.356, R@1 0.151, R@2 0.278 (chance MRR ≈ 0.18) | V [A3] |
| **M-VGGish** (Kim & Pardo, ICASSP 2019): AudioSet VGGish intermediate layers, **no imitation training** | VocalSketch test half, within category | Acoustic instruments 0.409–0.459 (VGGish-2s best) | V [A33] |
| M-VGGish + **one positive and one negative feedback imitation** | same | Acoustic instruments **0.545** (+0.087). All categories improve by +0.08 to +0.10 | V [A33] |
| CR-IMINET (Vroom!, CHIIR 2020) | VimSketch, 10-fold, about 52 candidates | 0.348 | V [A32][A34] |
| 2DFT of CQT (handcrafted) | VimSketch coarse / VIS fine | 0.309 / 0.489 | V [A34] |
| **Greif et al. 2024**: dual MobileNetV3 (EfficientAT mn10_as) + NT-Xent | VimSketch coarse, 10-fold (about 52 candidates) | **0.631 ± 0.027**, R@1 0.479. Without any imitation training (AudioSet embeddings + cosine): 0.295 | V [A34] |
| same | VocalSketch → VocalImitationSet fine-grained | **0.513** (with supervised pretraining), R@1 0.313 | V [A34] |
| **QVIM 2025 baseline** (= Greif et al.) | trained on VimSketch; QVIM DEV (20 SFX classes) | README: MRR 0.2726, NDCG 0.6463 (random 0.0444; 2DFT 0.1262) | V [A35] |

**QVIM 2025** (AES AIMLA, London, 8–10 Sep 2025) [V][A35]:
- Task: query sound effects by vocal imitation. The DEV/EVAL data was released afterwards as "MR20VI" on Zenodo (CC BY-SA 4.0). DEV has 20 SFX classes (DogBarks, CarHorn, Rip, Footsteps, …) and **no musical instruments**; 985 imitations, 121 references [V][A36].
- Final ranking was by **subjective** evaluation on a larger set.
- Official results (images on the challenge site):

| Team (alphabetical in objective table) | MRR dev | MRR eval | NDCG dev | NDCG eval | Subjective MOS | Subjective MRR | Rank |
|---|---|---|---|---|---|---|---|
| MobileNet baseline | 0.282 | 0.326 | 0.646 | 0.658 | 62.5 | 0.468 | – |
| Aalto University | 0.303 | 0.345 | 0.660 | 0.664 | 54.7 | 0.382 | 3 |
| Chung (individual) | 0.310 | **0.359** | 0.653 | 0.660 | 61.8 | 0.435 | 2 |
| Fraunhofer IDMT | 0.960 | 0.206 | 0.723 | 0.517 | 49.8 | 0.313 | 5 |
| HEAD acoustics | 0.975 | 0.335 | 0.949 | 0.712 | 52.3 | 0.351 | 4 |
| JKU Linz | 0.265 | 0.282 | 0.632 | 0.613 | 46.5 | 0.290 | 7 |
| Passion Lab / U. Piraeus | 0.595 | 0.256 | 0.803 | 0.646 | 45.0 | 0.299 | 6 |
| **QMUL (winner)** | 0.299 | 0.348 | 0.646 | 0.643 | **68.5** | **0.549** | 1 |

Lessons:
- **Dev-set MRRs near 0.96–0.98 collapsed on eval** (overfitting to the small dev set).
- The simple baseline's MOS (62.5) beat 5 of 7 entries.
- Improvements over a well-pretrained encoder are small. The winner, Bhattacharjee, Plachouras, Chang, Benetos (QMUL; tech report arXiv 2608.19174, Aug 2026), used a **shared MobileNetV3 with joint contrastive + semi-hard-negative triplet loss**; the negatives were drawn from VocalSketch's *excluded* imitations. Its reported dev MRR is 0.2932. A frozen CED-base + linear head reached 0.2876 [S][A37]. The system is deployed at thatsoundslike.me [S].
- Aalto's class-aware mixture-of-experts (MobileNetV3 + PANNs + PaSST + BEATs) reports MRR 0.3191 in its own write-up; the protocol likely differs from the official 0.303 dev [S][A38].

Precursors:
- Blancas & Janer 2014 (AES 53rd): Freesound retrieval from voice imitations via clustering and SVM [S][A39].
- Roma & Serra 2015 (WAC): a browser microphone query demo for Freesound [S][A40].

#### A2.3 Zero-shot text–audio models

- **No published evaluation found** of CLAP (or similar) on vocal-imitation datasets, or with prompts like "a person imitating a trumpet with their voice". QVIM lists CLAP as an allowed pretrained model, but no CLAP result appears in the materials I could access [V: absence within checked sources only]. **Treat zero-shot CLAP accuracy on imitations as unknown.**
- Candidate models and licences (details in §3): LAION-CLAP (`clap-htsat-unfused`, `larger_clap_music_and_speech`, `larger_clap_music`), Apache-2.0 weights on HF, with **ONNX conversions for transformers.js** (Xenova). MS-CLAP: code MIT, but weights licensing is inconsistent (MS-PL on HF vs CC-BY-3.0-US on Zenodo).
- Engineering notes [V for sizes/runtimes, R for design]:
  - Prompts are fixed (one per preset or family, plus "imitation" paraphrases), so their **text embeddings can be precomputed offline**. Only the audio encoder ships (34 MB q8 / 118 MB fp32).
  - Measured on the target laptop by a sibling agent: **~63 ms per 10-s window (q8, 4 threads)**, ~77 ms fp32 [A68].
  - Text prompts may help most when phrased as **target-instrument** text matched against audio ("trumpet") rather than "imitation of trumpet". Whether the voice-to-instrument domain gap defeats this must be measured (§2.7).
- **AudioSet taggers as "imitation-mode" detectors.** AudioSet has classes for Humming (/m/02fxyj), Whistling (/m/01w250), Beatboxing (/m/02cz_7), Singing, Yodeling and others [V][A61]. AudioSet-trained taggers (EfficientAT MIT, PANNs, CED Apache-2.0) can therefore route a take: beatbox → drum pipeline, whistle → high-register lead/flute candidates, hum → sustained-voice candidates. They will mostly *not* say "trumpet" for a voice [R].

#### A2.4 Rule- and descriptor-based approaches

- Evidence that simple descriptors are competitive: 2DFT/scale-rate beats deep embeddings for kNN QBV [A7]; the 2DFT reaches 0.489 fine-grained MRR vs 0.513 for the best deep system [A34]; Timbre-Toolbox+SVM gets 27% vs 35.5% for learned features [A31].
- **SynthAssist** (Cartwright & Pardo, NIME 2014) [V][A41]:
  - 7 features (pitch, loudness, inharmonicity, clarity, spectral centroid, spread, kurtosis), each as an absolute and a self-standardised time series (14 total)
  - weighted DTW distance
  - **relevance feedback that re-weights features** (inverse std of rated items) and averages relevant examples (prioritised shape averaging)

  This is a direct template for "descriptor time series + DTW + learn the weights from the user".
- Lemaitre's results (§1.6) imply weighting **relative** spectral features, onset *class*, and timing/decay patterns over absolute timbre.

#### A2.5 Musical-context cues (role, register, other tracks)

| Work | What it does | Result | Licence / asset | Tag |
|---|---|---|---|---|
| Track Role Prediction of Single-Instrumental Sequences (Han, Lee, Ko; ISMIR 2023 LBD; arXiv 2404.13286) | 6 roles (main melody, sub melody, pad, riff, accompaniment, bass) from one track | **MusicBERT-base 87.1% (symbolic); PANNs + AFF 84.3% (audio)**, ComMU balanced 500/role | ComMU dataset **CC BY-NC-SA 4.0** (research only); ComMU code MIT | S [A48][A49] |
| Automatic instrumentation by part separation (Dong, Donahue, Berg-Kirkpatrick, McAuley; ISMIR 2021) | Assign each note of a keyboard "mixture" to an instrument | Pop (Lakh MIDI, 5 instruments: piano, guitar, bass, strings, brass): **zone/pitch-range baseline 57.1%**, online LSTM 74.1%, offline BiLSTM 77.2% (majority class guitar 42.5%). Game (NES) 50–65% | code MIT (salu133445/arranger, last push 2023-06) | V [A50] |
| MMM (Ens & Pasquier 2020) | Track-level and bar-level infilling with instrument control | no instrument-prediction metric | official code not located; Apache-2.0 reimplementation (AI-Guru/MMM-JSB) | S [A51] |
| Multitrack Music Transformer (Dong et al., ICASSP 2023) | Multitrack generation with instrument tokens | could score P(instrument \| other tracks) [R: our idea] | MIT | S [A52] |
| Composer's Assistant (Malandro, ISMIR 2023) | T5-like multitrack MIDI infilling in REAPER; "trained only on permissively-licensed MIDI files" | – | MIT, last push 2025-06 | S [A53] |
| SampleMatch (Lattner 2022) | Rank drum samples by fit to a partial mix (contrastive) | listening test agreed with scores (details not read) | code/licence unverified | S [A54] |

Implication [R, design]: even without any timbre evidence, **role (from register relative to other tracks, note density, polyphony, rhythmic regularity) narrows the choice a lot**. Bass role → acoustic/electric/synth bass. Pad role → strings/pad/organ. Main melody → lead family chosen by imitation cues. ComMU-style role labels map naturally onto Strudel sound categories (the parent's item 3).

#### A2.6 User-in-the-loop suggestions and preference learning

- **Imitation feedback** (Kim & Pardo 2019) [V][A33]: a second positive imitation plus a "not like this" imitation of the top wrong result raises MRR by 0.05–0.10 in every category. Using the *raw* wrong result as the negative (instead of an imitation of it) **hurts** (−0.03 to −0.07).
- **Relevance-feedback weighting** (SynthAssist) [V][A41]. Not quantitatively evaluated in the NIME paper.
- **Vroom! user study** (CHIIR 2020) [V][A32]: 100 MTurk workers per engine.
  - QBV had significantly better ease of use than text search (p=0.032).
  - Satisfaction was higher for hard-to-describe categories: synth p≈8e-10, also musical sounds, nature and tools at p<0.1.
  - Satisfaction was *lower* than text for animals, human sounds and office sounds.
  - Users needed fewer search trials but played more candidates.
- **Per-user models** (Delgado 2022/2023) [V][A44][A46]: "user-based algorithms are essential to better model individual differences in vocalisation styles". User-based 0.83–0.90 vs user-agnostic 0.725 (participant-wise, 4 drum classes).
- **Interactive ML tooling.** Wekinator (Fiebrink) trains mappings from a few user examples: GPL-2.0, last push 2024-01 [V][A67]. Social-EQ (Cartwright & Pardo, ISMIR 2013) crowdsourced a map from descriptor words to EQ curves [S][A42], a precedent for learning word→timbre mappings.
- **Commercial reference.** Vochlea Dubler 2 converts voice to MIDI in real time and lets users **"train Dubler 2 to trigger samples or drum racks, based on your own percussive input sounds"**. It outputs MIDI; the user picks instruments in the DAW. One-time price $99 [V][A66].

#### A2.7 A cheap, apples-to-apples machine evaluation that the public data already supports

`identifications.csv` in VocalSketch stores, for every human trial, the **9 distractor IDs actually shown** [V][A2]. Any scorer can therefore be run on exactly the same 10-way trials as the humans:
- CLAP zero-shot (text-to-audio or imitation-to-reference)
- a QVIM/Greif-style encoder
- descriptor rules

It can then be reported against the human 0.45 (recording stimulus) and 0.35 (name stimulus), at instrument and family level. The **name-stimulus imitations (403 for acoustic instruments) are the closest public analogue to Perform mode** (an imitator voicing an intended instrument from its name). The parent's item 4 may want to adopt this. Licences: VocalSketch CC BY 4.0 [V][A2]. Iowa MIS references are redistributed by VocalSketch [V][A2]; the Iowa licence is a Part B question.

#### A2.8 Generative and other recent work (adjacent; mostly relevant to Replicate mode)

- **Sketching With Your Voice** (Caren et al., SIGGRAPH Asia 2024) [S][A62]: a vocal-tract model plus Rational Speech Acts reasoning generates human-like imitations.
  - Human-likeness: preferred over a feature-matching baseline; preferred over real human imitations about 25% of the time.
  - Phonetic-feature correlation with humans: r²=0.81.
  - Scope excludes music. Repo has no licence.
- **Sketch2Sound** (Adobe/Northwestern 2024) [S][A63]: DiT conditioned on loudness, brightness and pitch curves from a vocal imitation plus text. No code found.
- **TRIA** (O'Reilly et al., ISMIR 2025) [S][A64]: beatbox/tapping → drum audio in a chosen kit timbre. Code MIT, weights in repo. The paper's models were trained on a MUSDB18-HQ subset; the licence implications for weights are unverified [R].
- **DDSP / Tone Transfer** (Magenta; code Apache-2.0) [V][A65]: timbre transfer from voice to a trained instrument model. The specific Tone Transfer instrument list is unverified [R].

---
### A2.9 Reusable assets (Part A scope)

| Asset | Type | Licence (as stated by source) | Last release / commit | Size | CPU runtime | ONNX / JS / WASM | Ship? |
|---|---|---|---|---|---|---|---|
| VocalSketch v1.0.4 [A2] | dataset: 40 acoustic-instrument + 40 synth-preset + 40 single-synth + 120 everyday references; ~4.4k vetted imitations + set2 (401 more acoustic-instrument imitations); human identification trials | **CC BY 4.0** (Zenodo). GitHub repo has no licence file | Zenodo 2015-01-09; GitHub push 2018-05-23 | 2.0 GB | n/a | n/a | Eval/training OK with attribution. References: Iowa MIS + Logic presets (redistributed "with permission"); everyday references not included |
| VocalImitationSet v1.1.3 [A4] | dataset: 302 AudioSet classes, 5,601 vetted imitations, 2,985 Freesound refs; **65 music classes / 1,247 imitations** | **CC BY 4.0** (Zenodo). GitHub "Other". Freesound refs keep **per-file licences** (credit CSV has no licence column) | 2018-08-06 | 7.6 GB | n/a | n/a | Imitations OK. **References: check each Freesound licence** (some may be NC) |
| VimSketch [A5] | VocalSketch + VIS combined: 542 refs, 12,543 imitations | **CC BY 4.0** | 2019-03-18 | 4.5 GB | n/a | n/a | as above |
| Fine-grained VIS [A6] | 763 imitations of 108 events (multiple refs per class) | CC BY 4.0 | 2019-11-12 | 419 MB | n/a | n/a | eval |
| MR20VI (QVIM 2025 DEV/EVAL) [A36] | 20 SFX classes; DEV 985 imitations / 121 refs; EVAL | **CC BY-SA 4.0** | 2025-10-27 | 240 + 210 MB | n/a | n/a | Eval. ShareAlike implications for trained weights unclear |
| Lemaitre PLoS imitations [A9] | 320 imitations of 32 product/interaction sounds | **CC0** | 2016-07-12 | 146 MB | n/a | n/a | yes |
| Mehrabi synthesized-feature imitations [A13] | 19 musicians × 44 stimuli + features | CC BY 4.0 | 2017-02-06 | 21 MB | n/a | n/a | eval |
| AVP dataset [A45] | 28 participants, 9,778 boxemes, 4 drum classes | CC BY 4.0 | 2021-06-28 | 231 MB | n/a | n/a | yes (drum side) |
| QVIM baseline code [A35] | PyTorch Lightning dual-MN training | **No licence file** | 2025-05-11 | small | – | – | No (ask authors) |
| Greif et al. QBV code + **checkpoints** [A34] | code + 13 checkpoints (MN, 10 coarse folds, fine-grained, VocalSketch120) | **No licence file** | release v1.0.0 2024-08-28; push 2025-09-05 | ~36–40 MB each | MN10 backbone; see EfficientAT | not provided (PyTorch; exportable [R]) | **Research only, with permission** |
| EfficientAT (mn04…mn20, dymn) [A59] | AudioSet-pretrained CNN taggers/encoders | **MIT** | weights v0.0.1 2022-11-17; push 2024-11-20 | mn10_as 19.7 MB (4.88 M params, 0.54 GMAC/10 s); mn04 4.1 MB | not measured here [R: tens of ms/10 s] | none shipped; plain CNN, ONNX export expected to work [R] | Yes |
| CED tiny/mini/small/base [A58] | AudioSet taggers (ViT, ensemble distillation) | HF weights **Apache-2.0**; GitHub code **GPL-3.0** | HF 2026-03-30; GitHub 2026-03-20 | ONNX: tiny 6.7 MB, mini 10.9 MB, base 86.9 MB | target laptop, ORT 4 threads, 10 s clip: **tiny ~25 ms, mini ~30 ms, small ~53 ms, base ~179 ms** [A68] | **ONNX on HF** | Yes (Apache weights; GPL code fine under AGPL) |
| PANNs [A60] | AudioSet CNNs | code MIT; weights **CC BY 4.0** (Zenodo) | weights 2019-12-15 | Cnn14 327 MB | – | community ONNX [R] | Yes (attribution) |
| LAION-CLAP [A55][A56] | text–audio contrastive | code **CC0-1.0**; HF weights **Apache-2.0** | repo push 2025-05-15; HF 2023 | Xenova ONNX audio encoder 34 MB (q8) / 118 MB; text 127 MB (q8); larger_clap_music_and_speech audio 78 MB (q8) | **~63 ms / 10 s (q8), ~77 ms fp32**, 4 threads, target laptop [A68] | **ONNX + transformers.js** (Xenova) | Yes |
| MS-CLAP [A57] | text–audio contrastive | code **MIT** (repo archived 2024-09-18); weights **MS-PL on HF but CC-BY-3.0-US on Zenodo** (inconsistent) | weights 2023-09-25 | 2023 weights 690 MB | – | none | **Caution**: licence inconsistent; MS-PL is reportedly GPL-incompatible [R] |
| M-VGGish [A33] | QBV via VGGish intermediate layers | code MIT; VGGish weights Apache-2.0 [R] | 2020-07-10 | – | – | – | Yes (historical baseline) |
| TL-IMINET / CR-IMINET | Siamese QBV | TL-IMINET trained model "not publicly available" [V][A33]; CR-IMINET code unverified | – | – | – | – | No |
| SynthAssist [A41] | method (features + DTW + relevance feedback) | paper only | 2014 | – | trivial | reimplement in JS | method reuse |
| arranger (automatic instrumentation) [A50] | LSTM/Transformer part separation | MIT | 2023-06-26 | – | small LSTM [R] | – | Yes (pop model trained on Lakh MIDI; Lakh licence is a separate question [R]) |
| MMT [A52] / Composer's Assistant [A53] | multitrack symbolic models | MIT / MIT | 2024-03 / 2025-06 | – | – | – | Yes (code); check training-data terms |
| ComMU [A49] | role-labelled MIDI dataset | **CC BY-NC-SA 4.0** | 2023-04 | – | – | – | **Research/eval only** |
| Wekinator [A67] | interactive ML tool | GPL-2.0 | 2024-01-15 | – | – | Java | Concept reuse |
| TRIA [A64] | beatbox → drum audio | code MIT; weights in repo (training-data licence unverified) | 2026-06-05 | – | GPU-oriented [R] | – | Check weights licence |
| DDSP [A65] | timbre transfer | Apache-2.0 | 2026-09-29 | – | – | DDSP-VST exists | (Replicate-mode adjacent) |
| AudioSet ontology [A61] | class list (Humming, Whistling, Beatboxing, …) | unverified (I believe CC BY-SA 4.0 [R]) | – | small | – | – | yes |

---
### A2.10 Implications for Perform mode (fork A view; combined design in A3.8 and C1)

**Recommended scoring pipeline.** A design proposal; the components are evidenced above, the combination is ours.
1. **Mode routing.** An AudioSet tagger (CED-tiny ONNX, ~25 ms) decides humming / whistling / beatboxing / singing-with-syllables. Beatbox goes to the drum pipeline (user-calibrated per [A44]); the rest go to pitched-instrument choice.
2. **Interpretable cue features** per note and per phrase (§1.6):
   - source type (phonation / myoelastic / turbulence / whistle / click)
   - onset class (plosive vs soft)
   - note duration and decay
   - relative brightness (vowel F2/centroid z-scored per user)
   - register relative to the user's calibrated range
   - glide/vibrato presence
   - syllable identity (small phoneme recogniser) for "tame" onomatopoeia ("ting", "doo", "wah", "bwa")
3. **Render-and-compare QBV score** [R, our idea]. Notes and timing are already transcribed, so each candidate preset can be rendered *playing the same notes* (Strudel/superdough offline). The imitation is then compared with each rendering in a QBV embedding space: a Greif/QVIM-style dual encoder, or failing that AudioSet embeddings, which already give MRR ≈0.30–0.46 without imitation training [A33][A34]. This removes melody mismatch from the comparison and mirrors VocalSketch's "same pitch" references.
4. **Zero-shot CLAP score.** Text embeddings for every preset/family are precomputed and the quantised audio encoder runs at ~63 ms/10 s. Its value is **unknown until measured** (§2.7).
5. **Context prior.** The role classifier (bass / main melody / pad / riff / accompaniment) uses register relative to other tracks, note density and the project's existing instrumentation. Pitch-range zones alone give +15 points over the majority class [A50]; role prediction reaches 84–87% [A48].
6. **User prior.** Accepted and rejected suggestions update per-user weights: Bayesian/logistic re-weighting à la SynthAssist [A41]. An optional "not like this" re-imitation can be used as negative feedback, which works better than labelling the wrong result [A33].
7. **Output.** Show the **top-3 families or presets**. Human data suggest the right *instrument* is top-1 only about 35–45% of the time even for people, but family-level is substantially better and top-3 is the realistic target [A1][O].

**Expected failure cases (evidence-based)**
- **Sustained blown/bowed/brass confusion.** Wind→brass 22–28%, bowed→brass/wind [O]. Expect "doo" melodies to land arbitrarily among flute, sax, strings and trumpet unless the user expresses a buzz (myoelastic → brass), breath (turbulence → flute) or a bow-like swell.
- **Piano and guitar** are barely recognisable from imitations (0.14–0.30) [O]. Choose them from role, genre or project context and from user defaults.
- **Register compression.** Users sing near their habitual pitch [A28], so "low" relative to the absolute scale is unreliable without calibration.
- **Attack detail is lost** [A10]. Plucked vs struck vs bowed onsets cannot be distinguished finely; only impulsive vs gradual.
- **Synth timbres.** Commercial-synth imitations are the hardest category for humans and models (0.42/0.29 human; 23.5% classifier) [A1][A31]. "Bwaaa" could mean a brass section, a sawtooth lead or a growl bass. Use context and top-3.
- **Distribution shift.** Datasets of "wild" imitations collected under "avoid onomatopoeia" instructions [A1] vs users' conventional onomatopoeia. Crowd-worker mics resemble our users' setups (a positive), but no dataset covers *intended-instrument melodic phrases* recorded against a beat.
- **Personal idiosyncrasy.** Different imitators excel at different sounds [A9]; user-agnostic models underperform user-based ones [A44].
- **Small-set overfitting.** QVIM dev-set "wins" of 0.96 MRR fell to 0.21–0.34 on eval [A35]. Keep a held-out user set.

---
### A2.11 Open questions (Part A1–A2)

1. Zero-shot CLAP accuracy on VocalSketch acoustic-instrument imitations under the human 10-way protocol (§2.7). Cheap to run on CPU; not yet done.
2. Is there any dataset of people voicing *melodies* for an *intended instrument*, as opposed to imitating a single note of a heard recording? None found. Auralize may need to collect one (prompted protocol: "hum this as a trumpet / as a bass / as a pad").
3. Can models trained on VimSketch (whose Freesound references carry mixed per-file licences, possibly including NC) ship in a commercial-OK app? Weights-as-derivative is legally unsettled. Filtering references to CC0/CC-BY via Freesound API lookups would be the conservative route.
4. How much does a phoneme/syllable recogniser add for "tame" onomatopoeia ("ting", "wah", "doo")? Not studied in the instrument context. Delgado's results for drums suggest a lot [A44].
5. Do role/context priors (from the other tracks in the user's project) dominate acoustic cues in practice? This needs a user study with real projects.

---
### A2.12 Verified vs recalled (Part A1–A2)

**Verified from primary source [V]:**
- VocalSketch paper numbers and dataset contents (plus our own re-analysis [O])
- VocalImitationSet paper and data tables
- Greif et al. 2024 tables
- the Zhang thesis tables (Table 4.1 extraction is garbled; read with care)
- Kim & Pardo 2019 tables
- Vroom! paper basics
- QVIM site, baseline README and official result images
- MR20VI contents
- Patel & Iversen 2003
- Lemaitre 2016 PLoS
- SynthAssist features
- Dong et al. 2021 table
- Delgado 2022 table
- all GitHub/HF/Zenodo licences, dates and sizes listed in §3

**Secondary (abstract/metadata) [S]:** Lemaitre & Rocchesso 2014; Lemaitre 2016 JASA; Lemaitre 2017; Mehrabi 2017/2019; Friberg 2018; Helgason 2014; Marchetto & Peeters 2015; Traube & Lavoie 2008; Sundberg 1994; Proctor 2013; Belyk 2018; Bordonné 2020; Track Role Prediction; ComMU; MMM; MMT; Composer's Assistant; SampleMatch; Sketch2Sound; TRIA; Sketching With Your Voice; Bhattacharjee 2026 (numbers from the arXiv HTML via fetch); Aalto ensemble (Zenodo).

**Unverified / recalled [R]:**
- Stowell & Plumbley 2008
- SkAT-VG CMMR 2017 results; the 1,329-sample count in Marchetto & Peeters
- Japanese onomatopoeia-for-instrument studies
- a cappella instrument-imitation studies
- Humtap; the Tone Transfer instrument list
- CR-IMINET code availability
- VGGish weight licence
- AudioSet ontology licence
- ONNX exportability of EfficientAT/PANNs
- licence status of TRIA weights
- the GPL-incompatibility of MS-PL
- all "implication" rows marked [R]

---


---

## A3. Proposed label space and mapping to concrete presets

Tags in this section: **[V]** checked against a primary source or released data; **[C]** computed by the parent agent from released data or code (method given); **[R]** recalled, not checked; **[P]** design proposal. Cross-references such as "A1.2" or "B5.3" point to other sections of this document. In-text numbered citations use the per-part reference lists at the end: [A#] Part A1–A2, [B#] Parts B5/B7, [C#] Part B6, [D#] Parts A3–A4.

### A3.1 Design principles [P, grounded in V/C evidence]

1. **Commit coarse, suggest fine.**
   - **Humans do no better than this.** Listeners identify an imitated instrument at only about 35–45% top-1 in a 10-way choice. They do better at family level: about 51–59% against about 14–21% chance, depending on grouping. That comes from the VocalSketch re-analysis in A1.2 [A1][A2].
   - **An independent re-analysis agrees.** The parent agent used an 8-family grouping that keeps piano separate: 57.5% (imitator heard the recording) and 50.4% (imitator saw only the name), against 20.8% per-trial chance [C, D1].
   - **What the system should do:**
     - auto-commit at role or family level only;
     - offer a top-3 that spans families when unsure;
     - let musical context and the user's history break ties.
2. **Pick piano and guitar from context, not acoustics.** Their imitations are barely recognisable to humans (10-way accuracy 0.14 and 0.19 when the imitator heard the recording) [A1.2]. They should be chosen from role, genre and project context, or from the user's default for "plucky/keyboard" roles.
3. **Three label levels plus tags.**
   - **Levels:**
     - **Role:** bass / lead / pad / pluck-arp / FX / drums.
     - **Family:** about 15 classes, aligned with GM families.
     - **Preset:** a Strudel `s` name plus an `n` variant plus a default parameter bundle.
   - **Articulation and effect tags** sit beside the levels: vibrato, glide, staccato/legato, wah (formant sweep), growl, tremolo, fall/doit. They map to Strudel parameters, not to instrument identity.
   - **Syllables often encode articulation or effect rather than instrument.**
     - Sundberg found that musicians' nonsense syllables mark grouping and articulation [A26].
     - "Wah-wah" is by definition a vowel-quality spectral glide. Brass makes it with a harmon or plunger mute, electric instruments with a pedal [D2].
4. **Use the cues that survive imitation [A1.6]:**
   - **source type**, likely the strongest family cue [A17][A18]:
     - lip/tongue buzz suggests brass;
     - turbulence (breath, hiss) suggests flute, shaker or hats;
     - whistle suggests flute, piccolo or a sine lead;
     - voiced hum suggests organ, pad or soft lead;
     - clicks suggest percussion or plucks.
   - **onset class**, impulsive vs gradual only [A10];
   - **duration and decay** [A9][A24];
   - **brightness relative to the user's own vowel space** [A10];
   - **register relative to the user's range** [A28];
   - **syllable identity**, from a phoneme/syllable recogniser for tame onomatopoeia like "ting", "doo" or "bwa". Public datasets under-represent these, because imitators were told to avoid onomatopoeia [A1].
5. **Align with General MIDI.** That keeps MIDI export trivial and matches Strudel's `gm_*` names. GM Level 1 groups its 128 programs into 16 families of 8, from Piano 1–8 to Sound Effects 121–128 [D3].
6. **Keep the vocabulary open.** Every user pack and hosted library is tagged into the same role/family space (A3.9), so one ranker handles all sources.
7. **Licence-aware defaults.** Any default Auralize writes into code must resolve to a shippable source (B5.3, B6). For `gm_*` this means an explicit `n`, or a self-hosted vetted map.

### A3.2 What Strudel offers, in label-space terms [V; details in B5]

- **`gm_*`.** There are 125 keys in `packages/soundfonts/gm.mjs`, the 128 GM programs with programs 1–4 merged into `gm_piano`. Full table with licence-safe `n` per key: B5.3.5.
  - **Entries.** The arrays hold 870 entries: 868 unique names plus a duplicate and one empty string. Two names are typos that return 404: `gm_electric_bass_finger` n=1 and `gm_slap_bass_2` n=2. That leaves 866 loadable presets, 144.05 MB in total [B17] [C, D4].
  - **Variant choice.** `n` picks the variant: `round(n) mod len` [V, `superdough/util.mjs`]. With `n` omitted (`n=0`), JCLive plays for 66 keys, Aspirin for 37, FluidR3 for 19, Chaos for 2 and "Acoustic_Guitar" for 1 [B, C].
  - **Licence problem.** JCLive's embedded licence forbids commercial use (B5.3.3).
  - **So:** Auralize must always emit `.n(k)` that selects a FluidR3_GM (MIT) or GeneralUser GS variant, or host its own vetted map.
- **VCSL (CC0).** 128 names, of which 73 are pitched note-keyed maps and 55 are unpitched lists. Each map note has a single file, so there are no velocity layers; dynamics appear as separate names such as `xylophone_soft_pp` vs `xylophone_hard_ff` [C, D5].
  - Sampled key ranges per map, which feed the range-fit term (A3.5):

| Group | VCSL map | Sampled range |
|---|---|---|
| Woodwinds and free reeds | `sax` | G#1–E5 |
| | `saxello` | A#2–E5 |
| | `recorder_soprano_sus` | C4–C6 |
| | `recorder_alto_sus` | F3–E5 |
| | `recorder_tenor_sus` | C3–C5 |
| | `recorder_bass_sus` | F#2–E4 |
| | `ocarina` | A3–C#5 |
| | `ocarina_small` | A#4–B5 |
| | `harmonica` | C3–C6 |
| Mallets and bells | `glockenspiel` | G4–C7 |
| | `xylophone_*` | G3–C7 |
| | `marimba` | F1–C6 |
| | `vibraphone` | F2–E5 |
| | `tubularbells` | C3–E4 |
| | `tubularbells2` | C4–F5 |
| | `kalimba` | B2–B4 |
| | `kalimba2` | G1–C#6 |
| Plucked strings | `harp` | E1–F7 |
| | `folkharp` | C1–G#5 |
| | `strumstick` | D2–A4 |
| | `dantranh` | B1–B4 |
| Keyboards and organs | `steinway` | A#0–G#7 |
| | `kawai` | C0–C7 |
| | `pipeorgan_loud` | C1–C6 |
| | `organ_full` | C1–E5 |

- **Piano.** `piano` is Salamander Grand V3, CC BY 3.0, with Alexander Holm credited. Strudel maps only the v8 velocity layer, sampled every minor third from A0 to C8 [B8] [V].
- **Drums.**
  - `tidal-drum-machines`: 683 keys over 71 bank prefixes in the JSON, and 66 machine aliases. The types are bd, sd, hh, oh, cp, rim, lt, mt, ht, cr, rd, sh, cb, tb, perc, misc and fx. **No licence or provenance** [B10].
  - `uzu-drumkit`: 16 types, Unlicense [B11].
  - `mridangam`: 13 strokes, CC BY-SA [B13].
  - Dirt-Samples: 218 names, provenance "largely unknown" [B14].
- **Synths** (superdough code, AGPL; no sample-licence issue). These are the cleanest defaults for synth bass, leads, pads and FX:
  - oscillators: `sine`/`sin`, `square`/`sqr`, `triangle`/`tri`, `sawtooth`/`saw`, `supersaw`, `pulse`, `user`, `one`
  - other generators: `sbd`, `bytebeat`
  - noise: `white`, `pink`, `brown`, `crackle`
  - ZzFX: `zzfx`, `z_*`
  - wavetables: `wt_*`. Note that `wt_digital` has no licence and `wt_vgame` is AKWF CC0 [B12].
- **Articulation and effect controls** in `packages/core/controls.mjs` [V]:

| Kind | Controls |
|---|---|
| Envelope and level | `attack`, `decay`, `sustain`, `release`; `clip`/`legato`; `velocity` (gain only, B5.4.5); `gain` |
| Filters | `lpf` (+`resonance`, `lpenv`, `lpattack`…), `hpf`, `bpf` (+`bpenv`); `vowel` (formant filter) |
| Pitch modulation | vibrato `vib`/`vibmod`; pitch envelope `penv`, `pattack`, `pdecay`, `prelease`, `pcurve` |
| FM and voicing | `fm`/`fmi`, `fmh`, `fmenv`; `detune`, `unison`, `spread` |
| Effects | `tremolo`, `distort`, `shape`, `crush`, `room`, `delay` |
| Sample playback | `loop`, `loopBegin`, `begin`, `end`, `speed` |

### A3.3 Level 1: roles [P]

| Role | Typical evidence in a take | Prior / context notes |
|---|---|---|
| **bass** | Low for *this user* (e.g. take median F0 below the user's 25th-percentile F0); notes ≤ 1 beat; root-like leaps (4ths, 5ths, octaves); repeats per bar; voiced plosive + nasal syllables ("dum", "doo", "bm") | Is there already a bass track? Is the track named "bass"? Pitch-range zones alone beat the majority class by about 15 points on pop instrumentation (57.1% vs 42.5%) [A50]. Role from single-track MIDI or audio reaches 84–87% on ComMU [A48] (CC BY-NC-SA data, research only) |
| **lead / melody** | Mid–high for the user; stepwise contour; varied rhythm | Default when nothing else fires |
| **pad / sustain** | Very long notes (≥ 1 bar), fade-in onsets without consonants ("mmm", "ooh"), steady loudness | One voice cannot sing chords; "chordify" would be a separate feature |
| **pluck / arp** | Short, impulsive notes with fast decay ("plink", "tik", "ding"); repeated 8th/16th figures | Overlaps keys, mallets, guitar and pizz; decide by register and context |
| **fx** | Big glides ("peeow", "zoom"), noise bursts ("kssh"), unstable pitch | |
| **drums** | Unpitched beatbox syllables | Separate pipeline; user-calibrated classifiers do much better: 0.83–0.90 vs 0.725 user-agnostic [A44] |

### A3.4 Level 2: families, cue hypotheses and Strudel presets [P; cue evidence A1.6]

"Cues" are working hypotheses to validate in E1/E2 (A4). Each row names the **source type** where relevant, since it is the most robust cue class [A17].

| # | Family (GM programs) | Cue hypotheses | Strudel built-ins (`gm_*`; licence-safe `n` in B5.3.5) | VCSL / synth built-ins | Default tags / params |
|---|---|---|---|---|---|
| F1 | **Keys**: piano, e-piano, harpsichord, clav (1–8) | Impulsive onset, natural decay ("plink", "dong", "bing"); EP: soft round "dow"; clav: "wacka"/"chk". **Weak acoustic identifiability: rely on context** | `gm_piano`, `gm_epiano1`, `gm_epiano2`, `gm_harpsichord`, `gm_clavinet` | `piano` (Salamander), `steinway`, `kawai`, `piano1`, `fmpiano`, `clavisynth` | clip 1, release 0.3–1 |
| F2 | **Mallets and bells** (9–16, 109, 113, 115) | Impulsive, high, "ting"/"ding"/"tink" (/t d/ + /i/); "-ng" tail means long decay; woody "tok" suggests marimba/xylophone; sustained "ding" with amplitude tremolo suggests vibes; low "dong" suggests tubular bells | `gm_glockenspiel`, `gm_celesta`, `gm_music_box`, `gm_vibraphone`, `gm_marimba`, `gm_xylophone`, `gm_tubular_bells`, `gm_dulcimer`, `gm_kalimba`, `gm_tinkle_bell`, `gm_steel_drums` | `glockenspiel`, `vibraphone(_soft/_bowed)`, `marimba`, `xylophone_*`, `tubularbells(2)`, `handchimes`, `handbells`, `kalimba…kalimba5`, `balafon*`, `wineglass*`, `belltree`, `marktrees` | let ring; +12/+24 for glock, celesta, music box |
| F3 | **Organ and free reeds** (17–24) | Voiced hum or steady "ooo" with flat loudness, abrupt on/off; harmonica: breathy, bends, hand-wah; accordion: nasal reedy "eee" | `gm_drawbar_organ`, `gm_percussive_organ`, `gm_rock_organ`, `gm_church_organ`, `gm_reed_organ`, `gm_accordion`, `gm_harmonica`, `gm_bandoneon` | `organ_4inch/8inch/full`, `pipeorgan_loud/quiet(_pedal)`, `harmonica(_soft/_vib)`, `super64(_acc/_vib)` | `vib` for harmonica |
| F4 | **Guitar and plucked** (25–32, 47, 105–108) | Impulsive "twang"/"dang"/"dun" with nasal decay; strum "chk-a-chk"; muted: very short "chk"; distortion: buzzy growl "bzzz", "neeow" bends; sitar: nasal "twaang"; harp: arpeggios. **Guitar barely identifiable acoustically: use context** | `gm_acoustic_guitar_nylon/steel`, `gm_electric_guitar_jazz/clean/muted`, `gm_overdriven_guitar`, `gm_distortion_guitar`, `gm_guitar_harmonics`, `gm_orchestral_harp`, `gm_banjo`, `gm_sitar`, `gm_shamisen`, `gm_koto` | `harp`, `folkharp`, `strumstick`, `dantranh(_tremolo/_vibrato)`, `psaltery_pluck` | wah tag: `bpf`/`lpf` modulation |
| F5 | **Bass** (33–40 + synth) | Low for the user; "doo"/"dum"/"bm"/"bom"; upright: soft decaying "doom", walking quarters; pick: brighter "dak"; slap: "thup"/"pop"; fretless: "mwah" slides; synth bass: sustained buzz "bwow"/"wub"/"zzz", glides, filter-vowel sweeps; sub: pure low "oom" | `gm_acoustic_bass`, `gm_electric_bass_finger`, `gm_electric_bass_pick`, `gm_fretless_bass`, `gm_slap_bass_1/2`, `gm_synth_bass_1/2`, `gm_lead_8_bass_lead` | `sawtooth`/`square`/`supersaw` + `lpf` + `lpenv`; `sine` (sub) | transpose into E1–G3; glide via pitch slides |
| F6 | **Bowed strings, solo** (41–45, 111) | Voiced legato ("nyaa", "naa", "mmm"), swells, vibrato, portamento; violin high, cello/viola mid-low; tremolo: rolled "rrrr". **Collapses when imitators work from a name only (0.31)** [A1.2] | `gm_violin`, `gm_viola`, `gm_cello`, `gm_contrabass`, `gm_fiddle`, `gm_tremolo_strings` | `psaltery_bow` | `attack` 0.05–0.2, `vib` |
| F7 | **Ensemble / orchestral** (46, 48–52, 56) | Long swells from silence suggest ensemble; pizz: short "pip"/"plip"; "BWAH!" stab suggests orchestra hit | `gm_string_ensemble_1/2`, `gm_synth_strings_1/2`, `gm_pizzicato_strings`, `gm_orchestra_hit`, `gm_timpani` | `timpani*` (unpitched lists) | slow `attack` |
| F8 | **Brass** (57–64) | **Lip buzz (myoelastic)**: "bwaa", "pah", "ba-da"; bright, loud, marcato; falls and doits; trombone slides; tuba "oom-pah"; horn mellow "oh"; muted: thin nasal or "wah-wah"; section: short "BAP!" stabs | `gm_trumpet`, `gm_trombone`, `gm_tuba`, `gm_muted_trumpet`, `gm_french_horn`, `gm_brass_section`, `gm_synth_brass_1/2` | – | fall via pitch envelope |
| F9 | **Reeds** (65–72, 110, 112) | Sax: "doo-dah"/"dwee", bends, growl, breathy subtone, vibrato; clarinet: hollow "oo"; oboe: thin nasal "nee"; bassoon: low staccato "bup". **Confused with brass about 22–28%** [A1.2] | `gm_soprano/alto/tenor/baritone_sax`, `gm_clarinet`, `gm_oboe`, `gm_english_horn`, `gm_bassoon`, `gm_shanai`, `gm_bagpipe` | `sax(_stacc/_vib)`, `saxello(_stacc/_vib)` | `vib`; growl: `distort`/`shape` |
| F10 | **Flutes and pipes** (73–80) | **Whistle** (near-sinusoidal, high; more pitch-accurate than singing [A28]) suggests flute, piccolo, whistle, ocarina or recorder; **breathy turbulence** "hoo"/"foo" suggests pan flute, shakuhachi or blown bottle; tongued "tu-tu" suggests staccato flute | `gm_flute`, `gm_piccolo`, `gm_recorder`, `gm_pan_flute`, `gm_blown_bottle`, `gm_shakuhachi`, `gm_whistle`, `gm_ocarina` | `recorder_{soprano,alto,tenor,bass}_{stacc,vib,sus}`, `ocarina(_vib)`, `ocarina_small(_stacc)` | `vib` |
| F11 | **Voice and choir** (53–55, 86, 92) | Sung vowels ("aah", "ooh", "la") with clear formants. Chosen when the user wants a vocal timbre in Perform mode; otherwise Replicate mode fits | `gm_choir_aahs`, `gm_voice_oohs`, `gm_synth_choir`, `gm_lead_6_voice`, `gm_pad_choir` | synth + `vowel` | |
| F12 | **Synth lead** (81–88 + oscillators) | Steady, no natural decay; glides ("weee"); hollow "oo-oo" suggests square; buzzy "eee"/"zzz" suggests saw; chiptune "bip-bip" | `gm_lead_1_square` … `gm_lead_7_fifths` | `square`, `sawtooth`, `triangle`, `pulse`, `supersaw`, FM, `z_*` | `lpf`, `vib`, `detune`/`unison` |
| F13 | **Synth pad / atmosphere** (89–100) | Very long notes, fade-in onsets, steady or slowly evolving | `gm_pad_*`, `gm_fx_atmosphere`, `gm_fx_soundtrack`, `gm_fx_crystal`, `gm_fx_echoes` | `supersaw`/`sawtooth` + slow `attack`, long `release`, `lpf` | `attack` 0.3–1, `release` 1–3, `room` |
| F14 | **FX** (97–104, 120–128) | "pew", "zoom", "whoosh", "kssh"; sweeps; noise | `gm_fx_sci_fi`, `gm_fx_goblins`, `gm_fx_brightness`, `gm_fx_rain`, `gm_reverse_cymbal`, `gm_seashore`, `gm_bird_tweet`, `gm_telephone`, `gm_helicopter`, `gm_applause`, `gm_gunshot`, `gm_breath_noise`, `gm_guitar_fret_noise` | `siren`, `trainwhistle`, `ballwhistle`, `flexatone`, `vibraslap`, `ratchet`; noise + `penv`; `zzfx` | |
| F15 | **Drums and percussion** (unpitched; 114, 116–119) | Beatbox: kick "b"/"boom", snare "pf"/"psh"/"k", hats "ts"/"t", open hat "tss" (conventions per [A44]; per-user) | `gm_taiko_drum`, `gm_melodic_tom`, `gm_synth_drum`, `gm_woodblock`, `gm_agogo` | **Clean:** `uzu-drumkit` (Unlicense), VCSL percussion (CC0), `sbd` synth kick. **Licence unknown:** `bank("RolandTR808")` etc. (tidal-drum-machines), Dirt-Samples | separate pipeline |

**Your five examples** [P; cue rationale validated against A1 where possible]:

| Vocalisation | Most plausible family | Within-family choice | Top-3 alternates |
|---|---|---|---|
| "doo-doo-doo", low | **F5 bass** (role = bass) | Upright or finger bass (`gm_acoustic_bass:n1`, `gm_electric_bass_finger:n3`) if soft-decaying; synth bass (`sawtooth`+`lpf`+`lpenv`, or `gm_synth_bass_1:n1`) if sustained or buzzy, or in an electronic project | F8 tuba (legato "oom-pah"), F6/F7 cello or pizz |
| whistle | **F10 flutes** (whistle source type) | `gm_flute:n2` mid register; `gm_piccolo:n2` / `gm_whistle:n0` very high; VCSL `recorder_*` / `ocarina` for simple tunes | F12 sine/square lead; F2 glockenspiel if staccato |
| "bwaaa" | **F8 brass** (lip buzz + /b/ + open /a/) | `gm_trumpet:n0` mid-high; `gm_trombone:n2` low with slides; `gm_brass_section:n3` for stabs; `gm_synth_brass_1:n1` in synth context | F9 sax (bends, growl); F12 saw lead or growl bass |
| "ting ting" | **F2 mallets/bells** (impulsive /t/ + /i/ + "-ng" ring) | VCSL `glockenspiel` (CC0), `gm_celesta:n3`, `gm_music_box:n3`; `vibraphone` if sustained; if unpitched, VCSL `triangles` / `fingercymbal` | F1 piano high; F4 guitar harmonics; `kalimba` |
| "wah-wah" | **Effect tag (formant sweep)** on a host family | Muted brass (`gm_muted_trumpet:n3`) if brassy mid-high; wah guitar (`gm_electric_guitar_clean:n2` + modulated `bpf`/`lpf`) for funk rhythm; filter-envelope synth (`sawtooth` + `lpenv`, or `vowel`) in electronic context | harmonica (hand-wah) |

### A3.5 Within-family preset choice [P]

Score each candidate preset *p* in the chosen family on six terms.

1. **Range fit after the best octave shift.** Choose *k* ∈ {−3…+3} octaves to minimise the share of notes outside p's idiomatic range, plus a penalty λ|k|. Sources for the range, in order of preference:
   - The sampled ranges above [C].
   - Typical sounding ranges [R]:

| Instrument | Typical sounding range |
|---|---|
| Flute | C4–C7 |
| Piccolo | D5–C8 |
| Clarinet | D3–B♭6 |
| Oboe | B♭3–A6 |
| Bassoon | B♭1–E5 |
| Trumpet | E3–B♭5 |
| Horn | B1–F5 |
| Trombone | E2–F5 |
| Tuba | D1–F4 |
| Violin | G3–A7 |
| Cello | C2–A5 |
| Contrabass and bass guitar | E1–G4 |
| Guitar | E2–E6 |

   - Better still, per-program percentile ranges computed from Lakh MIDI (A4.7).
2. **Articulation match.**
   - Staccato points to pizz, marimba or muted.
   - Legato with vibrato points to arco strings, sax or flute.
   - Long fades point to pads.
3. **Style prior** from project tempo, genre and existing tracks.
4. **Licence class.** Order: CC0/MIT/Unlicense, then CC BY, then CC BY-SA, then "unknown". Unknown sources are never a default.
5. **Availability.** Is it installed, cached or hosted?
6. **Per-user preference bias.**

### A3.6 Default preset per family, licence-aware [P, combining B5 and B6]

| Family | Built-in default, licence-safe | Hosted upgrade (B6 Tier A/B) | Gap / fallback |
|---|---|---|---|
| F1 Keys | `piano` (Salamander v8, CC BY 3.0) or VCSL `steinway`/`kawai` (CC0); EP: `gm_epiano1:n1` (FluidR3) / VCSL `fmpiano`; `gm_harpsichord:n1`; `gm_clavinet:n1` | Full Salamander V3 (16 layers, CC BY 3.0); VCSL Keys (CC0); Upright Piano KW (CC0); Greg Sullivan EPs (CC BY 3.0 [S]) | Rhodes (jRhodes not hostable) → FM EP or GM banks; clavinet: GM banks |
| F2 Mallets | VCSL `glockenspiel`, `vibraphone`, `marimba`, `xylophone_*`, `tubularbells`, `kalimba*` (CC0); `gm_celesta:n3`, `gm_music_box:n3` | VSCO-2 CE mallets (CC0) | Celesta, music box → GM banks (FluidR3 / MS Basic) |
| F3 Organ | VCSL `organ_*`, `pipeorgan_*`, `harmonica*` (CC0); `gm_drawbar_organ:n3`, `gm_accordion:n1` | FreePats organ emulations and Button Accordion (CC0) | – |
| F4 Guitar | `gm_acoustic_guitar_nylon:n3`, `gm_acoustic_guitar_steel:n3` (avoid n=0 "Acoustic_Guitar", a possible sample-CD rip), `gm_electric_guitar_clean:n2`, `gm_electric_guitar_muted:n7`, `gm_overdriven_guitar:n0`, `gm_distortion_guitar:n0` | FreePats Spanish classical and FSBS electric guitars (CC0); Karoryfer guitars (CC0) | Muted and harmonics: partial |
| F5 Bass | Superdough synth bass (no sample licence); `gm_acoustic_bass:n1`, `gm_electric_bass_finger:n3` (GU; n=1 is broken), `gm_electric_bass_pick:n1`, `gm_synth_bass_1:n1`, `gm_slap_bass_1:n2` | Karoryfer basses (CC0); FreePats Bass Guitar YR and synth basses (CC0) | `gm_fretless_bass` has no clean variant → Karoryfer Ergo or finger bass; slap bass: GM banks |
| F6 Bowed solo | `gm_violin:n3`, `gm_viola:n1`, `gm_cello:n1`, `gm_contrabass:n2` (GU), `gm_fiddle:n3` | VSCO-2 CE strings (CC0); Karoryfer x Bigcat cello (CC0); TinySOL (CC BY 4.0) | – |
| F7 Ensemble | `gm_string_ensemble_1:n2`, `gm_pizzicato_strings:n2`, `gm_tremolo_strings:n2` (GU), `gm_timpani:n2`; VCSL `timpani*` | VSCO-2 CE sections (CC0) | Orchestra hit: build from VSCO-2 |
| F8 Brass | `gm_trumpet:n0`, `gm_trombone:n2`, `gm_tuba:n0`, `gm_french_horn:n1`, `gm_muted_trumpet:n3`, `gm_brass_section:n3`, `gm_synth_brass_1:n1` (all FluidR3) | VSCO-2 CE brass (CC0); Karoryfer War Tuba (CC0) | Muted trumpet: GM banks |
| F9 Reeds | VCSL `sax*`, `saxello*` (CC0); `gm_alto_sax:n2`, `gm_tenor_sax:n3` (GU), `gm_soprano_sax:n3`, `gm_baritone_sax:n3`, `gm_clarinet:n3`, `gm_oboe:n2`, `gm_bassoon:n1`, `gm_english_horn:n2` | VSCO-2 CE woodwinds (CC0); Karoryfer Bear Sax and Weresax (CC0); MTG Solo Sax (CC BY 4.0 [S]) | English horn: GM banks |
| F10 Flutes | VCSL `recorder_*`, `ocarina*` (CC0); `gm_flute:n2`, `gm_piccolo:n2`, `gm_pan_flute:n1`, `gm_whistle:n0`, `gm_ocarina:n0`, `gm_shakuhachi:n1` | VSCO-2 CE flute and piccolo (CC0); Ixox Flute (CC BY 4.0 [S]) | Pan flute, shakuhachi, whistle: GM banks or sine + breath-noise synth |
| F11 Voice | `gm_choir_aahs:n2` (avoid n=5, 7, 8 = E-mu "Soul Ahhs"), `gm_voice_oohs:n2`, `gm_synth_choir:n2` | – (no clean acoustic choir found) | GM banks (FluidR3 / MS Basic choir); FreePats synth choir pad (CC0) |
| F12 Synth lead | Superdough oscillators / FM; `gm_lead_*` at FluidR3 / GU `n` | FreePats synth leads (CC0) | – |
| F13 Pad | Superdough supersaw/saw with slow ADSR; `gm_pad_*` at FluidR3 / GU `n` | FreePats pads (CC0) | – |
| F14 FX | Superdough noise + `penv`; `gm_fx_sci_fi:n0`, `gm_fx_goblins:n0`; VCSL FX (CC0) | Sonic Pi samples (CC0); curated Freesound CC0 / CC BY | – |
| F15 Drums | `uzu-drumkit` (Unlicense), VCSL percussion (CC0), `sbd` | Karoryfer kits and Virtuosity Drums (CC0); DrumGizmo / MuldjordKit (CC BY 4.0) | Classic drum-machine sounds: synthesise. tidal-drum-machines and Dirt-Samples are licence-unknown: opt-in only, never bundled |

### A3.7 Register normalisation and octave placement [P; evidence A1.5]

- **Why it is needed.** Sung pitch is biased toward each person's habitual pitch, and whistling is more precise [A28]. So:
  - judge the **role** from register relative to the user's range;
  - set the **output octave** from role and preset range, not from sung pitch.
- **Calibration options:**
  - (a) a 20-second calibration: lowest and highest comfortable sung note, plus a spoken phrase for habitual pitch;
  - (b) a running percentile over the user's own takes;
  - (c) population defaults, zero-shot. Rough adult singing ranges run from E2–E4 for basses to C4–C6 for sopranos [R].
- **Whistles** sit far above singing range, roughly 0.5–3+ kHz [R]. Detect them by source type, not by "very high melody".
- **Code output.** The chosen octave shift is written explicitly into the generated `note(...)` values, which keeps the code the source of truth.

### A3.8 Scoring and learning model [P]

```
s(p) = w_ac·log P_ac(fam(p) | take)      # cue features ⊕ render-and-compare similarity ⊕ optional CLAP
     + w_role·log P(role(p) | reg_norm, rhythm, context)
     + w_fit·rangefit(p, notes)          # best octave shift (A3.5)
     + w_sty·log P(p | genre/style, other tracks)
     + w_art·artic_match(p, tags)
     + b_user(p) + b_user(fam(p))        # learned per-user biases
```

1. **Route the take.** An AudioSet tagger (e.g. CED-tiny ONNX, Apache-2.0 weights, about 25 ms per 10 s on the target laptop [A58][A68]) labels it hum, whistle, beatbox or sung syllables.
2. **Extract cue features** (A1.6), including a small syllable/phoneme recogniser.
3. **Render-and-compare.** Fork A proposed the same thing independently [A §4].
   - **Method.** Render the transcribed notes with each candidate preset. Embed the take and each render with an imitation↔sound encoder and use cosine similarity. It works unchanged for user packs.
   - **Evidence.** Off-the-shelf AudioSet embeddings already give MRR 0.30–0.46 without imitation training [A33][A34]. A contrastively fine-tuned dual MobileNet reaches 0.631 on coarse VimSketch [A34]. The published QBV checkpoints have **no licence** [A34], so the encoder would have to be trained ourselves; see the open questions on training-data licences.
   - **Feasibility [V].** Strudel has an offline renderer, `renderPatternAudio(pattern, cps, begin, end, sampleRate, maxPolyphony, multiChannelOrbits, downloadName)` in `packages/webaudio/webaudio.mjs` [D6].
     - It uses an `OfflineAudioContext` and renders in 1-cycle chunks; the chunking landed 2026-08-04 (`0a0afcf73f`) and a Firefox fix 2026-08-13.
     - As shipped, it swaps the global audio context and triggers a WAV download. Auralize needs a variant that returns the `AudioBuffer` and runs in a hidden renderer window, so playback is undisturbed. (Inference: `OfflineAudioContext` is a main-thread API, so it cannot run in a Web Worker.)
4. **Zero-shot CLAP.** Text embeddings for every preset or family are precomputed; the q8 audio encoder (34 MB) runs about 63 ms per 10 s [A55][A56][A68]. **Its accuracy on imitations is unknown; measure it before trusting it (A4.2).**
5. **Fuse.**
   - **Zero-shot:** hand-set weights.
   - **Later:** fit the weights on E1 data with a small CPU ranking model (logistic or pairwise hinge).
6. **Present a diverse top-3.** Pick the arg-max, then re-rank the rest as `s(p) − μ·[fam(p) already shown]`.
   - Auto-commit only above a calibrated confidence threshold, e.g. one tuned to 90% precision on E1.
   - Otherwise preselect top-1 and show the chips.
7. **Personalise from corrections.**
   - **Feedback signals**, weakest to strongest:
     - accept without change: weak positive;
     - swap to suggestion #2 or #3: strong positive for the pick, negative for the reject;
     - browse and pick something else: strongest signal;
     - an optional "not like this" re-imitation, which beats labelling the wrong result as a negative [A33].
   - **Update rules**, any of:
     - online logistic updates of `b_user`;
     - a Dirichlet-smoothed count model per cue cluster, `P_u(f|k) = (n_ukf + β·P_glob(f|k)) / (n_uk + β)`;
     - a kNN over the user's own labelled takes, blended in with weight n/(n+n₀).
   - **Precedents:** user-based models beat user-agnostic ones for vocal percussion (0.83–0.90 vs 0.725 [A44]), and SynthAssist re-weights features from relevance feedback [A41].
8. **Explain.** Show cue chips ("low register", "lip buzz", "whistle", "long decay") and a short cheat-sheet ("say *bwaa* for brass, whistle for flute"). This turns syllables into a learnable soft control vocabulary, like tabla bols [A24] or scat syllables [A26].

### A3.9 Mapping user packs and hosted libraries into the label space [P]

- **SF2/SF3/DLS.** Use the preset's GM bank/program when present, which gives family directly. Otherwise parse preset names with a keyword lexicon ("bass", "pad", "brass", "str", "flute", …).
- **SFZ / DecentSampler.** Group and file names plus key ranges.
- **WAV folders.** Folder names, f0 per file and key range.
- **Fallback.** Auto-tag a rendered C-major test phrase with an instrument tagger, or with the retrieval embedding.
- **Storage.** Write `{role, family, range, style, licence}` into the pack's sidecar (B7.4).

---

## A4. Evaluation design

### A4.1 What to measure [P]

1. **Family and role accuracy versus the imitator's intent:** top-1, top-3, macro (balanced) accuracy, MRR over the family ranking, and confusion matrices.
2. **Preset-level plausible@1 and plausible@3** against an *acceptable set* defined by listener ratings (A4.4). Many presets are legitimately plausible for one take.
3. **Calibration:** ECE of the top-1 probability, and coverage at a fixed precision (the share auto-committed at ≥ 90% precision).
4. **Personalisation curve:** accuracy after k = 0, 1, 3, 5, 10 corrections, replayed chronologically per participant.
5. **Human ceiling and agreement:** human family identification on the same takes, Cohen's κ between system and humans, and system accuracy as a fraction of human accuracy.
6. **Robustness slices:**
   - mic type: built-in laptop, headset or phone;
   - measured SNR;
   - voice range;
   - musical experience;
   - first language, since onomatopoeia conventions differ;
   - take length.

### A4.2 E0: offline benchmark on existing data (first, cheap) [P on V data]

- **Same-trials protocol** [A §2.7]. VocalSketch's `identifications.csv` stores the 9 distractor IDs each human saw [V].
  - Run every scorer on exactly those 10-way trials: descriptor rules, CLAP text and audio, render-and-compare, QBV encoders.
  - Report instrument- and family-level accuracy against humans: 0.45 / 0.35 instrument level, and 0.59 / 0.51 family level on Fork A's 7-family grouping.
  - The 403 name-prompted acoustic-instrument imitations in set 1 are the closest public stand-in for Perform mode [A1][A2]. Set 2 adds 401 more acoustic-instrument imitations, but all are recording-prompted [C: counted from `vocal_imitaitons_set2.csv`, a filename misspelt upstream].
- **VocalImitationSet music subset:** 65 AudioSet music classes and 1,247 vetted imitations from 236 participants, with expert 0–100 quality ratings [A4] [C, D7]. Map classes to F1–F15 and report family top-1/top-3.
- **Fine-grained VocalImitationSet:** 763 imitations of 108 classes with several references per class. It tests generalisation across recordings of the same instrument [D8].
- **Protocol:**
  - participant-disjoint folds;
  - 95% bootstrap CIs resampled over participants;
  - never tune on the test participants. QVIM dev-set "wins" of 0.96 MRR collapsed to 0.21–0.34 on eval [A35].
- **Caveat.** These are single notes or short gestures recorded under "avoid onomatopoeia" instructions, not melodic phrases. E0 under-tests syllable cues and context.

### A4.3 E1: prompted-imitation corpus ("Auralize-Imitate"), the main benchmark [P]

The biggest gap Fork A found is that no public dataset has people voicing **melodies** for an **intended instrument** [A §5].

- **Participants and setup:**
  - 30–40 amateurs, balanced across voice types, genders and several first languages.
  - Own laptops or headsets, own rooms.
  - A browser recorder built on jsPsych (MIT; last push 2026-09-28) [D9], with a count-in at a fixed project tempo, matching the app.
- **Consent:** CC BY 4.0 release, so the corpus can be used for training and published as a benchmark.
- **Stimuli:** about 24 target presets, about 2 per family F1–F14, rendered by Strudel itself, so the ground truth is exact. Each is crossed with three phrase types: bass riff, lead melody, sustained line.
- **Conditions** (within-subject, counterbalanced). They mirror VocalSketch's `stimulus_type` design (recording vs label) [V]:
  - **C1, audio-prompted:** hear the instrument play the phrase, then imitate it.
  - **C2, name-prompted:** "play this melody as a *trumpet*", with a neutral sine guide for the notes.
  - **C3, free choice:** pick any family, perform your own phrase, and state the intended instrument.
- **Load:** about 40 takes per participant (20–25 min), so about 1,200–1,600 takes in total.
- **Power:**
  - At p ≈ 0.6, 40 takes per participant and an assumed ICC of 0.05, the design effect is ≈ 3. With 1,200 takes the effective n is ≈ 400, so the 95% CI half-width is about ±4.8 pp overall and ±10–15 pp per family.
  - Compare systems on the same takes with McNemar tests.
  - Analyse with a mixed-effects logistic model: random intercepts for participant and target preset; fixed effects for condition, family and mic type.
- **Also collect:** a 20-second range calibration, per-take self-rated satisfaction (as VocalSketch did), and a background survey.

### A4.4 E2: perceptual plausibility ratings [P]

- **Stimuli per test take:** the take, then the transcribed phrase rendered with four presets, loudness-matched and in random order:
  - (a) the system's top-1;
  - (b) the intended preset;
  - (c) a random preset with the same role but a different family;
  - (d) an anchor with a different role and family.
- **Question:** "How well does this instrument fit what the person was imitating?" Two equivalent formats:
  - ACR 1–5 (ITU-T P.800 style) [D10];
  - a 0–100 slider on a multi-stimulus page, MUSHRA-like but without a hidden reference (ITU-R BS.1534) [D11].
- **Pairwise alternative:** "which fits better?", analysed with Bradley–Terry (`choix`, MIT) [D12].
- **Tools:**
  - webMUSHRA: Fraunhofer licence with redistribution conditions, including making source available for binary redistributions; GitHub reports NOASSERTION; last push 2026-05-20 [D13];
  - BeaqleJS: GPL-3.0, last push 2019 [D14].
- **Raters and checks:**
  - at least 5 raters per take; for example 200 takes × 4 renders × 5 = 4,000 judgements, about 20 raters × 30 min;
  - a headphone screen (Woods et al. 2017, *Atten. Percept. Psychophys.* 79:2064–2072; code BSD-2-Clause) [D15];
  - anchor-based attention checks.
- **Analysis:**
  - cumulative-link mixed models (R `ordinal`, GPL-2|3) [D16];
  - participant-bootstrap CIs;
  - the win rate of system top-1 against the intended preset. Near 50% means the system's choices are as plausible as the imitator's own intent.
- **Acceptable set:** presets with mean ≥ 3.5/5, or win rate ≥ 0.4 against the intended preset. This feeds plausible@k.

### A4.5 E3: human ceiling on E1 takes [P]

- Listeners hear the takes alone and choose one of the 15 families, with a confidence rating.
- This replicates VocalSketch's identification task in our label space.
- It yields the human top-1 per family, κ between system and humans, and the takes on which humans disagree. Those should be shown as a top-3 rather than auto-committed.

### A4.6 E4: in-app ecological metrics (opt-in, local logging) [P]

- Top-1 acceptance rate.
- Share of picks taken from the top-3 versus browsing.
- Time to accept, and swaps per take.
- An A/B comparison of context priors and personalisation among consenting beta users.

### A4.7 Datasets that could serve (licences as stated by source)

| Dataset | Use here | Licence (source) | Date | Size | Notes |
|---|---|---|---|---|---|
| VocalSketch v1.0.4 (Zenodo 13862) | E0 + human ceiling | CC BY 4.0 (Zenodo) [V] | 2015-01-09 | 2.0 GB | 40 acoustic-instrument concepts: 403 label-prompted + 400 recording-prompted included imitations from 123 participants in set 1 [C]; human 10-way identifications [V] |
| VocalSketch v1.1.2 (Zenodo 1251982 / GitHub) | adds set 2 (401 more acoustic-instrument imitations, all recording-prompted [C]) | Zenodo "other-open"; no GitHub licence file [V] | 2018-05-23 | 4.6 GB | References redistributed for all but "everyday" [V] |
| VocalImitationSet v1.1.3 (Zenodo 1340763) | E0 | CC BY 4.0 [V]. References are Freesound clips with per-file licences (credit CSV, no licence column) [V] | 2018-08-06 | 7.6 GB | 5,601 vetted imitations, 302 classes; 65 music classes / 1,247 imitations [C] |
| Fine-grained VIS (Zenodo 3538534) | E0 generalisation | CC BY 4.0 [V] | 2019-11-12 | 419 MB | 763 imitations, 108 classes |
| VimSketch (Zenodo 2596911) | train or eval QBV encoders | CC BY 4.0 [V] | 2019-03-18 | 4.5 GB | VocalSketch + VIS |
| MR20VI (QVIM 2025 DEV/EVAL, Zenodo 17453307) | QBV sanity check (no instruments) | CC BY-SA 4.0 [A36] | 2025-10-27 | 240 + 210 MB | 20 SFX classes |
| Lemaitre PLoS imitations (Zenodo 57468) | cue-fidelity studies | CC0 [A9] | 2016 | 146 MB | 32 product/interaction sounds |
| Mehrabi 2017 data (Zenodo 1215802) | pitch/loudness/centroid fidelity | CC BY 4.0 [A13] | 2017 | 21 MB | 19 musicians, 44 stimuli |
| AVP (Zenodo 5036529) | drum branch, per-user calibration | CC BY 4.0 [V] | 2021-06-28 | 231 MB | 28 participants, 9,778 boxemes [A44] |
| MTG-QBH (Zenodo 1290712) | melody robustness, laptop-mic singing | CC BY 4.0 (Zenodo record) [V] | 2012-11-13 | 223 MB | 118 a cappella queries, basic laptop mic, no post-processing [V] |
| MLEnd Hums & Whistles (Kaggle) | hum vs whistle; amateur melodies | Kaggle licence field "Unknown" [V]: evaluation only once clarified | 2022-04-22 (v8) | ≈ 12–16.5 GB | 8 songs, 235 interpreters [V] |
| HumTrans (HF dadinghh2/HumTrans) | humming transcription robustness | **CC BY-NC 4.0** [V], research/eval only | 2023-09-26 | 14.7 GB | 56.22 h, 10 music students |
| vocadito (Zenodo 5578807) | f0/note robustness across devices | CC BY 4.0 [V] | 2021-10-11 | 58.5 MB | 40 solo-singing excerpts, 7 languages |
| Lakh MIDI v0.1 | role and program priors, per-program pitch ranges | "distributed with a CC-BY 4.0 license" [V]. The MIDI files are crowd transcriptions, so use derived statistics only | – | 176,581 files (LMD-matched 45,129) [V] | P(program ∣ register percentile, note density, role) |
| Slakh2100 (Zenodo 4599666) / BabySlakh (4603870) | context-role models | CC BY 4.0 [V] | 2019-10-20 | 104 GB / 0.88 GB | Rendered from Lakh MIDI |
| ComMU | role labels (bass / pad / riff / melody…) | **CC BY-NC-SA 4.0** [A49], research only | 2023 | – | Track-role baseline 84–87% [A48] |
| NSynth / TinySOL / Good-sounds | reference timbres for prompts or auto-tagging | CC BY 4.0 [C59][C60][C62] | 2017–2020 | 73 GiB / 1.03 GB / 13.9 GB | Prompts are better rendered from the actual presets |

### A4.8 Minimum viable evaluation order [P]

1. E0 on VocalSketch using the same-trials protocol, plus the VocalImitationSet music subset. About a day; no new data.
2. Pilot E1 with 5 people.
3. Full E1 + E3.
4. E2 on 200 held-out takes for the two best system variants.
5. E4 in beta.


---

## Part B. Preset sources

### B0. Decision-relevant takeaways (Parts B5/B7)

1. **Most `gm_*` defaults are not safe for commercial or shipped use.**
   - `gm_*` names default to `n=0`. For 66 of the 125 names, `n=0` is a JCLive preset. JCLive's own embedded SF2 comment (Korean) says three things. Some of its data is copyrighted by the Aspirin author, the FantaGM32 author and E‑MU. Commercial use is prohibited. It may be used only for listening to and enjoying MIDI. [V]
   - Another 37 defaults come from Aspirin, a self-declared "Public Domain" bank of undocumented origin. [V]
   - Only 19 defaults are FluidR3_GM (MIT). [V]
   - webaudiofont's author said of the source SF2s, "I don't know what license they should use", and pointed licence-sensitive users to the GeneralUserGS presets. [V]
   - **Mitigation.** Have Auralize emit an explicit `.n(k)` that selects a FluidR3_GM (MIT) or GeneralUser GS variant. A table of `k` values is in §5.3.5. Better still, self-host a vetted subset (`setSoundfontUrl`) or regenerate presets from clean SF2s.
   - Three names have neither a FluidR3 nor a GeneralUser variant: `gm_fretless_bass`, `gm_bagpipe` and `gm_tinkle_bell`. [V]
2. **Strudel deliberately avoids two banks but still references other proprietary-looking ones.**
   - SBLive ("8MBGSFX E‑mu Rev B", © E‑mu 1997) and SoundBlasterOld (© E‑mu 1993) are commented out in `gm.mjs`. [V]
   - Still active are:
     - Soul Ahhs (© E‑mu Systems 1998), 3 entries
     - LesPaul (© 2000 Sonic Network, Inc.), 5 entries
     - SBAWE32 (no copyright info), 4 entries
     - Stratocaster (no info), 6 entries
     - "Acoustic Guitar" (built with the sample-CD extractor CDxtract, no copyright info), 3 entries; it is the `n=0` default of `gm_acoustic_guitar_steel`
   - All verified from the SF2 INFO chunks. [V]
3. **Licences of the other default sample sets.**
   - Clean:
     - VCSL: CC0-1.0 [V]
     - Salamander piano: CC BY 3.0, attribution required [V]
     - uzu-drumkit: Unlicense [V]
     - AKWF wavetables: CC0 [V]
   - Restricted:
     - mridangam: CC BY‑SA (4.0 per dough-samples), so share-alike applies [V]
   - Unclear, do not bundle:
     - tidal-drum-machines (66 machines, 2,348 WAVs): no licence file and no stated provenance [V]
     - Dirt-Samples: "the provenance of the contents of Dirt-Samples is largely unknown" (yaxu, 2025-01-15) [V]
     - `wt_digital` wavetables: no licence [V]
4. **Strudel's sampler is simple. A converter must work within these semantics. [V]**
   - `strudel.json` maps a name to either an array of files (selected by `n`) or an object keyed by note name, where each key holds an array of files.
   - Pitch: it picks the nearest key by absolute semitone distance (ties go to the first-listed key) and repitches by playbackRate (no time-stretch).
   - Velocity is only a gain multiplier. There are no velocity layers, no per-zone loop points, no per-zone fine tune and no release triggers.
   - Loop points (`loopBegin`/`loopEnd`) are per-pattern fractions of the buffer.
   - Workarounds:
     - put velocity layers or round-robins in the per-key array and select them with `n` patterns;
     - bake fine tuning into the audio;
     - for richer instruments, use `registerSound()` with a custom sampler in a project prelude.
5. **What Strudel loads natively.**
   - Native routes:
     - `samples()` with a JS object map, a URL to `strudel.json`, or the shortcuts `github:user/repo/branch`, `bubo:`, `local:` (localhost:5432), `shabda:` (Freesound) and `shabda/speech`
     - the Tauri desktop prefix `~/music/…`
     - the REPL "import sounds folder" feature (IndexedDB)
     - webaudiofont-format presets via `registerSoundfonts()`
   - **SF2:** only experimentally, through `loadSoundfont(url)` and `.soundfont(sf, n)` in @strudel/soundfonts (sfumato). This path connects straight to `ctx.destination`, bypassing Strudel's effects chain. It is not registered as an `s()` sound. SF3 is likely unsupported [I].
   - **No native loading:** SFZ, DecentSampler and Kontakt.
   - **Factory content:** the EULAs of Ableton, Apple (GarageBand and Logic), Image-Line (FL Studio) and Native Instruments forbid repackaging it as sample libraries. GarageBand's licence and FL Studio's EULA also restrict use outside the host application (verbatim clauses in §7.2).
6. **Conversion tooling.** Best fits for an AGPL desktop app:
   - **SF2/SF3/DLS:** spessasynth_core (Apache-2.0, pure JS, Node and browser, reads and writes SF2/SF3/DLS) to parse or render.
   - **SFZ:** @sfz-tools/core (CC0) to parse.
   - **DecentSampler:** a trivial XML parse.
   - **Long tail:** ConvertWithMoss (LGPL-3.0, Java CLI) as an optional external "convert anything to SFZ" step. This covers Kontakt NKI/NKM v1–7 (unencrypted only), EXS24, Ableton Sampler, DirectWave and WAV folders with note detection.
   - **Community tools:** I found no Strudel tool that turns SF2/SFZ into pitched `strudel.json`. `@strudel/sampler` and the community scripts emit only unpitched arrays.

---


## B5. Strudel's built-in sound sources

### B5.1 Repository status and code licences

| Item | Finding | Source |
|---|---|---|
| Main repo | `codeberg.org/uzu/strudel`, created 2025-06-12, active (last commit 2026-10-04), not archived | [V] Codeberg API `/repos/uzu/strudel` [B1] |
| GitHub copy | `github.com/tidalcycles/strudel` is archived (`archived: true`), described as "MOVED TO CODEBERG", last push 2025-06-19T15:56Z, licence detected as AGPL-3.0 | [V] GitHub API [B2] |
| Strudel licence | Root `LICENSE` is GNU AGPL v3; root `package.json` says `"AGPL-3.0-or-later"`. README: "Licensing info for the default sound banks can be found over on the dough-samples repository." | [V] [B3] |
| `superdough` (audio engine) | npm 1.3.0 (2026-01-18), `AGPL-3.0-or-later`, 393 KB unpacked | [V] npm [B4] |
| `@strudel/soundfonts` | npm 1.3.0 (2026-01-18), `AGPL-3.0-or-later`, 278 KB unpacked; deps `sfumato ^0.1.2` (ISC) and `soundfont2 ^0.5.0` (MIT) | [V] `packages/soundfonts/package.json` [B5] |
| `@strudel/sampler` | npm 0.2.4 (2026-01-17), `AGPL-3.0-or-later`, Node ≥18 | [V] [B6] |

### B5.2 What the strudel.cc REPL loads by default (prebake)

Source: `website/src/repl/prebake.mjs`, last changed in `3a7b237765` (2025-11-23), read at `0a6d61e1` [V] [B7]. Sample maps and audio are served from `https://strudel.b-cdn.net` (BunnyCDN). Each JSON's `_base` still points at the original GitHub repo, but prebake passes the CDN base explicitly, which takes precedence (`samples(json, baseUrl || base)` in `sampler.mjs`) [V].

| Default set (name in prebake) | Contents (counted from the CDN JSON, 2026-10-05) [V] | Original repo | Licence as stated by source | Provenance notes |
|---|---|---|---|---|
| `registerSoundfonts()` → `gm_*` | 125 GM names, 866 loadable preset files, 144.05 MB total (§5.3) | `felixroos/webaudiofontdata` (fork of `surikov/webaudiofontdata`), served from `felixroos.github.io` (not the CDN) | Repo `LICENSE`: MIT, "Copyright (c) 2017 Srgy Surkv" [V]. The underlying SF2 banks carry their own terms (§5.3.3). | Converted from third-party SF2s, see §5.3 |
| `piano.json` (`s("piano")`, `.piano()`) | 1 pitched key, 29 zones A0–C8 in minor thirds, files `<note>v8.mp3` (about 220–320 KB each) | `felixroos/dough-samples/piano/` | Prebake comment and dough-samples README: Salamander Grand Piano V3, "CC-by http://creativecommons.org/licenses/by/3.0/ Author: Alexander Holm". archive.org metadata: `licenseurl` = CC BY 3.0, creator Alexander Holm, date 2011-08-12 [V] [B8] | Yamaha C5, 16 velocity layers in the original, but Strudel maps only layer **v8** [V] |
| `vcsl.json` | 128 keys: 73 pitched maps and 55 unpitched percussion; 1,908 files (1,902 WAV, 6 MP3); one file per zone, so no velocity layers in the map | `sgossner/VCSL` (repo 3.97 GB; last push 2026-01-14) | CC0-1.0 (LICENSE and README: "you can do whatever you want with these sounds (even make commercial software)") [V] [B9] | Versilian Studios |
| `tidal-drum-machines.json` (+ `aliasBank(tidal-drum-machines-alias.json)`) | 683 keys (`<Machine>_<bd/sd/hh/…>`), 2,348 WAV, 66 machine aliases; tag `drum-machines` | `ritchse/tidal-drum-machines`, which GitHub redirects to `geikha/tidal-drum-machines` (172 MB; last push 2026-09-25) | **No licence file** (GitHub API `license: null`) [V] | Recordings of commercial drum machines (Roland, Linn, Akai, E‑mu, Korg, Casio, Boss, Alesis…). Neither the README nor the announcement thread states a provenance [V] [B10] |
| `uzu-drumkit.json` | 16 keys, 41 WAV | `tidalcycles/uzu-drumkit` (2.5 MB; last push 2025-07-17) | **Unlicense** (public-domain dedication) [V] [B11] | Contributed by Mot4i, Switch Angel and Ludens (analog-processed, synthesized and modular) [V] |
| `uzu-wavetables.json` | 7 `wt_*` keys, 21 WAV | `tidalcycles/uzu-wavetables` (23 MB; last push 2025-09-28) | No licence file [V] | README: `wt_digital` "provided by Glossing" (no licence stated); `wt_vgame` from AKWF-FREE, which is **CC0-1.0** [V] [B12] |
| `mridangam.json` | 13 keys (`mridangam_*`), 131 WAV | `yaxu/mrid` (42.5 MB; last push 2025-02-02) | yaxu/mrid README: "Shared under a creative commons attribution share-alike license", no version. dough-samples README: "CC-by-sa … /by-sa/4.0/ (c) Arthur Carabott 2022, Performer: Harishankar V Menon" [V] [B13] | Share-alike obligations apply |
| Dirt-Samples subset (inline object map) | `casio, crow, insect, wind, jazz, metal, east, space, numbers, num` | `tidalcycles/Dirt-Samples` (174.5 MB; last push 2025-03-18). The full set, `samples('github:tidalcycles/dirt-samples')`, has 218 keys and 2,038 files [V] | No licence file or statement [V] | yaxu (2025-01-15): "the provenance of the contents of Dirt-Samples is largely unknown"; issue #20 shows e.g. a gabba kit "taken from … the Roland JV1080" [V] [B14] |
| Synths | `registerSynthSounds()`: `sine/sin, sawtooth/saw, square, triangle, user, one`, `supersaw`, `pulse`, `sbd`, `bytebeat`, `bus`, noises `white/pink/brown/crackle`; `registerZZFXSounds()`: `zzfx, z_sine, z_sawtooth, z_triangle, z_square, z_tan, z_noise`; wavetables via the `wt_` prefix | code | AGPL (code) | n/a [V] [B15] |
| `registerSamplesFromDB()` | Whatever the user imported with "import sounds folder" (§5.4.7) | IndexedDB | n/a | n/a |

### B5.3 General MIDI soundfonts (`gm_*`)

#### B5.3.1 How they load

All of this is verified from `packages/soundfonts/fontloader.mjs` (last change `48f6a41683`, 2025-12-28) [V] [B16].

- `defaultSoundfontUrl = 'https://felixroos.github.io/webaudiofontdata/sound'`. `setSoundfontUrl(value)` lets you self-host.
- Each preset is a webaudiofont `.js` file. The loader fetches the text and executes it: `let [_, data] = preset.split('={'); return eval('{' + data);`. **This is a remote-code `eval`.** Pointing it at an untrusted host is a security risk. Vendoring the files avoids it.
- `registerSoundfonts()` registers every key of `gm.mjs` with `{ type: 'soundfont', prebake: true, fonts }`. Files load lazily on first trigger.
- Variant selection: `getSoundIndex(value.n, fonts.length)`, i.e. `round(n) mod len`. So `n` chooses **which source bank's preset** plays. It is not a round-robin.
- Zone selection: `zone.keyRangeLow <= pitch && zone.keyRangeHigh + 1 >= pitch`. This uses key range only and **ignores velocity**, and the first match wins. A note outside every zone throws "no soundfont zone found". For example, the JCLive trumpet zones cover only MIDI 36–98 [V, from `waf/0560_JCLive_sf2_file.js`].
- Pitch is computed as `playbackRate = 2^((100·midi − (originalPitch − 100·coarseTune − fineTune))/1200)`. If the zone has `loopStart > 1 && loopStart < loopEnd`, the sample loops (sustain loop).
- Strudel's ADSR is applied on top: `getParamADSR(node.gain, a, d, s, r, 0, 0.3, time, holdEnd, 'linear')`. That is a peak gain of 0.3, held to the end of the hap, then released. Vibrato and pitch envelope are supported.
- The audio inside the preset JS is base64 MP3. In the five banks' trumpet presets that I decoded, all zones are ID3/MP3 [V]. The webaudiofontdata `.bat` scripts mention `ogg` output for Fluid, but the hosted files I checked are MP3 [V].
- No GM **drum kits** (bank 128) are registered. Strudel drums come from the sample banks [V].
- `list.mjs` is marked "this list is not used anymore.." [V].

#### B5.3.2 Inventory of `gm.mjs` (last change `a6ad58a375`, 2025-07-07, "fix: remove first gm_synth_bass_1, as it doesn't work in safari") [V] [B17]

- **Names.** 125 `gm_*` names. They cover GM programs 1–128, with programs 1–4 merged into `gm_piano`.
- **Entries.** The arrays hold 870 elements: 869 non-empty names plus one empty string, the last element of `gm_gunshot`, so `n=11` there fetches `/.js`.
- **Unique files.** 868 unique names. `0253_Acoustic_Guitar_sf2_file` appears twice within `gm_acoustic_guitar_steel`.
- **Broken entries.** Two names are typos that return 404:
  - `0330_FluidR3_GM_sf2_fible` at `gm_electric_bass_finger` `n=1`
  - `0370_GeneralUserGS_sf2_fil e` at `gm_slap_bass_2` `n=2`

  So there are **866 loadable files**. I confirmed every one with HEAD requests: all 866 return 200, and together they total **144,054,503 bytes**, from 57 KB to 1.24 MB per file [V].
- **Entries by source bank:**

| Bank | Entries | Unique files | MB |
|---|---|---|---|
| GeneralUserGS | 235 (+1 typo) | 235 | 30.0 |
| FluidR3_GM | 210 (+1 typo) | 210 | 52.7 |
| Aspirin | 175 | 175 | 14.4 |
| JCLive | 123 | 123 | 26.9 |
| Chaos | 101 | 101 | 4.8 |
| Stratocaster | 6 | 6 | 4.6 |
| LesPaul | 5 | 5 | 3.5 |
| SBAWE32 | 4 | 4 | 0.8 |
| Acoustic_Guitar | 3 | 2 | 1.6 |
| Soul_Ahhs | 3 | 3 | 3.8 |
| LK_AcousticSteel | 1 | 1 | 0.6 |
| LK_Godin_Nylon | 1 | 1 | 0.3 |

- **Bank that plays when `n` is unspecified (`n=0`):** JCLive for 66 names, Aspirin 37, FluidR3_GM 19, Chaos 2, Acoustic_Guitar 1 [V].
- **Commented out:** SBLive and SoundBlasterOld appear only in comments, 128 and 147 times respectively [V].

#### B5.3.3 Source banks: evidence and licence verdicts

Method: the original SF2s are kept in `surikov/webaudiofontdata/sf2/`. I made a ranged GET of the first 64 KB of each and parsed the RIFF `LIST/INFO` chunk (fields INAM, IENG, ICOP, ICMT, ICRD, ISFT) [V] [B18]. Context:
- The webaudiofont README says only "Instruments came from free soundfonts", and it links licences for only GeneralUserGS and FluidR3 [V] [B19].
- In webaudiofontdata issue #1 (2017-08-20), surikov answered a licence question with: "look to original SF2 files … I don't know what license they should use." He followed with "Use instruments with "GeneralUserGS" in names." [V] [B20].
- The conversion scripts in `sf2/*.bat` show the sources: Fluid comes from `FluidR3Mono_GM2-313.SF2` via `MuseScoreSF2.jar`, and the LK, Acoustic Guitar, Gibson Les Paul, Stratocaster and Soul Ahhs files via `sf2convert.jar` [V].

| Bank (as named in gm.mjs) | INFO chunk evidence [V] | Stated licence | Verdict for Auralize (ship / commercial) |
|---|---|---|---|
| **FluidR3_GM** | Source per `_FluidPitch.bat`: `FluidR3Mono_GM2-313.SF2`. The FluidR3 README: "I hereby release Fluid under the MIT license"; Mono version © Michael Cowgill; MIT text (MuseScore `share/sound/FluidR3Mono_License.md`, tag v3.6.2) [V] [B21] | **MIT** | **OK** (keep the copyright notice). Low risk. |
| **GeneralUserGS** | INAM "GeneralUser GS softsynth version 1.44", IENG S. Christian Collins, ICOP "2012 by S. Christian Collins". ICMT "License v2.0": "You may use GeneralUser GS without restriction for your own music creation, private or commercial… Please feel free to use it in your software projects…". The author also says he cannot "be 100% sure where all of the samples originated", though "none of them came from commercially published SoundFont packages or sample CDs"; and "please do not link directly to my download files" [V] | GeneralUser GS License v2.0 (permissive, custom) | **OK, low to moderate risk.** The current GeneralUser GS version and licence wording should be re-checked (item 6 fork). |
| **JCLive** (`JClive 2.1`) | IENG "박태성 (TaeSeong Pak) ( jclive@hanmail.net ]". ICOP "박태성,이권형,장승걸,E-MU". ICMT (decoded cp949): "이 폰트에 사용된 데이타의 몇몇은 이권형님(ASPIRIN), 장승걸님(FantaGM32), E-MU에게 저작권이 있습니다. 이 폰트를 상업적인 용도로의 사용을 금합니다. 이 폰트는 미디를 듣고 감상하고 즐기자는 목적이로만 사용을 해야합니다." In English: *some of the data is copyrighted by Lee Kwon‑hyung (ASPIRIN), Jang Seung‑geol (FantaGM32) and E‑MU; commercial use of this font is prohibited; use only for listening to and enjoying MIDI* (my translation) [V] | **Non-commercial, contains third-party (E‑mu) content** | **Do not ship or use commercially.** It is the `n=0` default for 66 names. |
| **Aspirin** ("Aspirin 160 GM GS Bank") | ICOP "Public Domain", ICRD "98. 12. 25", ISFT Vienna 2.03; no author field. JCLive's comment attributes Aspirin to 이권형 (Lee Kwon‑hyung) [V] | Self-declared "Public Domain" | **Moderate risk**: sample origin undocumented. Avoid as a default. |
| **Chaos** ("Chaos V20.sf2") | ICOP "Public Domain"; `irom` "1MGM" (EMU8000 ROM reference); no author. The Polyphone soundfont DB lists "public domain", author "Unknown" [V] [B22]. A Musical-Artifacts uploader reportedly calls it SC‑55-derived [U] (403, seen only in a search snippet). | Self-declared "Public Domain" | **Moderate to high risk.** Avoid. |
| **Soul_Ahhs** | INAM "Soul Ahhs", ICOP "E-mu Systems, Inc., 1998", IENG "E-mu Sound Central", IPRD SBAWE32 [V] | **© E‑mu**, no grant | **Do not use.** 3 active entries in `gm_choir_aahs`. |
| **LesPaul** | INAM "LesPaul Small Keymap Tones", ICOP "2000 Sonic Network, Inc.", IENG "Sonic Implants", ICMT "Go to >>> www.sonicimplants.com" [V] | **© commercial vendor**, terms unknown | **Do not use.** 5 entries. |
| **SBAWE32** | INAM "User Bank", ICOP "Copyright © Information Not Present", IENG "Vienna Master", ICRD 1997 [V] | none | **Unknown provenance; do not use.** 4 entries. |
| **Stratocaster** | INAM "User Bank", ICOP "Copyright Information Not Present", ISFT Polyphone [V] | none | **Unknown; do not use.** 6 entries. |
| **Acoustic_Guitar** ("Good_Acoustic_Guitar") | ISFT "CDxtract 3.4.3:SFEDT v1.28" (CDxtract converts sample CDs), ICRD 2001, no copyright [V] | none | **High risk (possible sample-CD rip).** It is the `n=0` of `gm_acoustic_guitar_steel`. |
| **LK_Godin_Nylon** | IENG "Larry Kuhns", ICOP "Public Domain", 2001 [V] | Public Domain (self-declared) | Low to moderate. |
| **LK_AcousticSteel** | Re-saved by Polyphone 2009, ICOP "Copyright Information Not Present" [V] | none | Moderate (the LK prefix suggests Larry Kuhns [I]). |
| SBLive (not used) | INAM "8MBGSFX E-mu Rev B", ICOP "E-mu Systems, Inc. 1997" [V] | © E‑mu | Commented out in Strudel. |
| SoundBlasterOld (not used) | INAM "General MIDI", IPRD TYPHOON, ICOP "Copyright (c) E-mu Systems, Inc., 1993" [V] | © E‑mu | Commented out in Strudel. |
| Gibson Les Paul (not used) | IENG Mark Burgh, ICOP "none", 2001 [V] | none | Commented out. |

The MIT `LICENSE` on webaudiofontdata is the converter author's grant. It cannot cure third-party rights in the samples, which the issue-#1 exchange itself acknowledges [V] [B20].

#### B5.3.4 Practical guidance

- **Use explicit variants.** In generated code, always emit an explicit variant, e.g. `note(...).s("gm_trumpet").n(0)`, where `n=0` happens to be FluidR3 for trumpet. Use the "first FluidR3 `n`" column in §5.3.5, or the GeneralUser column as a fallback.
  - Pin the Strudel version. Indices shift whenever upstream edits `gm.mjs`, as in commit `a6ad58a375`, which removed the first `gm_synth_bass_1`.
  - A more robust option is to ship Auralize's own alias layer, e.g. `soundAlias`, or a vendored `gm.mjs`-like map containing only FluidR3 and GeneralUser files.
- **Names without FluidR3** (or whose FluidR3 entry is the 404 typo):
  - `gm_electric_bass_finger` (use the GeneralUser variant at `n=3`)
  - `gm_fretless_bass`
  - `gm_contrabass`
  - `gm_tremolo_strings`
  - `gm_synth_strings_2`
  - `gm_tenor_sax`
  - `gm_lead_7_fifths`
  - `gm_pad_bowed`
  - `gm_bagpipe`
  - `gm_tinkle_bell`

  All verified [V].
- **Names with neither clean bank:** `gm_fretless_bass`, `gm_bagpipe` and `gm_tinkle_bell`. Map these to an alternative, e.g. fretless to `gm_electric_bass_finger:n3` (GU), or to a library from item 6.
- **Self-hosting.** Self-host the vetted subset (about 82.7 MB for all FluidR3 and GeneralUser files) and call `setSoundfontUrl()`. This removes the dependency on a 2019 GitHub Pages fork and the remote `eval`.

#### B5.3.5 Full `gm_*` table (125 names)

Abbreviations:
- Fl: FluidR3_GM, MIT
- GU: GeneralUserGS, v1.44 licence
- JC: JCLive, non-commercial
- As: Aspirin
- Ch: Chaos
- Strat: Stratocaster
- LP: LesPaul
- AWE32: SBAWE32
- AcGtr: Acoustic_Guitar
- SoulAhhs: Soul_Ahhs
- LKnyl / LKsteel: LK_Godin_Nylon / LK_AcousticSteel

"entries" is the array length that `n` wraps over, including broken entries. The `n` columns give the index of the first working FluidR3 or GeneralUser entry; blank means none. Generated from `gm.mjs` @ `0a6d61e1` [V].

| gm_* name | GM prog (1-based) | GM family | entries (n wraps mod this) | bank at n=0 | clean FluidR3 n (MIT) | clean GeneralUser n | broken entries |
|---|---|---|---|---|---|---|---|
| `gm_piano` | 1–4 | Piano | 32 | JC | 1,5,9,13,18,26,30 | 4,6,10,14,15,19,22,27,31 |  |
| `gm_epiano1` | 5 | Piano | 11 | JC | 1,5 | 4,6,7,8,9,10 |  |
| `gm_epiano2` | 6 | Piano | 9 | JC | 1,5 | 4,6,7,8 |  |
| `gm_harpsichord` | 7 | Piano | 8 | JC | 1 | 4,6,7 |  |
| `gm_clavinet` | 8 | Piano | 4 | JC | 1 | – |  |
| `gm_celesta` | 9 | Chromatic perc. | 6 | JC | 3,5 | 4 |  |
| `gm_glockenspiel` | 10 | Chromatic perc. | 5 | JC | 3 | 4 |  |
| `gm_music_box` | 11 | Chromatic perc. | 5 | JC | 3 | 4 |  |
| `gm_vibraphone` | 12 | Chromatic perc. | 6 | JC | 3,5 | 4 |  |
| `gm_marimba` | 13 | Chromatic perc. | 7 | JC | 3,5 | 4,6 |  |
| `gm_xylophone` | 14 | Chromatic perc. | 6 | JC | 3,5 | 4 |  |
| `gm_tubular_bells` | 15 | Chromatic perc. | 6 | JC | 2,4 | 3,5 |  |
| `gm_dulcimer` | 16 | Chromatic perc. | 5 | As | 2,4 | 3 |  |
| `gm_drawbar_organ` | 17 | Organ | 7 | JC | 3,6 | 4 |  |
| `gm_percussive_organ` | 18 | Organ | 6 | JC | 3,4,5 | – |  |
| `gm_rock_organ` | 19 | Organ | 5 | JC | 3 | 4 |  |
| `gm_church_organ` | 20 | Organ | 5 | JC | 3 | 4 |  |
| `gm_reed_organ` | 21 | Organ | 8 | JC | 3,6 | 4,7 |  |
| `gm_accordion` | 22 | Organ | 7 | JC | 1,4 | 2,5,6 |  |
| `gm_harmonica` | 23 | Organ | 6 | Fl | 0,5 | 4 |  |
| `gm_bandoneon` | 24 | Organ | 10 | As | 3,5,8,9 | 4,6 |  |
| `gm_acoustic_guitar_nylon` | 25 | Guitar | 9 | JC | 3 | 4 |  |
| `gm_acoustic_guitar_steel` | 26 | Guitar | 10 | AcGtr | 3 | 4,7,9 |  |
| `gm_electric_guitar_jazz` | 27 | Guitar | 9 | JC | 3 | 4,6 |  |
| `gm_electric_guitar_clean` | 28 | Guitar | 9 | As | 2 | 3,6 |  |
| `gm_electric_guitar_muted` | 29 | Guitar | 10 | As | 7,9 | 2,8 |  |
| `gm_overdriven_guitar` | 30 | Guitar | 10 | Fl | 0 | 3 |  |
| `gm_distortion_guitar` | 31 | Guitar | 7 | Fl | 0 | 3 |  |
| `gm_guitar_harmonics` | 32 | Guitar | 3 | As | 1 | – |  |
| `gm_acoustic_bass` | 33 | Bass | 4 | JC | 1 | – |  |
| `gm_electric_bass_finger` | 34 | Bass | 4 | JC | – | 3 | n=1 `0330_FluidR3_GM_sf2_fible` |
| `gm_electric_bass_pick` | 35 | Bass | 5 | JC | 1 | 3 |  |
| `gm_fretless_bass` | 36 | Bass | 2 | As | – | – |  |
| `gm_slap_bass_1` | 37 | Bass | 4 | As | 2 | – |  |
| `gm_slap_bass_2` | 38 | Bass | 4 | As | 1 | – | n=2 `0370_GeneralUserGS_sf2_fil e` |
| `gm_synth_bass_1` | 39 | Bass | 9 | Ch | 1,3 | 4,5,6,7,8 |  |
| `gm_synth_bass_2` | 40 | Bass | 7 | As | 1,4,5 | 2,6 |  |
| `gm_violin` | 41 | Strings | 9 | As | 3,6 | 4,7,8 |  |
| `gm_viola` | 42 | Strings | 5 | As | 1,4 | 2 |  |
| `gm_cello` | 43 | Strings | 6 | As | 1,4 | 2,5 |  |
| `gm_contrabass` | 44 | Strings | 3 | As | – | 2 |  |
| `gm_tremolo_strings` | 45 | Strings | 6 | As | – | 2,4,5 |  |
| `gm_pizzicato_strings` | 46 | Strings | 6 | As | 2,5 | 3 |  |
| `gm_orchestral_harp` | 47 | Strings | 5 | As | 1,4 | 2 |  |
| `gm_timpani` | 48 | Strings | 6 | As | 2,4 | 3,5 |  |
| `gm_string_ensemble_1` | 49 | Ensemble | 11 | As | 2,6 | 3,7,9,10 |  |
| `gm_string_ensemble_2` | 50 | Ensemble | 7 | As | 2 | 3,5,6 |  |
| `gm_synth_strings_1` | 51 | Ensemble | 7 | As | 3,5,6 | 1,4 |  |
| `gm_synth_strings_2` | 52 | Ensemble | 4 | As | – | 2,3 |  |
| `gm_choir_aahs` | 53 | Ensemble | 9 | As | 2,6 | 3 |  |
| `gm_voice_oohs` | 54 | Ensemble | 6 | As | 2,4 | 3 |  |
| `gm_synth_choir` | 55 | Ensemble | 5 | As | 2,4 | 3 |  |
| `gm_orchestra_hit` | 56 | Ensemble | 5 | As | 2,4 | 3 |  |
| `gm_trumpet` | 57 | Brass | 4 | Fl | 0 | – |  |
| `gm_trombone` | 58 | Brass | 5 | As | 2 | 3,4 |  |
| `gm_tuba` | 59 | Brass | 4 | Fl | 0 | 3 |  |
| `gm_muted_trumpet` | 60 | Brass | 5 | JC | 3 | 4 |  |
| `gm_french_horn` | 61 | Brass | 5 | As | 1,4 | 2 |  |
| `gm_brass_section` | 62 | Brass | 5 | JC | 3 | 4 |  |
| `gm_synth_brass_1` | 63 | Brass | 4 | As | 1,3 | – |  |
| `gm_synth_brass_2` | 64 | Brass | 7 | As | 2,4,5,6 | – |  |
| `gm_soprano_sax` | 65 | Reed | 5 | JC | 3,4 | – |  |
| `gm_alto_sax` | 66 | Reed | 6 | JC | 2,5 | 3 |  |
| `gm_tenor_sax` | 67 | Reed | 4 | JC | – | 3 |  |
| `gm_baritone_sax` | 68 | Reed | 6 | JC | 3,5 | 4 |  |
| `gm_oboe` | 69 | Reed | 5 | JC | 2,4 | 3 |  |
| `gm_english_horn` | 70 | Reed | 4 | JC | 2,3 | – |  |
| `gm_bassoon` | 71 | Reed | 4 | JC | 1,3 | 2 |  |
| `gm_clarinet` | 72 | Reed | 6 | JC | 3,5 | 4 |  |
| `gm_piccolo` | 73 | Pipe | 5 | JC | 2,4 | 3 |  |
| `gm_flute` | 74 | Pipe | 5 | JC | 2,4 | 3 |  |
| `gm_recorder` | 75 | Pipe | 5 | JC | 3 | 4 |  |
| `gm_pan_flute` | 76 | Pipe | 8 | JC | 1,6 | 4,7 |  |
| `gm_blown_bottle` | 77 | Pipe | 5 | Fl | 0,4 | 3 |  |
| `gm_shakuhachi` | 78 | Pipe | 5 | JC | 1,3 | 4 |  |
| `gm_whistle` | 79 | Pipe | 4 | Fl | 0 | – |  |
| `gm_ocarina` | 80 | Pipe | 4 | Fl | 0 | 3 |  |
| `gm_lead_1_square` | 81 | Synth lead | 3 | As | 2 | – |  |
| `gm_lead_2_sawtooth` | 82 | Synth lead | 7 | JC | 3 | 4,6 |  |
| `gm_lead_3_calliope` | 83 | Synth lead | 7 | JC | 3,5 | 4,6 |  |
| `gm_lead_4_chiff` | 84 | Synth lead | 6 | JC | 2,4 | 3,5 |  |
| `gm_lead_5_charang` | 85 | Synth lead | 10 | JC | 1,7,9 | 4,8 |  |
| `gm_lead_6_voice` | 86 | Synth lead | 6 | JC | 2,3 | 4 |  |
| `gm_lead_7_fifths` | 87 | Synth lead | 5 | JC | – | 3 |  |
| `gm_lead_8_bass_lead` | 88 | Synth lead | 5 | JC | 3 | 4 |  |
| `gm_pad_new_age` | 89 | Synth pad | 12 | JC | 3,6 | 4,7,9,10,11 |  |
| `gm_pad_warm` | 90 | Synth pad | 7 | JC | 3,6 | 4 |  |
| `gm_pad_poly` | 91 | Synth pad | 7 | JC | 2,5 | 3,6 |  |
| `gm_pad_choir` | 92 | Synth pad | 6 | Fl | 0 | 3,4 |  |
| `gm_pad_bowed` | 93 | Synth pad | 5 | JC | – | 2,4 |  |
| `gm_pad_metallic` | 94 | Synth pad | 7 | As | 2,5 | 3,6 |  |
| `gm_pad_halo` | 95 | Synth pad | 8 | Ch | 1,5 | 2,6 |  |
| `gm_pad_sweep` | 96 | Synth pad | 7 | As | 2,5 | 3,6 |  |
| `gm_fx_rain` | 97 | Synth FX | 6 | Fl | 0,4 | 2,5 |  |
| `gm_fx_soundtrack` | 98 | Synth FX | 5 | Fl | 0,3 | 2,4 |  |
| `gm_fx_crystal` | 99 | Synth FX | 10 | As | 4 | 3,6,7,8,9 |  |
| `gm_fx_atmosphere` | 100 | Synth FX | 13 | JC | 3,6,9 | 4,7 |  |
| `gm_fx_brightness` | 101 | Synth FX | 12 | JC | 3,6,10 | 4,7,11 |  |
| `gm_fx_goblins` | 102 | Synth FX | 9 | Fl | 0,6 | 4 |  |
| `gm_fx_echoes` | 103 | Synth FX | 10 | Fl | 0,6 | 4,7,9 |  |
| `gm_fx_sci_fi` | 104 | Synth FX | 9 | Fl | 0,6,8 | 3,7 |  |
| `gm_sitar` | 105 | Ethnic | 7 | As | 1,5 | 4,6 |  |
| `gm_banjo` | 106 | Ethnic | 6 | Fl | 0 | 4,5 |  |
| `gm_shamisen` | 107 | Ethnic | 7 | JC | 1,5 | 4,6 |  |
| `gm_koto` | 108 | Ethnic | 9 | Fl | 0,5 | 4,6,7,8 |  |
| `gm_kalimba` | 109 | Ethnic | 5 | JC | 1 | 4 |  |
| `gm_bagpipe` | 110 | Ethnic | 1 | As | – | – |  |
| `gm_fiddle` | 111 | Ethnic | 9 | JC | 3,6 | 4,7,8 |  |
| `gm_shanai` | 112 | Ethnic | 5 | As | 1 | 4 |  |
| `gm_tinkle_bell` | 113 | Percussive | 1 | As | – | – |  |
| `gm_agogo` | 114 | Percussive | 6 | JC | 3,5 | 4 |  |
| `gm_steel_drums` | 115 | Percussive | 6 | Fl | 0,5 | 4 |  |
| `gm_woodblock` | 116 | Percussive | 9 | JC | 3,5,7 | 4,6,8 |  |
| `gm_taiko_drum` | 117 | Percussive | 10 | JC | 1,5,7,9 | 4,6,8 |  |
| `gm_melodic_tom` | 118 | Percussive | 9 | JC | 3,5,7,8 | 4,6 |  |
| `gm_synth_drum` | 119 | Percussive | 7 | JC | 3,5 | 4,6 |  |
| `gm_reverse_cymbal` | 120 | Percussive | 9 | JC | 3 | 4,5,6,7,8 |  |
| `gm_guitar_fret_noise` | 121 | Sound FX | 8 | JC | 3 | 4,6,7 |  |
| `gm_breath_noise` | 122 | Sound FX | 8 | Fl | 0 | 4,6,7 |  |
| `gm_seashore` | 123 | Sound FX | 16 | JC | 3 | 4,6,9,11,13,14,15 |  |
| `gm_bird_tweet` | 124 | Sound FX | 7 | Fl | 0 | 3,4,5,6 |  |
| `gm_telephone` | 125 | Sound FX | 10 | JC | 3 | 5,7,9 |  |
| `gm_helicopter` | 126 | Sound FX | 16 | JC | 2,4,7 | 3,5,8,9,10,11,12,13,14,15 |  |
| `gm_applause` | 127 | Sound FX | 15 | JC | 3 | 4,6,8,10,12,14 |  |
| `gm_gunshot` | 128 | Sound FX | 12 | JC | 3 | 4,6,8,9,10 | n=11 `(empty)` |

Columns "clean FluidR3 n" and "clean GeneralUser n" list **all** working indices (merged by the parent agent from `gm.mjs` at `0a6d61e14a`; cross-checked against fork B's first-index columns with 0 mismatches). Broken entries are listed explicitly. Abbreviations for the n=0 bank: JC = JCLive (non-commercial), As = Aspirin, Fl = FluidR3_GM, Ch = Chaos, AcGtr = "Acoustic_Guitar".

### B5.4 Sampler semantics (what a converter must target)

Sources: `packages/superdough/sampler.mjs` (last change `3cefbf80bf`, 2026-02-19), `packages/superdough/util.mjs` (`f8750901f0`, 2026-01-18), `packages/superdough/superdough.mjs`, `helpers.mjs`, and the docs page `website/src/pages/learn/samples.mdx`, all at `0a6d61e1` [V] [B23]. I ran the lookup function (`getCommonSampleInfo`) in Node 18 to confirm the edge cases below [V].

#### B5.4.1 `strudel.json` / `samples()` map format

```json
{
  "_base": "https://example.org/pack/",
  "kick":  "bd/kick.wav",
  "snare": ["sd/a.wav", "sd/b.wav"],
  "moog":  { "g2": "moog/G2.wav", "g3": ["moog/G3_soft.wav", "moog/G3_hard.wav"], "g4": "moog/G4.wav" }
}
```

- A value can be a string, an array, or an object whose keys are note names and whose values are a string or an array. Arrays are prefixed with `_base`; a `_base` inside a value overrides it. Keys starting with `_` are ignored.
- Names are lower-cased and spaces become `_` in `registerSound` (`key.toLowerCase().replace(/\s+/g, '_')`).
- Keys prefixed `wt_` register as wavetables, not samples (`registerSampleSource`).

#### B5.4.2 Sample and pitch resolution

The core code, verbatim from `util.mjs`:

```js
let midi = valueToMidi(hapValue, 36);
let transpose = midi - 36; // C3 is middle C;
if (Array.isArray(bank)) { index = getSoundIndex(n, bank.length); url = bank[index]; }
else { const closest = Object.keys(bank).filter((k) => !k.startsWith('_'))
         .reduce((closest, key) => (!closest || Math.abs(midiDiff(key)) < Math.abs(midiDiff(closest)) ? key : closest), null);
       transpose = -midiDiff(closest); index = getSoundIndex(n, bank[closest].length); url = bank[closest][index]; }
```

- **Note numbering.** `noteToMidi('c4') = 60`, `c3 = 48`, `a4 = 69`. Accidentals are `#`, `b`, `s` (sharp) and `f` (flat), so `Ds1` is a valid key [V by running it].
- **Unpitched arrays.** An array bank is treated as recorded at **MIDI 36** (c2 in Strudel's numbering, despite the comment "C3 is middle C"). With no note, it plays at original speed; `note("c3")` plays +12 semitones and `note("g3")` +19 [V by running it]. **For pitched content, always use object (note-keyed) maps.**
- **Pitched maps.** The nearest key wins by absolute semitone distance.
  - **Ties go to the first key in insertion order.** Keys `{c#4, b3}` with `note c4` pick c#4; the reverse order picks b3 [V].
  - Keys must be note names. A numeric key like `"60"` throws `not a note`. Keys cannot express cents; fractional MIDI notes (e.g. 60.5) do transpose fractionally at play time [V].
- **Repitching.** `playbackRate = |speed| · 2^(transpose/12)`, applied as plain playbackRate, so duration and formants shift [V]. `speed < 0` reverses. `unit('c')` scales the rate to the buffer duration.
- **`n` indexing.** `n` indexes within the array of the chosen key (or the whole array bank) as `round(n) mod len`. Negatives wrap (`n=-1` gives the last) and fractions round (`1.6` gives 2) [V]. The REPL's mini-notation `s("hh:3")` is the same thing. **This is the only hook for velocity layers or round-robins.**

#### B5.4.3 Banks and aliases

- `.bank("RolandTR909")` prepends `RolandTR909_` to `s`. Some banks lack some sounds (docs) [V].
- `soundAlias(original, alias)` copies a sound-map entry [V].
- `aliasBank(bank, alias)`, `aliasBank({bank: alias|[aliases]})` or `aliasBank(urlToJson)` aliases bank prefixes. Prebake loads `tidal-drum-machines-alias.json` this way [V].

#### B5.4.4 Envelopes, clip, loop, cut

- **Default ADSR for samples.** `getADSRValues([a,d,s,r])` returns `[0.001, 0.001, 1, 0.01]` when all four are unset [V].
- **When a note stops.** If `clip`, `loop` and `release` are all unset, the sound plays the whole slice, i.e. one-shot (`duration = sliceDuration`). Otherwise it holds until the end of the hap, then releases [V].
- **Begin, end and loop points.** `begin`/`end` (0–1) slice the buffer. `loop` with `loopBegin`/`loopEnd` (0–1, defaults 0 and 1) loop it [V]. **These are fractions of the buffer per hap, not per-sample metadata.** Per-zone SF2/SFZ loop points cannot be stored in `strudel.json`.
- **Cut groups.** `cut` is a cut group (choke) with a 10 ms fade [V].
- **Pitch modulation.** Vibrato and pitch envelope act on `detune` for both samples and soundfonts [V].

#### B5.4.5 Velocity

`velocity` default 1; `gain *= velocity; // velocity currently only multiplies with gain. it might do other things in the future` (`superdough.mjs`) [V]. There is no velocity-to-sample-layer selection for samples or soundfonts. To emulate layers, put layers in the per-key array and emit `.n(layer)` from the transcribed dynamics, together with `.velocity(v)`.

#### B5.4.6 `registerSound` (custom instruments)

`registerSound(name, (time, value, onended) => ({ node, stop }), data)`. The returned `node` is connected into the standard effects chain (technical manual, "Sounds") [V] [B24]. This is the escape hatch for a richer Auralize sampler with velocity layers, true zone ranges, per-zone loops and release samples, while keeping Strudel's effects. Its definition would have to live in a project prelude so that "code is the source of truth" still holds.

#### B5.4.7 Loading routes

| Route | Semantics | Source |
|---|---|---|
| `samples({...}, baseUrl)` | Object map as in §5.4.1 | [V] sampler.mjs |
| `samples('https://…/strudel.json')` | Fetches JSON; base = `_base` or the URL's directory | [V] |
| `samples('github:user/repo/branch')` | `https://raw.githubusercontent.com/<user>/<repo>/<branch>/strudel.json`; repo defaults to `samples`, branch to `main` | [V] `githubPath()` |
| `samples('bubo:<name>')` | `github:Bubobubobubobubo/dough-<name>` | [V] |
| `samples('local:')` | `http://localhost:5432` (the @strudel/sampler server) | [V] |
| `samples('shabda:bass:4,hihat:4')`, `shabda/speech…` | Freesound queries and TTS via `https://shabda.ndre.gr/…json?strudel=1`. Freesound licences vary per sound, so this is unsuitable for shipped presets unless filtered to CC0 [R] | [V] code |
| Tauri desktop `samples('~/music/<sub>')` | `registerSamplesPrefix('~/music/')` reads the OS Audio dir; if there is no `strudel.json`, it writes one grouping `wav`/`mp3` by parent folder (arrays only) | [V] `website/src/repl/files.mjs` [B25] |
| REPL "import sounds folder" | `<input webkitdirectory>`. Audio files (`wav, mp3, flac, ogg, m4a, aac`) are stored as Blobs in IndexedDB database `samples`, store `usersamples` (keyPath `id` = webkitRelativePath), then registered as **unpitched arrays per parent folder**, sorted alphabetically (numeric-aware) and served via `URL.createObjectURL`. Docs: "The samples within each sound use zero-based indexing in alphabetical order." | [V] `idbutils.mjs` (`f38792c569`, 2025-11-01), `ImportSoundsButton.jsx`, samples.mdx [B26] |
| `npx @strudel/sampler [--json] [--flat] [--dir]` | Node HTTP server on 5432 with CORS `*`, serving `wav/mp3/ogg`. Banks = parent folder, or the full sub-path with `--flat`. `--json` writes `strudel.json`. **Arrays only; no pitch detection.** | [V] `packages/sampler/sample-server.mjs` (`adcbf9240e`, 2026-08-05) [B27] |
| `registerSoundfonts()` / `setSoundfontUrl()` | webaudiofont `.js` presets only (§5.3.1) | [V] |
| `loadSoundfont(url)` + `pattern.soundfont(sf, n)` | In the REPL eval scope (`website/src/repl/util.mjs` imports `@strudel/soundfonts`). Parses a **real `.sf2`** with sfumato/soundfont2 and plays preset `n % presets.length` via `startPresetNote`. **This bypasses superdough**: sfumato's `applyOptions` does `panner.connect(ctx.destination)`, so no Strudel effects or orbits apply. Zone choice is by key range only (`isActiveZone`). Velocity is fixed (default 0.3). Loop mode 1 and the DAHDSR volume envelope are honoured. The `registerSound` integration is commented out. Sample data is read as raw `int16`, so **SF3 (Ogg) is presumably unsupported** [I]. | [V] `packages/soundfonts/sfumato.mjs` (`e3680b96de`, 2025-06-30); sfumato `src/index.ts` [B28] |

#### B5.4.8 What survives conversion into `strudel.json`

| Multisample feature | Expressible natively? | How |
|---|---|---|
| Key zones with root notes | Approximately | One key per root note. Zone boundaries become midpoints between roots, with ties going to the first-listed key. Explicit `lokey`/`hikey` that are off-centre are lost. |
| Velocity layers | No (gain only) | Arrays per key ordered soft to loud, plus `.n(layer)` in generated code. Or a custom `registerSound`. |
| Round robins | Partly | Arrays plus `n` patterns (e.g. `irand`, cycling `n`). |
| Sustain loops (per zone) | No | Pattern-level `loop/loopBegin/loopEnd` is a fraction per hap. Pre-render long sustains or use a custom sampler. |
| Fine tune per zone | No | Bake it into the audio (resample) at conversion time. |
| Release triggers, legato, key-switches, CC switches | No | Drop them, or use a custom sampler. |
| Amp/filter envelopes, LFOs | Pattern-level only | Emit `.attack().decay().sustain().release()`, `.lpf()`, `.lpenv()` etc. per instrument. |
| One-shot vs sustained | Yes | Omit `clip`/`release` for one-shot, or emit `.clip(1)` / `.release()` for note-length behaviour. |

---


---

## B6. Free, redistributable multisampled instrument libraries (licence audit)

*Contributed by sub-agent C; citations prefixed [C#].* Key distinction: "royalty-free" (use in your music) ≠ "redistributable" (re-host or re-package the samples); hosting a converted preset is distribution.

### B6.0 Decision-relevant findings

1. **Clean core: CC0, re-hostable, commercial OK, no attribution needed.**
   - VSCO-2 CE and VCSL, including VCSL Keys, Virtuosity Drums and Osiris Piano, all from Versilian [V].
   - Every free Karoryfer library except Marie Ork [V].
   - Most FreePats instruments [V].
   - Upright Piano KW [V].
   - Sonic Pi's bundled samples [V].
   - Together these cover most GM families, but there are gaps (listed in §3).
2. **Attribution tier: CC BY, re-hostable with credits.**
   - Pianos: Salamander Grand Piano V3 (CC BY 3.0) [V], YDP Grand (CC BY 3.0) [V], Greg Sullivan E-Pianos (CC BY 3.0) [S], Headroom Piano (CC BY 4.0) [S].
   - Drum kits: DrumGizmo's kits (CC BY 4.0) [V], plus the stereo MuldjordKit on FreePats [V].
   - Woodwinds and harp: MTG Solo Sax and Ixox Flute (CC BY 4.0) [S]; EtherealWinds Harp II CE (CC BY 4.0) [V].
   - Datasets: TinySOL (CC BY 4.0) [V], Good-sounds (CC BY 4.0) [V], NSynth (CC BY 4.0, but 16 kHz only) [V].
3. **Complete-GM fallback: permissive SoundFonts.** These cover all 128 GM programs plus drum kits, but conversion to plain sample maps loses their synthesis programming.
   - FluidR3_GM: MIT [V].
   - FluidR3Mono and MuseScore_General, which is what MuseScore 4 ships as "MS Basic": MIT, keeping the acknowledgements [V].
   - GeneralUser GS v2.0.3: custom permissive licence that explicitly allows software inclusion and modification. Its author openly says he is not 100 % sure of every sample's origin [V].
4. **Copyleft kits: OK to host if the converted pack keeps the licence.**
   - Salamander Drumkit and AVL Drumkits: CC BY-SA 3.0. Both authors say share-alike applies only to modified samples or library formats, which a converted pack is [V].
   - FreePats GM sets: GPLv3+ with a sound exception [V].
5. **Not redistributable, or non-commercial only.** These must not be hosted; leave them for users to load from their own copies.
   - **Sonatina Symphonic Orchestra.** CC Sampling Plus 1.0, retired by CC on 2011-09-12. It allows sharing verbatim copies only non-commercially and allows only "highly transformative" derivatives. Its sources also include Philharmonia samples [V].
   - **Virtual Playing Orchestra** inherits SSO's and Philharmonia's terms [V].
   - **Philharmonia**: "must not be sold or made available 'as is' (i.e. as samples or as a sampler instrument)" [V].
   - **Pianobook**: the EULA forbids redistribution, including "reformatted for use in another sampler" [V].
   - **Arachno**: "private, non-commercial purposes only"; samples taken from Roland, Korg and Yamaha gear [V].
   - **Timbres of Heaven**: "may not be distributed on any site without the express written permission" [V].
   - **FatBoy** describes itself as a "free, non commercial SoundFont" [V, archived page].
   - **jRhodes3**: CC BY-NC(-SA) 4.0 for distributing the samples. There is a special BY-SA grant for Strudel only [V].
   - **Maestro Concert Grand**: "All rights reserved… may not modify and spread" [V].
   - **OrchideaSOL**: audio is under the Ircam Forum licence [V].
   - **Tone.js "casio" set**: BY-NC-SA [V].
   - **99Sounds-style packs**: "You do not have the right to… redistribute (even for free)" [V].
6. **Aggregator and repackager labels are unreliable.**
   - danigb/samples labels the jRhodes samples **CC0**. Neither jRhodes3 licence version ever said that: both say CC BY-NC(-SA) [V].
   - midi-js-soundfonts labels FatBoy "CC BY-SA 3.0", but FatBoy's own page says "non commercial" [V]. It labels Musyng Kite "CC BY-SA 3.0", while Musical Artifacts lists it as WTFPL by an "Unknown" author [V].
   - The Discord SFZ GM bank tags the Greg Sullivan piano "CC0", against CC BY 3.0 elsewhere [V].
   - **Rule:** only record a licence when you have traced it to the original author's statement.
7. **Provenance rule worth adopting.** FreePats' policy on "samples of samples" excludes sounds recorded from sample-based instruments (ROM workstations, sample CDs) unless the original copyright holder has explicitly allowed it [V]. This rule disqualifies most of the large "free GM" SoundFonts: Arachno, FatBoy, Musyng Kite, Tyros/SC-55 rips [R] and SGM [R].

---

### B6.1 Summary licence table

How to read the columns:
- **Host converted?** Whether we may re-host a strudel.json pack with transcoded audio.
- **Comm.** Whether commercial use is allowed.
- **Attr.** Whether attribution is legally required.

| Library | Licence as stated | Host converted? | Comm. | Attr. | Latest version / date | Size | Formats | GM coverage | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| VSCO-2 CE (Versilian) | CC0 1.0 (LICENSE) [V] | Yes | Yes | No (credit requested) | 1.1.0 (GH release 2019-01-17; samples 2016) | WAV in master ≈3.24 GB / 3,187 files; site "3 GB" | WAV, SFZ (+3rd-party DS, Kontakt…) | Strings, brass, woodwinds, organ, upright pianos, mallets, timpani, harp | **Core** |
| VCSL (Versilian) | CC0 1.0 (LICENSE added 2026-01-14) [V] | Yes | Yes | No | v1.2.2-RC (2019-01-03); repo active | WAV in master ≈6.16 GB / 4,282 files; site "5 GB" | WAV, SFZ | Pianos, harpsichords, organs, mallets, harps, zithers, recorders, sax, harmonica, world, lots of percussion | **Core** |
| VCSL Keys | CC0 [V] | Yes | Yes | No | n/d | 680 MB FLAC | SFZ+FLAC | 3 grands, 2 uprights, 5 harpsichords | Core |
| Virtuosity Drums (Versilian + Karoryfer) | CC0 [V] | Yes | Yes | No | repo push 2026-04-21 | 1.1 GB | SFZ | Jazz kit, 6 mics | Core drums |
| Osiris Piano (Versilian + Karoryfer) | CC0 [V] | Yes | Yes | No | beta 0.925 (2026-07-04) | repo ≈437 MB | SFZ | Piano | Candidate (beta) |
| EtherealWinds Harp II CE | CC BY 4.0 [V] | Yes | Yes | Yes | n/d | 400 MB | SFZ | Lever harp | Attribution tier |
| Karoryfer free libraries | CC0 ("all our free sample libraries", except Marie Ork) [V] | Yes | Yes | No | per lib; most repos 2022–2025 | 13 MB–962 MB each | SFZ (+Sforzando GUI) | Basses, guitars, sax, tuba, cello, double bass, drums, piano, organ-synth | **Core** |
| FreePats (most instruments) | CC0 per instrument; a few CC BY 3.0/4.0; one GPL+exception [V] | Yes (follow per-item licence) | Yes | per item | per item, 2016–2026 | 1–600 MiB each | SFZ+FLAC/WAV, SF2, some Hydrogen | Pianos, guitars, basses, organs, accordion, reeds, synths, ethnic, percussion | **Core** |
| FreePats GM set / GM percussion set | GPLv3+ with sound exception [V] | Yes (GPL terms) | Yes | GPL notices | 2022-10-26 / 2020-08-22 | SF2 227 MiB; SFZ+FLAC 127 MiB / perc 15–20 MiB | SF2, SFZ, H2 | Incomplete: 45 melodic + 43 perc entries; perc set 124/128 | Copyleft tier |
| Upright Piano KW (FreePats) | CC0 [V] | Yes | Yes | No | 2022-02-21 | SFZ+FLAC 32 MiB; SF2 27 MiB | SFZ, SF2 | Upright piano, 2 vel. layers | Core |
| Salamander Grand Piano V3 | CC BY 3.0 [V] | Yes | Yes | **Yes** (Alexander Holm) | V3 (2011); FreePats repack 2020-06-02 | 48k24 tar.bz2 1.45 GB; 44.1k16 489 MB; Ogg 78 MB; SF2 296 MiB | SFZ+WAV/FLAC, SF2, Ogg | Grand piano, 16 vel. layers | Attribution tier (best free grand) |
| Salamander Drumkit | CC BY-SA 3.0; SA "only applies if you modify the samples… or create new sample libraries" [V] | Yes, pack must be CC BY-SA | Yes | Yes | v1 (archive 2012-02-25) | 388 MB tar.bz2 | SFZ | Acoustic kit | Copyleft tier |
| YDP Grand (FreePats; Zenph/OLPC samples) | CC BY 3.0 [V] | Yes | Yes | Yes | 2016-08-04 | SF2 36 MiB | SF2 | Grand piano | Attribution tier |
| University of Iowa MIS | "may be downloaded and used for any projects, without restrictions" [V] | Yes (informal, permissive) | Yes | No | ongoing since 1997 (post-2011 sessions) | n/d | AIFF/WAV, scales or single notes | Orchestral winds, brass, strings, percussion, piano at pp/mf/ff | Usable source; needs editing |
| Philharmonia samples | "must not be sold or made available 'as is' (i.e. as samples or as a sampler instrument)" [V] | **No** | Use in music only | No | zip 2020-02-12 | all-samples.zip 261 MB | (zips) | Full orchestra + guitar/mandolin/banjo + percussion | **Avoid** |
| Sonatina Symphonic Orchestra (peastman fork) | CC Sampling Plus 1.0 (retired 2011) [V] | **No** for commercial-capable hosting (verbatim sharing non-commercial only) | Music: yes. Redistribution: non-commercial | Yes | v4.0 (2024-12-24); last commit 2026-08-22 | repo ≈1.3 GB | SFZ + WAV (16/44.1 stereo) | Full orchestra, piano, harp, choir, organ | **Avoid** (user-supplied) |
| Virtual Playing Orchestra | Mixed chain: Sampling+ (SSO), CC BY-SA 3.0/4.0, CC0, Iowa, plus Philharmonia samples [V] | **No** (author: keep "for personal use only or… given away for free") | Music: yes | Yes | wave files 3.2 / scripts 3.3 | 603 MB | SFZ | Full orchestra | **Avoid** (user-supplied) |
| FluidR3_GM | MIT (Frank Wen) [V] | Yes | Yes | Keep MIT notice | R3 (2000–02, 2008) | ≈145–148 MB SF2 | SF2 | Full GM + GS drum kits | GM fallback |
| FluidR3Mono_GM | MIT [V] | Yes | Yes | Keep notices | (MuseScore repo) | 23.7 MB SF3 | SF3 | Full GM | GM fallback (small) |
| MuseScore_General = MS Basic (MuseScore 4) | MIT; "acknowledgements… must be included in any derivative work" [V] | Yes | Yes | Keep notices | 0.2 (2020-05-13) | SF2 206 MB / SF3 38 MB; MS Basic.sf3 51.3 MB | SF2/SF3 | Full GM + GS extras + expressive presets | GM fallback (recommended) |
| GeneralUser GS | Custom "License v2.0": free use; "feel free to use it in your software projects, and to modify" [V] | Yes | Yes | No explicit requirement | v2.0.3 (repo 2026-02-23) | 32.3 MB SF2 (30.7 MB RAM) | SF2 | 261 presets + 13 kits | GM fallback (provenance caveat) |
| Arachno SoundFont | "private, non-commercial purposes only" [V] | **No** | **No** | n/a | 1.0 | 136 MB SF2 | SF2/sfArk | GM | **Avoid** |
| Timbres of Heaven | "may not be distributed on any site without the express written permission" [V] | **No** | n/a | n/a | 4.00(G) | n/d | SF2 (.7z) | GM/XG | **Avoid** |
| FatBoy | Self-description: "free, non commercial SoundFont"; samples by others [V archived]; midi-js claims CC BY-SA 3.0 [S] | **No** | **No** | n/a | 0.790 (2020 snapshot) | ≈300 MB | SF2 | GM/GS | **Avoid** |
| Musyng Kite | Conflicting: CC BY-SA 3.0 (midi-js) vs WTFPL (Musical Artifacts); author "Unknown" [S] | No (provenance unknown) | ? | ? | 2013 | 1.75 GB | sfpack/SF2 | GM | **Avoid** |
| Pianobook | EULA forbids distribution "as they exist in the library, reformatted for use in another sampler…" [V] | **No** | Music: yes | n/a | n/a | n/a | DS / Kontakt / SFZ | Varies | **Avoid** (user-supplied) |
| Freesound | Per sound: CC0 / CC BY (4.0) / CC BY-NC / Sampling+ (legacy) [V] | CC0/CC BY: yes. NC/Sampling+: no | per sound | CC BY: yes | live | n/a | WAV/FLAC/etc. | Gap filler (SFX, odd instruments) | Curate CC0 / CC BY only |
| DrumGizmo kits (CrocellKit, DRSKit, MuldjordKit, ShittyKit) | CC BY 4.0 [V] | Yes | Yes | Yes | CrocellKit 1.1, DRSKit 2.1, MuldjordKit 3.0 | CrocellKit 5.5 GB; sfz ports ≈329–719 MB | DrumGizmo XML (multichannel), SFZ ports, FreePats stereo SFZ/SF2/H2 | Acoustic kits | Attribution tier |
| AVL Drumkits | CC BY-SA 3.0; attribution "only required if you modify or fork the samples and library formats" [V] | Yes, pack must be CC BY-SA | Yes | Yes (for a converted pack) | 2023 editions (Hydrogen feed) | n/d | H2, SFZ, SF2, LV2 | Acoustic kits | Copyleft tier |
| Naked Drums (Wilkinson Audio, SFZ port) | CC BY 4.0 (stated by port) [S] | Yes (verify upstream) | Yes | Yes | port 2021 | repo ≈1.2 GB | SFZ (ARIA) | Kit, 10 RR, up to 5 vel. layers | Attribution tier (check) |
| Sam's Sonor | CC BY-SA 4.0 [S] | Yes, pack must be BY-SA | Yes | Yes | 2021 port | ≈35 MB | SFZ | Kit | Copyleft tier |
| SM Drums | "Public Domain" per sfzinstruments [S]; no statement found on author's site [U] | Unclear | ? | ? | v1.1 (Kontakt zip name) | 2.2+ GB | WAV/Kontakt/SFZ port | Kit | Hold until verified |
| Hydrogen drumkit feed (52 kits) | Per kit: 19 blank; 7 "Do not redistribute or publish the included samples"; 1 "All Rights Reserved"; the rest CC0/CC BY/CC BY-SA/GPL/WTFPL [V] | Per kit | per kit | per kit | live | small | .h2drumkit | Kits | Per-kit only |
| Sonic Pi bundled samples | CC0 (from Freesound; Arovane/TBD donations also CC0) [V] | Yes | Yes | No | live | ≈206 files | FLAC | Drums, misc, ambient, loops | Core (small) |
| nbrosowsky/tonejs-instruments | Code MIT; "SAMPLES RELEASED UNDER CC-BY 3.0" by repackager; sources VSCO2/Karoryfer/Iowa/Freesound (CC BY 4.0 + CC0) [V] | Yes (credit chain) | Yes | Yes | push 2023-06-01 | repo ≈1.7 GB | MP3/OGG/WAV | 19 instruments, few notes each | Low-quality fallback |
| Tone.js audio repo | No repo licence; per folder: salamander (Salamander, CC BY 3.0), berklee (OLPC, CC BY 3.0), casio (**CC BY-NC-SA 4.0**), drum-samples (cwilso port, licence not stated) [V] | Partly | partly | Yes | 2020-05-27 | small | MP3/OGG | Piano subset, misc | Use salamander/berklee only |
| gleitz/midi-js-soundfonts | Repo MIT; claims FluidR3_GM CC BY 3.0, MusyngKite CC BY-SA 3.0, FatBoy CC BY-SA 3.0 [S] | FluidR3 only (MIT upstream) | — | — | push 2022-03-09 | repo ≈5 GB | MIDI.js JS/MP3/OGG | GM | Use FluidR3 only |
| danigb/samples, smplr, smpldsnds | No repo licence. Per-folder claims, some wrong (jRhodes "CC0") [V]. DrumAbuse: "redistribution for archival and educational purposes" [V] | Only items whose upstream is verified | — | — | 2024–2026 | — | OGG/MP3 | Splendid piano, e-pianos, VCSL, drums | Verify per item |
| Splendid Grand Piano (AKAI) | "Public Domain samples by AKAI… released… in early 2000" [S]. MuseScore_General: "Public Domain (confirmed via AKAI rep.)" [S] | Probably yes | Yes | No | port 2024 | 77 MB (256 MB set) | SFZ+FLAC | Steinway, 4 vel. layers | Candidate (second-hand PD) |
| Greg Sullivan E-Pianos (CP80, Pianet T, Wurlitzer) | CC BY 3.0 "with the author permission" (port README) [S]; author site states no licence [V] | Yes (attribution) | Yes | Yes | 1999–2004 originals | 21.5 MB | SFZ+FLAC | EP, electric grand | Attribution tier |
| jRhodes3c / jRhodes3d | Distribution: CC BY-NC-SA 4.0 (3c) / CC BY-NC 4.0 (3d); music use free; **3c adds BY-SA grant "for Strudel software"** [V] | **No** (not Strudel) | Not for distribution | n/a | 3c licence 2025-11-25; 3d push 2026-07-13 | 18 MB / 92 MB | SFZ+FLAC | Rhodes | **Avoid** unless we get a grant |
| Headroom Piano | CC BY 4.0 (port; author permission "as long keeping the original instrument name") [S] | Yes | Yes | Yes | 2022 port | 156 MB FLAC | SFZ | Yamaha C3 grand, 5 vel. layers, 2 mics | Attribution tier |
| Maestro Concert Grand | "All rights reserved… You may not modify and spread this soundfont without the author's written permission" [V] | **No** | — | — | 2003 | 268 MB | SFZ port | Grand | **Avoid** |
| Discord SFZ GM Bank | Per-instrument CC0/CC BY only (policy) [V]. **118/128 melodic entries are sine placeholders** [V] | Yes (real entries) | Yes | per item | last commit 2024-03-04 | 262 MB | SFZ | 10 real melodic programs + 10 kits | Mine for CC0 items |
| TimGM6mb | GPL-2 (no sound exception) [V] | Technically yes, under GPL-2 | Yes | GPL | 2004/2010 | ≈6 MB [R] | SF2 | GM | Avoid (no exception; GPL-2-only) |
| Sonivox EAS (pedrolcl fork) | Apache-2.0 [V] | Yes | Yes | NOTICE | push 2026-10-01 | small | C library + built-in wavetable [R] | GM (low quality) [R] | Niche |
| NSynth | CC BY 4.0 [V] | Yes | Yes | Yes | TFDS 2.3.3 | full 73 GiB | 4 s mono 16 kHz WAV/TFRecord | 1,006 instruments, 11 families | Eval/training, not presets |
| TinySOL | CC BY 4.0 [V] | Yes | Yes | Yes | v6.0 (2020-01-31) | 1.03 GB | WAV 44.1/16 mono | 14 orchestral instruments, ordinario | Attribution tier (sparse) |
| OrchideaSOL | Audio: Ircam Forum License; metadata CC BY 4.0 [V] | **No** | ? | — | v2.0 (2020-04-05) | (via Ircam Forum) | WAV | 14 instruments + extended techniques | **Avoid** |
| Good-sounds | CC BY 4.0 [V] | Yes | Yes | Yes | v1.1 (2017-06-29) | 13.9 GB zip | FLAC 48k/32 mono | 12 instruments | Attribution tier (needs mapping) |
| Medley-solos-DB | CC BY 4.0 on Zenodo; clips cut from MedleyDB and solosDB [V] | Not a preset source | — | — | v1.2 (2019) | 7.9 GB | 3 s clips | 8 classes | Eval only (upstream terms differ) |
| OLPC sound samples v2 (Berklee, Zenph…) | CC BY 3.0 (archive.org metadata) [S] | Yes | Yes | Yes | 2008 | 4.58 GB 7z | WAV 44.1k | Piano multisamples, ethnic, voice, FX | Gap filler |
| 99Sounds | "You do not have the right to sell or redistribute (even for free)" [V] | **No** | Music: yes | — | — | — | WAV | — | **Avoid** |

---

### B6.2 Per-library details

#### B6.2.1 VSCO-2 Community Edition (Versilian Studios)
- **Licence [V]**
  - The site says: "Licensed under CC0 (Creative Commons Zero) you can do whatever you want with these samples." [C1]
  - The repo's LICENSE is CC0 1.0; GitHub detects it as `CC0-1.0` [C2].
  - The 2016 Readme.txt "Terms" section adds courtesy requests [C3]. These do not bind under CC0, but we should honour them:
    - "You are permitted to use these samples for ANY purpose. We ask that you do not sell the samples directly, and encourage you to keep any work done on improving the sample set open and public."
    - "Please provide credit to Versilian Studios/Sam Gossner, and/or Ivy Audio/Simon Dalzell where applicable, and link to the VSCO: CE homepage."
- **Versions [V]**
  - GitHub release 1.1.0 is dated 2019-01-17. The last sample update ("Sample Update v1.1.0") is 2016-10-23, and the last push 2021-04-06 [C2].
  - The site calls the product "Chamber orchestra 2.1.1 Community Edition" [C1].
- **Size and content [V]**
  - Computed from the git tree: master holds about 3.24 GB of audio in 3,187 files. The Readme says the 1.1.0 total is 3,138 samples [C2][C3].
  - Contents:
    - Brass: F horn, tenor trombone, an old trombone, trumpet, tuba.
    - Strings: violin, viola and cello sections; solo violin; solo contrabass; harp.
    - Woodwinds: flute, oboe, clarinet, bassoon, piccolo.
    - Keys: organ, two uprights.
    - Percussion: glockenspiel, marimba, xylophone, timpani, VSCO 1 percussion.
- **Formats [V]:** WAV on master, SFZ on the `SFZ` branch and in the release. Third-party ports exist for Decent Sampler, Kontakt, Sampletank and Omnisphere [C1].
- **Quality [V/S]:** 44.1 kHz, 16- or 24-bit WAV [C1]. Velocity layers and round robins vary by instrument.
- **For Auralize:** core source for GM strings, brass and woodwinds.

#### B6.2.2 VCSL (Versilian Community Sample Library) and other Versilian free releases
- **VCSL licence [V]**
  - README: "This collection is under a Creative Commons 0 license. Essentially it's Public Domain- you can do whatever you want with these sounds (even make commercial software), no royalties, no credit, no special terms." [C5]
  - A formal CC0 LICENSE file was added on 2026-01-14, "as per request by user in issue #33" [C5].
  - The site adds that this "includes integrating it in projects such as generative music, DAWs, granular synthesizers, and samplers" [C4].
- **Versions and size [V]**
  - Release v1.2.2-RC is dated 2019-01-03 (SFZ auto-generated with Peter Eastman's CC0 tool) [C5].
  - Master holds about 6.16 GB in 4,282 files (computed). The site says "5 GB" [C4].
- **Design [V]:** "most articulations only have a single round robin and two to three velocity layers… each instrument weighs about 20-75 MB"; samples are 44.1/48 kHz, 16/24-bit, mostly sampled in whole tones [C5].
- **Coverage [V, from the git tree]**
  - Pianos: Steinway B grand (1.34 GB), Kawai grand, Knight and Yamaha uprights.
  - Five harpsichords, a pipe organ and a Renaissance organ.
  - Concert and folk harps, dan tranh, psaltery, strumstick.
  - Recorders, ocarinas, three Hohner harmonicas, tenor sax and saxello, didgeridoo.
  - Yamaha TX81Z FM patches: Clavisynth, FM Piano, Piano 1.
  - Mallets: glockenspiel, vibraphone, marimba, xylophone, tubular bells, hand chimes.
  - Kalimbas and mbiras, timpani, and a large drum and percussion set.
  - Missing: no bowed strings, brass, guitars or basses (VSCO-2 CE and Karoryfer fill these).
- **Strudel link [R]:** Strudel's default `vcsl` sounds come from this repository. I recall this; fork B5 verifies it.
- **Other Versilian free releases [V]**
  - **VCSL Keys:** CC0, "as a derivative of VCSL". 680 MB of FLAC: 3 grands, 2 uprights, 5 harpsichords [C6].
  - **EtherealWinds Harp II CE:** "a Creative Commons Attribution 4.0 International license". 400 MB [C7].
  - **Virtuosity Drums:** "open source (Creative Commons 0)", made with Karoryfer. 1.1 GB, 1,000 samples / 4,900 files, six mics, 4 round robins on cymbals [C8].
  - **Osiris Piano:** CC0 in its sfzinstruments repo; beta 0.925, 2026-07-04 [C69].
- **FAQ caveat [V]:** "you cannot distribute the actual commercial instruments or raw samples" [C9]. This covers Versilian's **commercial** products, not the CC0 releases, which carry CC0 LICENSE files.

#### B6.2.3 Sonatina Symphonic Orchestra (SSO)
- **Status [V]:** maintained by Peter Eastman with Mattias Westlund's permission. Latest release v4.0 (2024-12-24); last commit 2026-08-22. Stereo 16-bit/44.1 kHz, "most instruments… sampled in minor 3rds… most short articulations use at least 2x round robin" [C10].
- **Licence [V]:** LICENSE: "may be used and distributed under the terms of the Creative Commons Sampling Plus 1.0 license" [C10].
- **What Sampling Plus 1.0 allows and forbids [V, legal code [C11]]**
  - *Re-creativity permitted:* you may make Derivative Works that are "good-faith partial or recombined usage employing 'sampling,' 'collage,' 'mash-up'… that is highly transformative of the original". If you use the whole Work, it must be "an insubstantial portion" or transformed "into something substantially different". Such derivatives may be distributed, including commercially.
  - *Noncommercial sharing of verbatim copies permitted:* you may reproduce and distribute the Work itself, including inside Collective Works, but not "in any manner that is primarily intended for or directed toward commercial advantage or private monetary compensation".
  - *Prohibition on advertising:* "All advertising and promotional uses are excluded… except for advertisement and promotion of the Derivative Work(s) that You are creating".
  - Attribution and keeping the licence notice are required.
  - **Retired:** the CC page states "2011-09-12: Creative Commons has retired this legal tool and does not recommend that it be applied to works" [C11]. FreePats calls it "not a free license under the open source definition… rejected by the Debian Free Software Guidelines" [C18].
- **What this means for Auralize [interpretation]**
  - Making music with SSO is fine.
  - A converted preset (same samples, remapped or transcoded) is not "highly transformative", so it counts as a verbatim copy. Verbatim copies may only be shared non-commercially.
  - The brief requires that anything we ship allows commercial use, so SSO must not be bundled or hosted.
- **Provenance problems [V]:** Westlund's README lists the sources as Iowa MIS, MSLP, **Philharmonia samples** (which forbid making them available "as is"; §2.8), "The Complete K2000", Freesound packs and old SoundFonts. He also writes: "In the case of a few very old soundfonts I have no idea who the original authors were or what licensing might apply." [C10]
- **Verdict:** avoid; users may load their own copies.

#### B6.2.4 Virtual Playing Orchestra (VPO) and No Budget Orchestra
- **Sources and licences [V]**
  - VPO combines SSO (Sampling+), extra Westlund samples (CC BY-SA 3.0), No Budget Orchestra (CC BY-SA 4.0 per VPO), VSCO2 CE (CC0), the University of Iowa, and "Philharmonia Orchestra" samples [C12].
  - Redistribution policy: "you can safely copy, redistribute, modify whatever you want provided appropriate credit is given… and that any derived samples or library is kept for personal use only or is given away for free… I do not feel it is right to repackage and sell this library in part or in whole for profit." [C12]
- **Version [V]:** wave files v3.2 (603 MB), SFZ scripts v3.3 [C12].
- **Verdict:** avoid hosting. Its terms only allow free, non-commercial redistribution, and it still carries the Sampling+ and Philharmonia restrictions.
- **No Budget Orchestra [U]:** the original bandshed.net directory now only lists `timbales.zip` [C41]. Its licence was checked only via VPO's statement.

#### B6.2.5 Salamander Grand Piano and Salamander Drumkit (Alexander Holm)
- **Grand Piano V3 [V]**
  - archive.org lists the licence as `http://creativecommons.org/licenses/by/3.0/`; the README text says "Licence: CC-by" [C13].
  - Recording: Yamaha C5, 48 kHz/24-bit, "16 Velocity layers Sampled in minor thirds", with release and resonance samples.
  - Downloads: 48k24 tar.bz2 1,448 MB; 44.1k16 489 MB; Ogg Vorbis 78 MB. Dated 2011-08-12 in the metadata [C13].
  - FreePats repack "V3+2020-06-02" [C16]: SFZ+FLAC 707 MiB, SFZ+WAV 1.18 GiB, 44.1 kHz variant 394 MiB, SF2 296 MiB.
  - Attribution is required ("Alexander Holm"), and under CC BY 3.0 a transcoded or remapped pack should say it was modified.
  - **Strudel link [R]:** Strudel's default piano is, as I recall, a Salamander subset; B5 verifies. The Tone.js `audio/salamander` folder is a 30-note MP3/OGG subset of V3 (≈9 MB) whose README is the Salamander README [C46].
  - **Accurate-Salamander Project:** listed as CC BY, 1.6 GB [C33] [S].
- **Drumkit [V]**
  - archive.org lists `by-sa/3.0`, 388 MB tar.bz2, published 2012-02-25 [C14].
  - The original README (mirrored by endolith) says: "Licence: CC BY-SA… The 'share-alike' condition in the license only applies if you modify the samples themselves or create new sample libraries with them. Produced Music and other non-sample-library works can be licensed at will" [C15].
  - A converted Strudel pack is "a new sample library", so it must be released under CC BY-SA 3.0 with credit.

#### B6.2.6 FreePats (freepats.zenvoid.org)
- **Policy [V]**
  - Accepted licences: CC0 (preferred), CC BY 4.0/3.0, and the deprecated "GPL + exception" [C17].
  - The GPL exception text: "As a special exception, if you create a composition which uses these sounds, and mix these sounds or unaltered portions of these sounds into the composition, these sounds do not by themselves cause the entire composition as a whole to be covered by the GNU General Public License…" [C17]
  - FreePats rejects ShareAlike, NoDerivatives, Sampling+, unlicensed files and "samples of samples" [C18].
- **Per-instrument licences [V, category pages [C20]]**

| Instrument | Version | Licence |
|---|---|---|
| Upright Piano KW | 2022-02-21 | CC0 |
| YDP Grand Piano | 2016-08-04 | CC BY 3.0 |
| Salamander Grand Piano | V3+2020-06-02 | CC BY 3.0 |
| Old Piano FB (honky-tonk) | 2020-04-01 | CC0 |
| FM Synthesized Piano #1 / #2 | 2019 / 2016 | CC0 |
| Glass, Hang, Tubular Bells (VCSL-based), Xylophone (VCSL-based) | various | CC0 |
| Button Accordion HN | 2024 | CC0 |
| Drawbar / percussive / rock organ emulations; church organ emulation | 2019 | CC0 |
| Spanish classical guitar | 2019-06-18 | CC0 |
| **FSS Steel-String Acoustic Guitar** | 2020-05-21 | **GPLv3+ with exception** |
| Ukulele | 2026-08-11 | CC0 |
| Bass Guitar YR (pick and finger) | 2019 | CC0 |
| FSBS Electric Guitar Clean #1, Clean #2 (Jazz), Direct, Distorted #1/#2 | 2022 / 2026 | CC0 |
| Concert Harp (VCSL) | 2020 | CC0 |
| Clarinet, Tenor Saxophone (VCSL) | 2019–2020 | CC0 |
| Ocarina, Wooden Recorder | 2020–2024 | CC0 |
| Synth bass (Lately Bass, #1, #2), synth brass, synth FX (Goblins, Soundtrack, Sci-Fi, Crystal) | various | CC0 |
| Synth leads (Bass & Lead, Fifths, Square, Calliope), synth pads (Choir, Sweep, New Age, Bowed), synth strings #1/#2 | various | CC0 |
| Bagpipe, Jaw Harp, Kalimba | various | CC0 |
| **MuldjordKit (stereo)** | 2020-10-18 | **CC BY 4.0** |
| Synthesizer percussion; timpani (VCSL); world percussion | various | CC0 |

- **GM sets [V]**
  - **FreePats General MIDI set** (2022-10-26): "GNU General Public License version 3 or later, with a special exception". It is **incomplete**, with "45 entries for the melodic sound set and 43 entries for the percussion kit". Sizes: SF2 227 MiB, SFZ+FLAC 127 MiB, SFZ+WAV 176 MiB [C19].
  - **GM percussion set** (2020-08-22): same licence; 124 of 128 percussion entries (cuica and timbales missing) [C19].
- **Quality notes [V]:** pages give "Best quality" and "Small size" variants. Some instruments use round-robin or randomised layers; Upright KW has 2 velocity layers.
- **For Auralize:** an excellent CC0 source for guitars, basses, organs, accordion, synths and world instruments. Keep the GPL items (the GM set and FSS guitar) separate and add GPL notices.

#### B6.2.7 University of Iowa Electronic Music Studios MIS
- **Terms [V]:** "Since 1997, these recordings have been freely available on this website and may be downloaded and used for any projects, without restrictions." [C21]
  - This is informal but explicitly unrestricted. FreePats warns that informal licences "should be taken with caution" [C18]. Still, Iowa material is widely re-hosted: Karoryfer's CC0 Scarypiano, tonejs-instruments, VPO.
- **Specs [V]**
  - Before 2011: 16-bit/44.1 kHz mono, Neumann KM 84, anechoic chamber, notes edited into chromatic-scale files.
  - From 2011: 24-bit/96 kHz stereo (three Earthworks QTC-40 mics in a Decca tree), single-note files.
  - Dynamics: pp, mf and ff across the range [C21].
- **For Auralize:** usable, but it needs segmentation, trimming and looping work. Sounds are dry (anechoic).

#### B6.2.8 Philharmonia Orchestra sound samples
- **Terms [V]:** "You are free to use these samples as you wish, including releasing them as part of a commercial work. The only restriction is that they must not be sold or made available 'as is' (i.e. as samples or as a sampler instrument)." [C22]
- **Size [V]:** all-samples.zip is 260,849,422 bytes, last modified 2020-02-12 [C22]. The format and sample count were not checked [U].
- **Verdict:** **avoid**; this forbids exactly what Auralize would do. It also contaminates SSO and VPO (§2.3–2.4).

#### B6.2.9 FluidR3_GM and FluidR3Mono
- **Licence [V]:** "I hereby release Fluid under the MIT license" (Frank Wen; copyright 2000-2002, 2008) [C23][C27].
- **Provenance [V]:** "Fluid was constructed in part from samples found in the public domain that I edited/cleaned/remixed/programmed and largely from recordings of my own" [C23]. No independent audit exists.
- **Size [V/S]:** Debian `fluid-soundfont-gm` 3.1-6 has an installed size of 145,170 kB [C24]; midi-js-soundfonts gives "148 MB uncompressed" [C47]. FluidR3Mono_GM.sf3 (Michael Cowgill's mono conversion, MIT) is 23.7 MB in MuseScore's repo [C28].
- **Note [V]:** midi-js-soundfonts calls its FluidR3 render "Creative Commons Attribution 3.0" [C47]. The upstream licence is MIT, so follow MIT and keep the notice.

#### B6.2.10 GeneralUser GS (S. Christian Collins)
- **Licence text, "GeneralUser GS v2.0.3 / License v2.0" [V] [C25]**
  - "You may use GeneralUser GS without restriction for your own music creation, private or commercial… Please feel free to use it in your software projects, and to modify the SoundFont bank or its packaging to suit your needs."
  - On samples: "some were taken from other banks freely (and legally) available on the Internet… I cannot be 100% sure where all of the samples originated, although I do know that none of them came from commercially published SoundFont packages or sample CDs… This uncertainty may concern you if you intend to use GeneralUser GS in a commercial software product."
  - On hosting: "please do not link directly to my download files. Either link to my website, or provide your own local copy instead."
- **Version and size [V]:** v2.0.3; repo commit "Update SoundFont to v2.0.3" on 2026-02-23. The SF2 is 32.3 MB, with "261 instrument presets and 13 drum kits… (30.7 MB of RAM)" [C25].
- **Quality note [V]:** "makes heavy use of SoundFont synthesis and modulator features… more dependent on having a standards-compliant synth" [C25]. Exporting it to plain sample maps loses that programming.

#### B6.2.11 MuseScore_General and MS Basic (MuseScore 4)
- **Licence [V]:** "MuseScore_General.sf2 is shared under the MIT license as described in COPYING, as was FluidR3Mono and FluidR3 before it… The acknowledgements and copyright notices above must be included in any derivative work." [C27]
- **Credits [V]:** FluidR3 by Frank Wen; mono conversion by Michael Cowgill; adaptation by S. Christian Collins; temple blocks by Ethan Winer; drumline cymbals by Michael Schorsch.
- **MS Basic [V]**
  - MuseScore's repo ships `share/sound/MS Basic.sf3` (51,278,610 bytes). Its `MS Basic_License.md` is the MuseScore_General v0.2 licence ("Current version: 0.2 13th May 2020"), and `SF_VERSION` is 0.2.0 [C28].
  - So MS Basic is MuseScore_General v0.2 under the MIT licence.
- **Sizes [V]:** osuosl serves MuseScore_General.sf2 at 206 MB and .sf3 at 38 MB, plus `MuseScore_General_Sample_Sources.csv` [C27].
- **Provenance [V]:** the CSV credits each new preset. Examples:
  - Grand piano: "Samples: AKAI, edited by S. Christian Collins / Original License: Public Domain (confirmed via AKAI rep.)"
  - Collins' own analogue-synth waveforms.
  - VCSL cymbals (CC0).
  - "All instruments without attribution are still using samples from FluidR3Mono" [C27].
- **Verdict:** the best complete-GM fallback with a clean licence.

#### B6.2.12 Arachno SoundFont (Maxime Abbey)
- **Terms [V]:** "You're free to use Arachno SoundFont in any of your projects. But, please be aware that this bank is primarily distributed for private, non-commercial purposes only, as it uses portions from other authors. If you want to use it for commercial purposes, please obtain a written consent from the original authors…" [C29]
- **Provenance [V]:** the documentation describes presets "probably sampled from a Roland Sound Canvas module", "grabbed the sample from [the Korg M1]", the Yamaha DX7 "Thrang" preset, and a Fairlight choir [C29].
- **Size [V]:** 136 MB SF2 (78.7 MB sfArk), version 1.0.
- **Verdict:** **avoid.** It is non-commercial and built from samples of commercial instruments.

#### B6.2.13 Karoryfer Samples
- **Licence [V]:** "All our free sample libraries are under a Creative Commons Zero license. Older downloads may include a less permissive license, but we changed that and now they are all CC0. Only Marie Ork has a different license…" [C30]
  - The sfzinstruments mirrors carry CC0-1.0 LICENSE files [C32].
  - Older readmes still say "Royalty-free for all commercial and non-commercial use"; the CC0 relicensing supersedes them.
- **Libraries [V; size = GitHub repo size, approximate, includes history]**
  - Basses: Black And Blue Basses (962 MB), Big Little Bass (251 MB), Meatbass (double bass, 244 MB), Sneakybass (double-bass pizz, 325 MB), Pastabass (300 MB), Fashionbass (302 MB), Growlybass (160 MB), Swagbass (138 MB), Ergo (electric upright bass, 191 MB), D. Smolken double bass (253 MB).
  - Guitars: Emilyguitar (99 MB), Shinyguitar (351 MB), Black And Green Guitars (Gretsch and Hofner, 444 MB).
  - Winds and strings: Bear Sax (1926 Conn baritone, 124 MB), Weresax (188 MB), War Tuba (104 MB), Karoryfer x Bigcat cello (126 MB).
  - Keys and synths: Scarypiano (Iowa-based, 341 MB), Cowsynth (13 MB), Caveman Cosmonaut (Unitra organ synth, 93 MB).
  - Drums: Big Rusty Drums (2.3 GB per shop page; repo 589 MB), Swirly Drums (821 MB), Unruly Drums (644 MB), Frankensnare (329 MB), Gogodze Phu I/II, The Hat With The Phat.
  - Folk: Squidpipes (bagpipe), Horse Pulse (tagelharpa), cithara barbarica (lyre), Aliexpress erhu, Hungarian zither, ganjo.
  - Vocals: 272 Merry Orks (female death-metal vocals).
- **Quality:** typically several velocity layers and round robins, for example Meatbass "five velocity layers and two round robins" [V].

#### B6.2.14 Pianobook
- **EULA §5 [V] [C31]**
  - "This license expressly forbids resale or other distribution of the Products or their derivatives, either as they exist in the library, reformatted for use in another sampler, or mixed, combined, filtered, re-synthesised or otherwise edited, for use as sounds, multi-sounds, samples, multi-samples, sound sets, programmes or patches in a sampler…"
  - "You may not sell any Product(s), or give away any Product(s) for use by any other person(s)…"
  - Uploaded material may be remixed and re-uploaded "to pianobook.co.uk only".
- **Verdict:** **avoid.** A user may load their own copy locally, but Auralize must never upload, sync or share it.

#### B6.2.15 SFZ Instruments GitHub org (per-repo licences)
Source: the GitHub org listing via the core API [C32]. The repo's licence file is quoted where the API showed NOASSERTION or none.

| Licence | Repos |
|---|---|
| **CC0** | All karoryfer.* repos, dsmolken.double-bass, virtuosity_drums, Osiris_Piano, Karoryfer.TheHatWithThePhat, zamenhof_stickmusterstuch_error, body_percussion, ganjo, aliexpress-erhu, cithara-barbarica, hungarian_zither, legato_vocal_tutorial, sfztemplates |
| **CC BY 4.0** | DrumGizmo.DRSKit, DrumGizmo.MuldjordKit, WilkinsonAudio.NakedDrums, BengtNilsson.HeadroomPiano, MTG.SoloSax, Ixox.Flute, kinwie.dim-cabasa |
| **CC BY 3.0** | GregSullivan.E-Pianos (README); SalamanderGrandPiano (licence file) |
| **CC BY-SA 4.0** | SamsSonor |
| **Unlicense** | jlearman.SteelDrum (v2, 2026-10-01) |
| **Non-commercial** | jlearman.jRhodes3c / 3d (§2.19); Project16Rickenbacker4001 ("CC BY-NC-SA 3.0, modified") |
| **Sampling+** | GTownChurchSamplingProject |
| **All rights reserved** | MatsHelgesson.MaestroConcertGrandPiano (§2.20) |
| **Claimed public domain** | SplendidGrandPiano ("Public Domain samples by AKAI"), SMDrums ("Public Domain" per site; README missing) |
| **No licence found** (treat as all rights reserved) | Kastendieck.SteelDrum, Terkelsen.Mandolin, Terkelsen.Marimba, OvationGuitar, Clavecin, OrgueEglise, DamiensFunkyGuitar, Krumhorn, PickedLapharp, Starbirth.KuduShofar, TicTokMen.*, FlameStudios.Kay5StringBanjo, EthanWiner.Soundfonts |

- **Ethan Winer's originals [V]:** the upstream page says "made available for you to use in any way you'd like, royalty free, including for commercial projects, with no attribution required" [C68].
- **Discord-SFZ-GM-Bank [V]**
  - Policy: "Only CC0, CC-BY, and equivalent licences are allowed… CC-NC is not permitted" [C67].
  - Of its 128 melodic `.sfz` files, **118 are placeholders** (`//dummy` with `sample=*sine`).
  - The 10 real ones (with their stated licences):
    - 001 Acoustic Grand (Salamander, CC BY)
    - 002 Bright (VCSL, CC0)
    - 003 Electric Grand ("CC0, Greg Sullivan", which conflicts with CC BY 3.0 in GregSullivan.E-Pianos)
    - 005 EP1 ("CC0, Jeff Learman", possibly a special contribution, but jRhodes3 is BY-NC)
    - 026 Steel guitar (Martin HD28 by Jeff Learman, CC0)
    - 034 Finger bass (Karoryfer Killer Bass, CC0)
    - 045 Tremolo strings and 046 Pizzicato strings (CC0)
    - 105 Sitar and 112 Shanai (CC0, Narayan Bhagawan Raikar)
  - Last commit 2024-03-04; 262 MB.

#### B6.2.16 Freesound
- **Licences [V]:** each sound has its own licence: CC0, CC BY, CC BY-NC, or the legacy Sampling+. Packs can mix licences [C34]. Sound pages now show "Attribution 4.0" for CC BY sounds [C45].
- **Filtering [V]:** APIv2 text search takes `filter=license:"Creative Commons 0"` or `license:"Attribution"`. Exclude `"Attribution NonCommercial"` and Sampling+. Downloading originals needs OAuth2 [C35].
- **API terms [V] [C36]**
  - "Terms for commercial use of the API will be negotiated on a case by case basis with UPF"
  - "Make limited intermediate copies of Content only as necessary…"
  - Don't "redistribute… Content in breach of the Content Licenses".
- **For Auralize [recommendation]:** curate CC0 and CC BY sounds offline, store their IDs, authors and licences, and host the packs under each sound's licence. Do not proxy the Freesound API from a shipped app, since commercial use of the API is negotiated separately.

#### B6.2.17 Free drum kits with clear licences
- **DrumGizmo [V] [C37]**
  - CrocellKit v1.1 ("Creative Commons Attribution 4.0 International License", 5.5 GB).
  - DRSKit v2.1 (CC BY 4.0, 13 microphones).
  - MuldjordKit v3.0 (CC BY 4.0).
  - ShittyKit (CC BY 4.0).
  - The sfzinstruments SFZ ports are of older v1.0 kits and say "don't contact the original authors" [C32].
  - FreePats' stereo MuldjordKit (2020-10-18, CC BY 4.0) comes in SFZ+FLAC (157 MiB), SFZ+WAV (223 MiB), H2 (131 MiB) and SF2 (53 MiB), with "velocity layers and randomized sounds" [C38].
- **Karoryfer kits (CC0) [V]:** Big Rusty, Swirly, Unruly, Frankensnare, Gogodze Phu I/II, The Hat With The Phat. Versilian and Karoryfer's **Virtuosity Drums** is also CC0 [C8][C30].
- **Salamander Drumkit:** CC BY-SA 3.0 (§2.5) [V].
- **AVL Drumkits (Glen MacArthur) [V] [C41]**
  - "AVL Drumkits are free to download and use and are licensed CC-BY-SA 3.0. NOTE! You are free to distribute or sell any music you create with these kits without attribution, that is only required if you modify or fork the samples and library formats themselves."
  - Formats: Hydrogen, SFZ, SF2, LV2; "5-10 velocity layers per kit piece".
  - The Hydrogen feed lists the 2023 editions as CC BY-SA [C39].
- **Naked Drums [S]:** CC BY 4.0 as stated by the SFZ port. It was "originally available free in Kontakt nki format"; the original author's terms were not checked [U] [C42]. Specs: 10 round robins, up to 5 velocity layers, multiple mics.
- **Sam's Sonor [S]:** CC BY-SA 4.0 [C32].
- **SM Drums [U]:** sfzinstruments says "Public Domain" [C43], but the authors' site shows no licence statement in the pages fetched.
- **Hydrogen official feed, 52 kits [V] [C39]**
  - Blank licence: 19 kits, including the Artemiy Pavlov "(sf)" kits.
  - "Do not redistribute or publish the included samples": 7 kits, including five Roland MC-307 rips.
  - "Copyright 2008 Orange Tree Samples, All Rights Reserved": 1 kit.
  - The rest are CC0, CC BY, CC BY-SA, GPL or WTFPL.
  - The kits bundled in Hydrogen's repo (GMRockKit, TR808EmulationKit) say only `<license>GPL</license>`, with no version and no sound exception [C40].
  - Rule: **per-kit review only.**
- **FreePats electronic percussion [V]:** "FreePats synthesizer percussion" (CC0) is synthesised electronic drums, a clean alternative to drum-machine sample rips [C20].
- **Drum machines [V]:** I found no drum-machine sample set with a verified clean licence. smplr's DrumAbuse repos say "a redistribution for archival and educational purposes — see the source collection for licensing details per machine" [C50]. Hydrogen's Roland MC-307 kits say "Do not redistribute". Prefer synthesised 808/909-style voices. B5 covers tidal-drum-machines.

#### B6.2.18 Web-audio repackagings
- **nbrosowsky/tonejs-instruments [V] [C44]**
  - Code: MIT. Samples: "SAMPLES RELEASED UNDER CC-BY 3.0".
  - Sources per `sample-source-info.txt`: VSCO2 (CC0), Karoryfer (now CC0), Iowa, and three Freesound packs. I checked those packs: flcellogrl cello (CC BY 4.0), quartertone classical guitar (CC BY 4.0), donyaquick harmonium (CC0) [C45].
  - Content: 19 instruments in MP3/OGG/WAV, few notes each, last push 2023-06-01.
  - Hostable with an attribution chain. Low fidelity, but the Freesound harmonium is useful for GM "Reed Organ".
- **Tone.js audio repo [V] [C46]**
  - No repo-level licence; "Links and licenses for the files are located in each collection's folder".
  - Folders: `salamander` (Salamander README, CC BY 3.0); `berklee` (OLPC Berklee, "Licensed under CC BY 3.0"); `casio` ("by Yotam Mann 2015", **CC BY-NC-SA 4.0**); `drum-samples` ("taken from https://github.com/cwilso/web-audio-samples", a Chromium port with no licence file found [U]).
- **gleitz/midi-js-soundfonts [V for the README text; S for the claims] [C47]:** repo MIT. Claims "FluidR3_GM… Creative Commons Attribution 3.0", "Musyng Kite… Attribution Share-Alike 3.0", "FatBoy… Attribution Share-Alike 3.0". Only FluidR3 has a verified licence upstream (MIT).
- **danigb/samples, smplr, smpldsnds [V] [C50]**
  - danigb/samples: "a compilation of permissive licensed samples… converted to ogg and mp3". It labels `jlearman/` "CC0 1.0", which is **wrong** (§2.19), and Splendid Grand "Public Domain".
  - smplr: "Samples are stored at https://github.com/smpldsnds". The smpldsnds repos mostly have no licence files. Their `soundfonts` README lists Musical Artifacts entries with claimed licences (e.g. GIGA FM GM "CC 4.0"); DrumAbuse is archival-only.
  - Treat every smplr asset as "verify upstream".

#### B6.2.19 Electric pianos
- **jRhodes3c and jRhodes3d (Jeff Learman) [V] [C51]**
  - Both LICENSE files: "This sample set is provided free for use as a musical instrument. You can use the sounds in any way in your works as an artist… To distribute the samples themselves, such as in an application, software instrument, or as a sample set, the jRhodes samples are licensed under CC BY-NC-SA 4.0" (3c; it links to the by-nc page). 3d says CC BY-NC 4.0. "To use the samples in a commercial product, please contact me".
  - On 2025-11-25, 3c added: "CC BY-SA license is granted for Strudel software (https://codeberg.org/uzu/strudel), including network linking as allowed by Strudel's GNU AFFERO GENERAL PUBLIC LICENSE."
  - Licence history check: the samples were never CC0. The first-release LICENSE files (2020) already said BY-NC(-SA).
  - **For Auralize:** we may not host them. The Strudel grant names the Strudel software; whether a separate Strudel-based app is covered is unclear, so ask jjlearman@gmail.com for an explicit grant. B5 should check whether Strudel's default sounds include jRhodes.
- **Greg Sullivan E-Pianos [S] [C53]:** CP80 v1.3, Pianet T v1.3, Wurlitzer EP200 v1.1. The port says they are published "with the author permission with the request for attribution", under CC BY 3.0. The author's own site calls them "Greg's free electric piano samples" with no licence text [V].
- **CC0 electric-piano alternatives [V]:** FreePats FM Synthesized Piano #1/#2; VCSL TX81Z "FM Piano" and "Piano 1"; or synthesise a Rhodes/DX tone in superdough.

#### B6.2.20 Other pianos
- **Upright Piano KW [V]:** CC0, 2022-02-21, by Gonzalo and Roberto. Kawai upright recorded with a Zoom H1; 2 velocity layers; SFZ+FLAC 32 MiB, SF2 27 MiB, small variants 2.9–6.0 MiB [C16].
- **YDP Grand [V]:** CC BY 3.0, built from the "Zenph Studios Yamaha Disklavier Pro Piano Multisamples for OLPC"; SF2 36 MiB [C16].
- **Splendid Grand Piano [S] [C52][C27]**
  - Port README: "Public Domain samples by AKAI… released as public domain in early 2000 by Akai company… 4 velocity layers".
  - MuseScore_General's sources CSV: "Original License: Public Domain (confirmed via AKAI rep.)".
  - No Akai primary statement was found. The risk is low; record it as public domain, confirmed second-hand.
- **Headroom Piano [S]:** CC BY 4.0. Yamaha C3, 5 velocity layers, 300 samples, 156 MB FLAC; "with the author's permission as long keeping the original instrument name" [C55].
- **Maestro Concert Grand [V]:** "All samples are Copyright © Mats Helgesson, 2003. All rights reserved. You may not sell this sound set… You may not modify and spread this soundfont without the author's written permission." **Avoid.** [C54]

#### B6.2.21 Other GM SoundFonts and the Musical Artifacts aggregator
- **Timbres of Heaven [V]:** "'Timbres Of Heaven' is created and developed by Don Allen, and may not be distributed on any site without the express written permission of Don Allen, or Wayne Knazek". Version 4.00(G). **Avoid.** [C56]
- **FatBoy [V, archived 2020 page]:** "FatBoy is my humble attempt to make the best possible free, non commercial SoundFont… most of its samples were recorded by others". Version 0.790, about 300 MB. The fatboy.site domain is now parked [C48]. **Avoid.**
- **Musyng Kite [S]:** Musical Artifacts lists `license: wtfpl` and `author: Unknown`; the description says it was assembled from "a lot of free samples out there" [C49]. midi-js-soundfonts says CC BY-SA 3.0. **Avoid.**
- **TimGM6mb [V]:** Debian copyright says "License: GPL-2". The author's statement: "I created some of the samples myself and all others are either public domain or fall under the terms of the GNU General Public License." [C57] There is no sound exception, and GPL-2-only cannot be relicensed. Keep it user-supplied only.
- **Sonivox EAS [V/R]:** pedrolcl/sonivox is Apache-2.0 and was pushed 2026-10-01 [C58]. That it bundles a small GM wavetable is from memory [R]. Low quality; only a licence-clean curiosity.
- **Musical Artifacts [V] [C49]**
  - Licences are declared by uploaders per artifact.
  - Spot checks found clearly unreliable entries, such as a game soundfont credited to "SEGA of America" and tagged GPL-v2, and an "XBOX GM Soundfont" credited to "Microsoft" and tagged CC BY 3.0.
  - Use it only to find leads, never as evidence of a licence.
- **Not verified [R]:** Tyros/PSR rips, SC-55 clones and SGM are, by name and my recollection, samples taken from commercial ROM instruments, so FreePats' rule excludes them. I did not find a clear licence for "Nice-Keys" [U].

#### B6.2.22 Datasets as sample sources
- **NSynth [V]**
  - Licence: "made available by Google Inc. under a Creative Commons Attribution 4.0 International (CC BY 4.0) license" [C59].
  - Content: 305,979 notes from 1,006 instruments "from commercial sample libraries". Each note is 4 s of monophonic audio at 16 kHz, MIDI pitches 21–108, velocities 25/50/75/100/127, held for 3 s.
  - Size: the full TFDS config is 73.07 GiB (v2.3.3).
  - Usable for classifiers, evaluation and preset auditioning, but 16 kHz is too low-fidelity for production presets.
- **TinySOL [V] [C60]:** CC BY 4.0; v6.0 (2020-01-31). 2,913 notes from 14 instruments (tuba, horn, trombone, trumpet in C, accordion, contrabass, violin, viola, cello, bassoon, B-flat clarinet, flute, oboe, alto sax), ordinario only. WAV 44.1 kHz/16-bit mono; 1.03 GB tar.gz.
- **OrchideaSOL [V] [C61]:** "The OrchideaSOL audio data can be used for creative purposes insofar at the use complies with the Ircam Forum License". Only the metadata is CC BY 4.0. **Do not host the audio.**
- **Good-sounds [V] [C62]:** CC BY 4.0; v1.1 (2017). 12 instruments recorded at UPF/Phonos, each semitone recorded several times; mono FLAC at 48 kHz/32-bit; 13.9 GB zip.
- **Medley-solos-DB [V] [C63]:** CC BY 4.0 on Zenodo; 3 s clips "extracted from the MedleyDB dataset… [and] solosDB". Evaluation only; it is not a preset source, and its upstreams carry their own terms [R].
- **OLPC Sound Samples v2 [S] [C64]:** archive.org metadata gives `licenseurl: by/3.0` and 4.58 GB. Contents include the Zenph Disklavier piano multisamples and the Berklee Sampling Archive volumes (ethnic, voice, FX…). The original OLPC wiki's per-collection licence text was not retrieved [U].

#### B6.2.23 Royalty-free but not redistributable, and plugin-locked freebies
- **99Sounds [V]:** "You do not have the right to sell or redistribute (even for free) the audio files downloaded from 99Sounds on their own or as a separate attachment from any of your work" [C65].
- **Versilian commercial products [V]:** "you cannot distribute the actual commercial instruments or raw samples" [C9].
- **Pianobook, Philharmonia, VPO** (above).
- **[R] Plugin-locked freebies** such as Spitfire LABS, BBC SO Discover and Berlin Free Orchestra. From memory, these are proprietary, EULA-restricted and bound to a plugin, so they can't be loaded or converted. EULAs not checked.

---

### B6.3 GM family coverage from shippable sources

**Preference order:** CC0, then CC BY, then MIT GM bank. "Gap" means I found no CC0 or CC BY multisample in the sources checked; use the MIT GM banks (FluidR3 / MS Basic) or a superdough synth patch instead.

| GM family (programs) | Best CC0 sources | CC BY / copyleft options | Gaps / fallback |
|---|---|---|---|
| Piano (1–8) | VCSL Steinway B / Kawai grands / uprights; Upright Piano KW; Old Piano FB (honky-tonk); VCSL harpsichords; FM EP (FreePats FM pianos, VCSL TX81Z) | Salamander V3 (best grand); YDP; Headroom; Greg Sullivan CP80 / Pianet / Wurlitzer (electric grand / EP) | Rhodes EP1: jRhodes not allowed, so FM or synth patch or MS Basic; Clavinet: gap (VCSL TX81Z Clavisynth approximates) |
| Chromatic perc. (9–16) | VCSL glockenspiel, vibraphone, marimba, xylophone, tubular bells, hand chimes; FreePats tubular bells, xylophone, glass, hang; VCSL psaltery / dan tranh (dulcimer-ish) | — | Celesta, music box: gaps (SSO celesta is Sampling+) |
| Organ (17–24) | FreePats drawbar / percussive / rock / church organ emulations; VCSL pipe + Renaissance organs; FreePats Button Accordion HN; VCSL Hohner harmonicas | tonejs-instruments harmonium (Freesound CC0) for reed organ | — |
| Guitar (25–32) | FreePats Spanish classical (nylon); FSBS Clean #1, Clean #2 Jazz, Distorted #1/#2; Karoryfer Emily / Shiny / Black-and-Green; Discord-GM Martin HD28 steel (CC0) | FreePats FSS steel-string (GPL+exception) | Muted guitar, harmonics: partial (Emilyguitar muting noises) |
| Bass (33–40) | D. Smolken double bass, Sneakybass, Meatbass (acoustic); Black And Blue Basses, Pastabass, Growlybass, Swagbass, Fashionbass, FreePats Bass Guitar YR pick/finger (electric); Karoryfer Ergo (fretless-ish); FreePats Synth Bass #1/#2, Lately Bass | — | Slap bass: gap |
| Strings (41–48) | VSCO-2 CE solo violin, violin / viola / cello sections, solo contrabass, harp; Karoryfer x Bigcat cello; VCSL concert / folk harp; VCSL / VSCO-2 timpani; Discord-GM tremolo and pizzicato (CC0) | EtherealWinds Harp II CE (CC BY 4.0); TinySOL strings (CC BY 4.0) | — |
| Ensemble (49–56) | VSCO-2 CE sections (strings 1/2); FreePats Synth Strings #1/#2; FreePats Synth Pad Choir | — | **Choir Aahs / Voice Oohs: gap** (no CC0 / CC BY acoustic choir found; SSO chorus is Sampling+); orchestra hit: build from VSCO-2 stabs |
| Brass (57–64) | VSCO-2 CE trumpet, tenor + old trombone, tuba, F horn; Karoryfer War Tuba; FreePats Synth Brass #1/#2 | TinySOL brass | Muted trumpet: gap; brass section: layer VSCO-2 |
| Reed (65–72) | VCSL tenor sax + saxello; FreePats tenor sax (VCSL); Karoryfer Bear Sax (baritone), Weresax; VSCO-2 CE oboe, clarinet, bassoon; FreePats clarinet | MTG Solo Sax (soprano / alto / tenor / baritone, CC BY 4.0) | English horn: gap |
| Pipe (73–80) | VSCO-2 CE piccolo, flute; VCSL baroque recorders, ocarinas; FreePats recorder, ocarina | Ixox Flute (CC BY 4.0) | Pan flute, blown bottle, shakuhachi, whistle: gaps (synthesise; VCSL ball whistle is 2 files) |
| Synth lead (81–88) | FreePats synth leads (square, calliope, fifths, bass+lead) | — | Best done with superdough oscillators |
| Synth pad (89–96) | FreePats pads (choir, sweep, new age, bowed) | — | superdough |
| Synth FX (97–104) | FreePats Goblins, Soundtrack, Sci-Fi, Crystal | — | superdough |
| Ethnic (105–112) | VCSL kalimbas / mbiras, dan tranh; FreePats bagpipe, kalimba, jaw harp; Karoryfer Squidpipes, erhu, ganjo, Hungarian zither; Discord-GM sitar, shanai (CC0) | — | Shamisen, koto: gaps (dan tranh approximates); banjo: ganjo / FlameStudios (unverified) |
| Percussive (113–120) | VCSL agogo, woodblock, toms, cymbals (reverse for 120), hand bells; jlearman.SteelDrum (Unlicense) | — | Taiko: approximate with VCSL bass drums; synth drum: synthesise |
| SFX (121–128) | Freesound CC0; Sonic Pi samples; VCSL ocean drum (seashore) | OLPC / Berklee FX (CC BY 3.0) | — |
| Drum kits | Karoryfer kits; Virtuosity Drums; VCSL percussion; FreePats world + synth percussion; Sonic Pi drums | DrumGizmo / MuldjordKit (CC BY 4.0); Naked Drums (CC BY 4.0 [S]); Salamander / AVL / Sam's Sonor (BY-SA); FreePats GM percussion (GPL+exc.) | Electronic drum machines: synthesise (no clean sample set verified) |

---

### B6.4 Recommended shortlist for Auralize (hosted strudel.json packs)

**Tier A: bundle or host by default (CC0)**
1. VSCO-2 CE (orchestral).
2. VCSL plus VCSL Keys (keys, mallets, world, percussion).
3. Karoryfer free libraries (basses, guitars, sax, tuba, cello, drums).
4. FreePats CC0 items (guitars, organs, accordion, synths, ethnic, upright KW, honky-tonk).
5. Virtuosity Drums.
6. Sonic Pi samples (drums and FX).
7. The verified CC0 items of the Discord GM bank (steel guitar, sitar, shanai, tremolo / pizzicato).
- Credit Versilian and Karoryfer anyway, as they ask.

**Tier B: host with an attribution manifest (CC BY)**
1. Salamander Grand V3: the default acoustic grand.
2. Greg Sullivan E-Pianos.
3. Headroom Piano and YDP.
4. DrumGizmo kits / FreePats MuldjordKit.
5. MTG Solo Sax and Ixox Flute.
6. EtherealWinds Harp II CE.
7. TinySOL and Good-sounds, to fill orchestral gaps.

**Tier C: full-GM fallback, so every GM program resolves to something**
- MS Basic / MuseScore_General v0.2 (MIT): preferred, since it is the newest and its provenance is documented per preset in the sources CSV.
- FluidR3Mono (MIT, 23.7 MB) as the size-constrained option.
- GeneralUser GS v2.0.3 is acceptable, but note its stated provenance uncertainty.
- Converting these to sample maps loses envelopes, filters and modulators. Re-create the main envelopes in Strudel parameters, or render notes with FluidSynth offline. Both are build-time tasks; their licences allow modification.

**Tier D: copyleft packs, opt-in, each kept as a separate pack**
- Salamander Drumkit, AVL Drumkits, Sam's Sonor: ship the converted pack under CC BY-SA.
- FreePats GM / percussion sets and the FSS guitar: ship under GPLv3+ with the exception. My reading [interpretation]: when shipping lossy transcodes, also publish the lossless originals and SFZ mapping as the "preferred form for modification".

**Compliance mechanics [recommendation]**
- Keep a `pack.json` sidecar beside each strudel.json listing:
  - licence SPDX id;
  - author or credit line;
  - source URL and version/date;
  - a "modified: converted/transcoded" note;
  - a "samples-of-samples checked" flag.
- Render a Credits panel and a `LICENSES/` folder from these sidecars.
- Licences hosted packs must never carry: NC, Sampling+, "no redistribution", or unknown.
- The AGPL covers Auralize's code; sample packs are separate works under their own licences [interpretation]. CC BY-SA and GPL packs therefore don't affect the app's licence, but each pack must keep its own terms.

---

### B6.5 Avoid, or leave as user-supplied only (load locally; never upload or sync)

- Sonatina Symphonic Orchestra (Sampling+, plus contamination from Philharmonia, K2000 and unknown SoundFonts).
- Virtual Playing Orchestra.
- Philharmonia samples.
- Pianobook.
- Arachno; Timbres of Heaven; FatBoy; Musyng Kite.
- jRhodes3c and 3d, unless we get a written grant.
- Maestro Concert Grand.
- Project16 Rickenbacker (BY-NC-SA); GTown Church (Sampling+).
- Tone.js `casio` (BY-NC-SA).
- OrchideaSOL audio (Ircam Forum licence).
- 99Sounds and similar "royalty-free" packs.
- Hydrogen kits marked "Do not redistribute" or with no licence.
- smplr DrumAbuse; the Mellotron archive [U]; cwilso drum samples [U].
- TimGM6mb (GPL-2, no sound exception).
- SM Drums, until its public-domain status is confirmed at source.
- All plugin-locked freebies [R]: Spitfire LABS, BBC SO Discover, Berlin Free Orchestra.
- SoundFonts that rip ROM instruments [R]: Tyros/PSR, SC-55, SGM and similar.

---

### B6.6 Could not verify / open questions

- **SM Drums:** no licence statement found on the authors' site. sfzinstruments says "Public Domain".
- **Naked Drums:** the original Wilkinson Audio terms were not checked; only the port's CC BY 4.0.
- **Greg Sullivan E-Pianos:** CC BY 3.0 rests on the port's claim of author permission. The author's site states no licence.
- **Splendid Grand:** public-domain status is confirmed only second-hand (Collins: "confirmed via AKAI rep."; kinwie's README).
- **No Budget Orchestra:** CC BY-SA 4.0 is known only via VPO. The original download is gone.
- **OLPC samples:** CC BY 3.0 comes only from archive.org metadata and FreePats' YDP page.
- **Accurate-Salamander:** CC BY per the sfzinstruments listing only.
- **Missing facts:** Philharmonia's format and sample count; Timbres of Heaven's size; DrumGizmo kit release dates.
- **jRhodes3c:** does the "Strudel software" grant cover a separate AGPL app built on Strudel? Ask Jeff Learman.
- **Choir Aahs / Voice Oohs:** no CC0 or CC BY acoustic choir multisample was found. Options: the MIT GM banks' choir, a FreePats synth choir pad, or commissioning or recording one.
- **Freesound API:** shipping in-app API search (as Strudel's `shabda:` does) needs a reading of Freesound's API terms on commercial use, which is "negotiated on a case by case basis". This is out of my scope; flagged for B5/B7.

---


---

## B7. User-pack formats and conversion

### B7.1 Format matrix

| Format | What it is | Strudel native? | Path into Auralize | Notes |
|---|---|---|---|---|
| **Folder of WAV/MP3/OGG/FLAC** | Plain files | Yes, as **unpitched arrays** (import folder, `@strudel/sampler`, Tauri `~/music`) [V] | Parse notes from file names or WAV `smpl`/`inst` chunks, or estimate f0, then build a pitched map | See §7.4 |
| **SF2** (RIFF, PCM) | E‑mu/Creative SoundFont 2 | Only the experimental `loadSoundfont` + `.soundfont()`, outside the FX chain [V] | Parse (spessasynth_core / soundfont2), extract samples and zones, write a pitched map; or render notes offline | Check the bank's INFO `ICOP` before shipping |
| **SF3** | SF2 with Ogg Vorbis samples, introduced by MuseScore. sftools README: "non standard and can be used only (so far) by MuseScore" (historical) [V] | No [I] | spessasynth_core reads and writes SF3 [V]; js-synthesizer with the `-with-libsndfile` build [V]; Polyphone and sftools convert [V] | |
| **SFZ** | Open text format plus WAV/FLAC/OGG | No | `@sfz-tools/core` `convertSfzToJson`, then a map | ConvertWithMoss reads and writes SFZ; Polyphone exports SFZ from SF2 [V] |
| **DecentSampler `.dspreset` / `.dslibrary` / `.dsbundle`** | Documented XML. `<DecentSampler><groups><group><sample path rootNote loNote hiNote loVel hiVel start end tuning volume pan trigger loopStart loopEnd loopCrossfade loopEnabled …/>` [V] [B29]. Samples are WAV/AIFF/FLAC. `.dslibrary` = ZIP of presets plus samples; `.dsbundle` = the same, uncompressed (per ConvertWithMoss docs) [V] [B30] | No | `DOMParser`, then a map (easy) | The player is free but closed-source [V]. Each library (e.g. Pianobook) has its own licence (item 6). |
| **Kontakt `.nki/.nkm/.nkx/.ncw`** | Native Instruments, proprietary | **No, and not planned.** The formats are undocumented and commercial libraries are **encrypted**. ConvertWithMoss can read **unencrypted** NKI/NKM for Kontakt 1, 1.5, 2–4.1.x, 4.2.2+ and 5–7, and "(Most) NCW", but "Encrypted files are not supported" [V] [B30]. NI's EULA also forbids using the samples "as a sound library for any kind of … virtual instrument, sample library, sample-based product" (§7.2) [V] | At most, let users convert **their own unencrypted** NKIs with ConvertWithMoss to SFZ at their own responsibility | |
| **Ableton Packs / Core Library** (`.alp`, `.adv` Sampler/Simpler presets) | Proprietary | No | ConvertWithMoss reads and writes "Ableton Sampler" [V] | **EULA bars use as a sample library** (§7.2) |
| **GarageBand / Logic** (Apple Loops, EXS24 `.exs`, CAF) | Proprietary | No | ConvertWithMoss reads EXS24 and CAF incl. ALAC/AAC [V] | GarageBand licence bars extraction and use outside the app (§7.2) |
| **FL Studio factory content** (DirectWave etc.) | Proprietary | No | ConvertWithMoss reads and writes "FL Studio DirectWave" [V] | Image-Line EULA: "for your use only with the Software" (§7.2) |
| DLS | Downloadable Sounds | No | spessasynth_core reads and writes DLS, and converts DLS↔SF2 [V] | |

### B7.2 Licence barriers in factory and commercial content

**Native Instruments EULA**, version 2026-07-01, §3.7 "Sound License Agreement". Wording comes from the WebFetch extraction; re-check it before relying on it legally [V] [B31]:
> "The provided samples, instruments and presets can be used for commercial or non-commercial music and audio productions without the prior permission from Native Instruments" … "The usage of this Product (in particular samples, instruments and presets) for the creation of a sound library or as a sound library for any kind of synthesizer, virtual instrument, sample library, sample-based product or other musical instrument is strictly prohibited." … "Individual samples, sound sets or audio loops may not be distributed (commercially or otherwise) standalone."

**Ableton EULA §5(3)** (WebFetch extraction) [V] [B32]:
> "use the materials … to create your own original musical compositions, provided that additional material is added, and the respective presets, sound samples, loops … will be significantly transformed." … "The materials are not to be resold, sublicensed, or otherwise distributed" … "The usage of any materials … for the creation of other sound packs, as a sound library for any kind of (software) synthesizer, virtual instrument, sample library, sample-based product or other musical instrument, is prohibited." … "You may not reformat, mix, filter, re-synthesize or otherwise alter any of the materials … for use in any kind of standalone commercial sampling product/package or software without the express written consent of Ableton."

**Apple GarageBand SLA**, EA1748, 03/10/2021. Verbatim from the PDF via pdftotext [V] [B33]:
> "…you may use the Apple and third party content, including individual samples, sound sets, audio loops, … ("Digital Materials"), contained in or otherwise included with the Apple Software, on a royalty-free basis, to create your own original soundtracks for your video and audio projects. … However, Digital Materials may not be commercially or otherwise distributed on a standalone basis, nor may they be repackaged in whole or in part as audio samples, sound libraries, sound effects or music beds. You may not use, extract or distribute, commercially or otherwise, on a standalone basis, any Digital Materials contained within or provided as a part of the Apple Software, or otherwise use the Digital Materials outside the context of its intended use as part of the Apple Software."

**Apple Logic Pro X SLA**, EA1004, §B "Sample Content". Verbatim [V] [B34]:
> "…all Sample Content included in the Apple Software may be used on a royalty-free basis to create your own original soundtracks for your film, video and audio projects. … however, individual Sample Content assets may not be commercially or otherwise distributed on a standalone basis, nor may they be repackaged in whole or in part as audio samples, clipart, music beds, sound effects, sound files, sound libraries, stock animation, or similar assets."

**Image-Line Software EULA**, web page, fetched 2026-10-05. Verbatim from the HTML text [V] [B35]:
> "These Digital Content are provided for your use only with the Software, for use as musical instruments and sound design elements, and for integration into, or use in development of, musical compositions. The Digital Content & Tools are not to be resold, sublicensed, or otherwise distributed, except as expressly provided herein. The usage of any mat Digital Content & Tools for the creation of other sound packs, as a sound library for any kind of (software) synthesizer, virtual instrument, sample library, sample-based product or other musical instrument, is prohibited."

**Implications for Auralize:**
- Never bundle or host any of this content.
- Do not offer importers that target these libraries. Even a user's private conversion would put their factory content into "a sound library for … a sample-based product", which the Ableton, NI and Image-Line clauses prohibit. GarageBand's terms and Image-Line's EULA also restrict use outside the host application.
- An importer for open formats (SFZ, SF2, DecentSampler, WAV) is fine. The user remains responsible for the rights to what they import. A UI warning is advisable [I].

### B7.3 Conversion and playback tools

| Tool | What it does for us | Licence (as stated) | Last release / commit | Size | Runtime | JS / WASM |
|---|---|---|---|---|---|---|
| **spessasynth_core** | Reads and writes SF2, **SF3** and DLS; DLS↔SF2; full modulators; MIDI/RMIDI/XMF; renders without WebAudio. **Best SF2/SF3 → `strudel.json` extractor or offline renderer.** | Apache-2.0 [V] [B36] | v4.3.22, 2026-08-24 [V] | 2.3 MB unpacked (npm) | Any modern JS env incl. Node [V] | Pure JS/TS |
| spessasynth_lib | WebAudio/AudioWorklet wrapper of the above | Apache-2.0 [V] | 4.3.14, 2026-08-18 [V] | 2.4 MB | Browser | JS |
| **js-synthesizer** + libfluidsynth | FluidSynth 2.4.6 compiled to WASM. SF2 always; **SF3 with `libfluidsynth-2.4.6-with-libsndfile.js`**; AudioWorklet; Node since 1.11.0 | Wrapper BSD-3-Clause; libfluidsynth **LGPL-2.1** [V] [B37] | 1.13.0, 2026-04-20 [V] | 6.9 MB unpacked | Browser and Node | JS + WASM |
| soundfont2 (Mrtenz) | SF2 parser in TS, "not fully compliant yet" with SF 2.01 | MIT [V] [B38] | 0.5.0, 2024-10-08 [V] | 0.53 MB | Node and browser | JS |
| soundfont2-esm (froos) | ESM fork of the above, used by sfumato 0.3 | MIT [V] | 0.6.0, 2026-04-12 [V] | 0.22 MB | | JS |
| sfumato | SF2 player on WebAudio (Strudel's `loadSoundfont`) | ISC [V] [B28] | 0.3.0, 2026-04-12. Strudel pins `^0.1.2` [V] | 15 KB | Browser | JS |
| sf2-parser (colinbdclark) | SF2 parser derived from gree/sf2synth.js | MIT (`MIT-LICENSE.txt`) [V] | last push 2018-05-14 [V]; not on npm under this name [V] | 107 KB repo | Browser | JS |
| webaudiofont (player) + webaudiofontdata | Player and pre-converted presets. The converter (`MuseScoreSF2.jar` / `sf2convert.jar` in the `.bat` files) **source not located** [U] | Player GPL-3.0(-or-later) [V]; data repo MIT, but see §5.3.3 | npm 3.0.4, 2022-06-28; data last push 2019-03-07 [V] | 5.5 MB npm; data 326 MB | Browser | JS |
| **Polyphone** | SF2/SF3/SFZ/sfArk editor with auto root-key detection and auto-loop. **CLI:** `-1` to sf2, `-2` to sf3 (`-c 0/1/2` quality), `-3` to sfz, `-4` to csv | GPL-3.0 [V] [B39] | 2.6.0, 2026-05-25 [V] | 197 MB repo | Desktop C++/Qt | No |
| MuseScore sftools (`sf3convert`) | SF2 → SF3 (Ogg) and to C | LGPL v2 (`COPYING.LIB` = GNU Library GPL v2) [V] [B40] | last push 2020-11-09 [V] | 71 KB | C++/Qt CLI | No |
| **ConvertWithMoss** | About 65 multisample formats (SF2, SFZ, DecentSampler, Kontakt NKI/NKM v1–7 unencrypted, NCW, EXS24, Ableton Sampler, DirectWave, Bitwig, TAL, Akai/E‑mu/Korg/Roland…); WAV folders with note detection from metadata or file names; auto-transpose by measured pitch; loop-click snapping; GUI and CLI (`ConvertWithMoss -s <src> -d <dst> in out`). **No `strudel.json` output**: convert to SFZ/WAV first. | LGPL-3.0 [V] [B30] | 20.3.0, 2026-09-19 [V] | 14.9 MB repo | Java (JDK ≥ 25 to build) | No |
| **@sfz-tools/core** (sfzlab) | `convertSfzToJson`, `convertSfzToXml` | CC0-1.0 [V] [B41] | 1.0.0, 2026-02-22 [V] | 4.8 MB unpacked | Node and browser | JS/TS |
| sfz-web-player (sfzlab) | SFZ player on the Web Audio API (app) | CC0-1.0 [V] [B42] | last push 2026-01-29 [V] | 9.3 MB repo | Browser | JS |
| sfz-parser (npm) | Small SFZ parser | MIT (npm metadata) [V] | 0.0.9, 2020-06-05 [V] | 10 KB | | JS |
| sfizz (lib) / sfizz-ui | SFZ engine (C++). **Both repos archived** (2025-03-17 / 2025-03-19) [V] | BSD-2-Clause [V] | archived | | Native | No |
| sfizz-webaudio | WASM demo; "only generators and embedded sample files are supported" [V] | MIT [V] [B43] | last push 2024-06-20 [V] | 0.6 MB | Browser (Chrome) | WASM |
| **smplr** (danigb) | `Sampler` with SFZ-like presets (per-region pitch, velocity, round-robin), `Soundfont` (midi-js-soundfonts), `Soundfont2` (reads .sf2 via soundfont2), `Versilian` (VCSL, "partial support"), drum machines and more; offline rendering | MIT (npm `license` + README "MIT License"; GitHub API shows no licence file) [V] [B44] | 1.1.0, 2026-09-28 [V] | 1.1 MB | Browser | JS |
| Tone.js `Sampler` | Note→URL map; nearest buffer within 96 semitones (prefers the higher note on a tie); attack, release, curve, loop; velocity = gain | MIT [V] [B45] | 15.1.22, 2025-04-27 [V] | 5.4 MB | Browser | JS |
| midi-js-soundfonts (gleitz) | Pre-rendered GM per-note MP3/OGG in JS/JSON (FluidR3_GM, MusyngKite, FatBoy, Tabla) | Repo MIT. README: **FluidR3_GM rendering "Creative Commons Attribution 3.0"**, **MusyngKite CC BY‑SA 3.0**, **FatBoy CC BY‑SA 3.0**, Tabla not stated [V] [B46] | last push 2022-03-09 [V] | 5.07 GB repo | Browser | JS data |
| @strudel/sampler | Folder → unpitched `strudel.json` and local server | AGPL-3.0-or-later [V] | 0.2.4, 2026-01-17 [V] | 40 KB | Node ≥ 18 | JS |
| Community | ilesinge gist `generateStrudelJSON.sh` (arrays; updated 2025-11-26; no licence stated) [V] [B47]; `apostolos-geyer/StrudelSoundbanks` (packs; no licence) [V]. GitHub search on 2026-10-05: "strudel sfz" returned 0 repos; "strudel soundfont" returned only sfumato among converters [V] | | | | | |

### B7.4 Suggested import pipeline (design notes, [I])

1. **Detect the format.** Try `.sf2/.sf3/.dls` first, then `.sfz`, `.dspreset/.dslibrary/.dsbundle`, then a folder of audio. Otherwise suggest the optional ConvertWithMoss CLI (user-installed Java) to SFZ, then continue with SFZ.
2. **Parse into an internal model.** Each zone holds root key, key range, velocity range, loop, tune, gain, round-robin index and articulation.
   - SF2/SF3/DLS: `spessasynth_core`.
   - SFZ: `@sfz-tools/core`.
   - DecentSampler: `DOMParser`.
   - WAV folder: parse note tokens from names, or read WAV `smpl` (root, loops) and `inst` (ranges) chunks, which ConvertWithMoss also reads [V]. Fall back to f0 estimation.
3. **Normalize.**
   - Bake fine-tune into the audio.
   - Optionally render the loop out to a fixed length for sustained instruments.
   - Encode to OGG/MP3, choosing per target engine. Check Ogg support in WKWebView before relying on OGG on macOS Tauri [U].
4. **Emit.**
   - A `strudel.json` pitched map: keys are root-note names, each holding an array sorted by velocity layer, then round-robin.
   - A sidecar `auralize.json` with velocity ranges, loops and envelopes. Auralize's code generator maps transcribed dynamics to `.n()` and `.velocity()`, and loops or envelopes to pattern parameters.
   - If fidelity matters, a prelude `registerSound` custom sampler reads the sidecar.
5. **Run a licence gate.**
   - Read SF2 `ICOP`/`ICMT` and any README or LICENSE in the pack.
   - Store the licence string with the preset.
   - Mark the preset "local-only, not shareable" unless it is CC0, CC BY, MIT or similar.

### B7.5 Folder-of-WAV naming conventions

- **Verified examples:**
  - Salamander in Strudel: `C4v8.mp3`, `Ds1v8.mp3`, `Fs2v8.mp3` (note, then `v` and layer; `s` = sharp) [V]
  - VCSL recommended syntax: `[Instrument]_[Articulation]_[Mic]_vl[Velocity]_rr[RR].wav`, e.g. `JHPiano_Sus_Close_A#0_vl4_rr1.wav` [V] [B9]
  - Dirt-Samples: `moog/005_Mighty Moog G3.wav` [V]
- **Octave ambiguity.** Different vendors and DAWs label MIDI 60 as C3 or C4 [R]. ConvertWithMoss's "Transpose: Auto" exists because "some commercial SoundFonts carry root keys one octave above the samples' true pitch" [V]. **Always verify a parsed root note against measured f0** (YIN/pYIN on the sustain portion) and snap to the nearest semitone. Polyphone also offers "automatic recognition of root keys" [V].
- **Accidentals and enharmonics.** Accept `#`, `b`, `s` and `f` (Strudel's tokenizer). Normalize enharmonics before writing keys, because Strudel resolves keys by MIDI distance, so `Db4` and `C#4` are equivalent.

---


### B7.6 Verified vs recalled, open items (Parts B5/B7)

- **Verified this session [V]:**
  - all Strudel code semantics, by reading at a pinned commit and running `getCommonSampleInfo`
  - every `gm_*` count, index and file size (HEAD requests on all 868 unique names)
  - the SF2 INFO chunks of the 14 source banks
  - repo licences and dates (GitHub, Codeberg and npm APIs)
  - Salamander's licence (archive.org metadata)
  - VCSL CC0
  - Unlicense for uzu-drumkit
  - CC0 for AKWF-FREE
  - CC BY‑SA statements for mrid
  - EULA clauses: Apple and Image-Line verbatim from the documents; NI and Ableton via the WebFetch extractor
  - DecentSampler attribute list
  - feature claims for ConvertWithMoss, SpessaSynth, js-synthesizer, smplr, Polyphone and Tone.js, from their own docs or code
- **Inferred [I]:**
  - sfumato cannot decode SF3, because it reads raw `int16`
  - the LK_AcousticSteel authorship
  - the pipeline design in §7.4
- **Could not verify [U]:**
  - the Musical-Artifacts description of Chaos V20 (HTTP 403)
  - source code of the webaudiofont SF2→JS converter
  - the exact current GeneralUser GS licence wording (2.x), left to the item 6 fork
  - whether Ogg decodes in Tauri's macOS WKWebView
  - the exact NI and Ableton wording beyond the WebFetch extraction
- **The search budget was exhausted mid-task.** After that I used only targeted fetches, which is why some provenance (Aspirin's sample origins, tidal-drum-machines' sources) is unresolved.


---

## C. Recommendations, trade-offs and failure cases (synthesis)

### C1. Recommended Perform-mode pipeline and CPU budget [P]

| Stage | Component | Evidence | CPU cost on i5-13420H (estimate unless cited) |
|---|---|---|---|
| 1. Route | AudioSet tagger (CED-tiny/mini ONNX) labels the take hum / whistle / beatbox / sung syllables | AudioSet has Humming, Whistling and Beatboxing classes [A61] | ~25–30 ms per 10 s [A68] |
| 2. Cues | Interpretable descriptors: source type, onset class, duration/decay, relative brightness, register percentile, glide/vibrato, syllable class | A1.6 | < 100 ms [R] |
| 3a. Rules | Hand-written cue → family priors (A3.4) | A1.6, A3.4 | negligible |
| 3b. Render-and-compare | Render the transcribed phrase with K candidates (`renderPatternAudio` variant), then embed the take and each render | A §4; [A33][A34]; renderer [D6] | Render: OfflineAudioContext runs faster than real time, so K = 20 × 8 s is plausibly 1–3 s [R]. Embed: EfficientAT/CED tens of ms per render [R] |
| 3c. CLAP (optional) | Precomputed text embeddings × audio embedding | Unknown accuracy (A4.2) | ~63 ms per 10 s [A68] |
| 4. Priors | Role (register vs other tracks, density), style/genre, per-user bias | [A44][A48][A50] | negligible |
| 5. Output | Family-diverse top-3 with previews; calibrated auto-commit; cue chips | A3.8 | previews are the renders from 3b |

**Total.** About 1–4 s per take. That fits "a few seconds of latency" offline [R: estimate, to be benchmarked].

### C2. Approach options and trade-offs

| Approach | Strengths | Weaknesses / failure cases | Data / licence needs | Verdict |
|---|---|---|---|---|
| **Descriptor rules** (source type, onset, decay, register, syllables) | Zero-shot, transparent, cheap; explainable cue chips; supported by the human-cue literature (A1.6) | Brittle across users and mics; no single rule separates the sustained families; hand-tuning cost | none | **Ship first** as one term of the ranker |
| **Supervised family classifier on imitation data** | Directly optimises the label | Public data is single-note, "wild", mostly percussion; small instrument subsets (~800 + ~1,250 imitations); speaker leakage | VocalSketch / VIS CC BY 4.0 (VIS references keep per-file licences) | Train later on E1 data plus public sets |
| **QBV render-and-compare** | Open vocabulary: any preset or user pack can be ranked; melody mismatch removed; strongest published retrieval results (MRR 0.63 coarse [A34]) | The encoder needs imitation↔sound training. Public checkpoints have no licence [A34]; references in VimSketch carry mixed licences [A §5]; QVIM shows overfitting risk [A35] | Train on Runpod using E1 + VimSketch imitations, with references re-rendered from licence-clean presets (C5) | **Main medium-term bet** |
| **Zero-shot CLAP prompts** | No training; cheap ONNX; easy to add new labels | No published evidence on imitations; likely biased toward "a person humming" | Apache-2.0 weights | Test in E0 before relying on it |
| **Context / role priors** | Large cheap gains: zones +15 pts [A50], role 84–87% [A48]; essential for piano and guitar | Depends on project state; can override what the user meant | Lakh/Slakh CC BY 4.0 for priors; ComMU is NC | **Always on** |
| **User-in-the-loop top-3 + preference learning** | Turns errors into one click; per-user gains are well documented [A33][A44] | Cold start; needs a UI that avoids choice overload | none | **Always on** |

### C3. Preset-source strategy [P, from B5–B7]

1. **Defaults written into code.**
   - Use only licence-clean sources: superdough synths, VCSL (CC0), the Salamander piano (CC BY 3.0, credit), uzu-drumkit (Unlicense), and `gm_*` only through FluidR3/GeneralUser variants. That means explicit `.n(k)`, or better, an Auralize-owned alias map that pins file names.
   - Never rely on `n=0`.
2. **Self-host the vetted soundfont subset.** Use `setSoundfontUrl()` to serve about 83 MB of FluidR3 + GeneralUser presets. This removes the dependency on a 2019 GitHub Pages fork and the remote `eval` [B16]. Consider regenerating presets from MuseScore_General v0.2 (MIT, per-preset provenance) [C27].
3. **Hosted packs** (strudel.json + audio, with a `pack.json` licence sidecar):
   - Tier A, CC0: VSCO-2 CE, VCSL, Karoryfer, FreePats CC0, Virtuosity Drums.
   - Tier B, CC BY: Salamander full, DrumGizmo, TinySOL.
   - Tier C, GM fallback: MS Basic / FluidR3.
   - Optional Tier D, copyleft packs.
   - Gaps are filled by synth patches (C §3 coverage).
4. **Never bundle or host:** tidal-drum-machines, Dirt-Samples, `wt_digital`, or anything on the B6 avoid list. Strudel community banks may be offered as an explicit opt-in ("licence unknown").
5. **User imports.**
   - Accept SF2/SF3/DLS (spessasynth_core), SFZ (@sfz-tools/core), DecentSampler (XML) and WAV folders. ConvertWithMoss is optional for the long tail.
   - Convert to pitched `strudel.json` plus a sidecar. Keep them local-only unless the licence is CC0, CC BY or MIT-like.
   - Do not target Kontakt or factory DAW content. Warn users about rights.
6. **Fidelity escape hatch.** For velocity layers, loops and release samples, a project-prelude `registerSound` custom sampler can read the sidecar while keeping Strudel's effects [B §5.4.6].

### C4. Failure cases and mitigations

| Failure | Why (evidence) | Mitigation |
|---|---|---|
| Sustained families confused (brass / reed / flute / strings) | Wind heard as brass 22–28%; bowed collapses with name prompts [A §1.2] | Weight source type (buzz vs breath vs voiced legato); family-diverse top-3; context priors |
| Piano and guitar unrecognisable | 0.14 / 0.19 human 10-way [A §1.2] | Choose from role, genre and user default; offer as a top-3 alternative for impulsive takes |
| "Low" hum not actually low | Habitual-pitch bias [A28] | Range calibration and per-user register percentiles; output octave by role |
| Synth-like imitations ambiguous | Commercial-synth imitations hardest (0.42 / 0.29) [A1] | Context (genre, other tracks); synth presets in top-3; learn the user's habits |
| Tame onomatopoeia missing from public data | Imitators told to avoid onomatopoeia [A1] | Syllable recogniser trained on E1; cheat-sheet UI |
| Speaker identity dominates embeddings | Voice timbre is constant within a user [R] | Participant-disjoint splits; per-user normalisation; contrastive training across speakers |
| Laptop-mic bass roll-off, room noise | Ordinary mics and rooms [R] | Use harmonics-based F0; normalise spectral cues per user; robustness slices in E1 |
| Overfitting to small evaluation sets | QVIM dev→eval collapse [A35] | Held-out users; report CIs |
| Licence leakage | JCLive defaults; NC references in training data; user packs | Explicit `n` / alias map; licence-filtered training references; pack licence gate |
| WebKit-specific preset failures | `gm_synth_bass_1` variant removed for Safari [D4] | Test the shipped presets on the actual desktop webview |

### C5. Training-data note for a shippable QBV encoder [P]

In Perform mode the "references" are Auralize's own presets. That allows a cleaner training recipe:
- Pair imitations (E1, CC BY; plus VocalSketch / VIS imitations, CC BY 4.0) with references **re-rendered** from licence-clean presets: FluidR3/GU `gm_*`, VCSL, VSCO-2. This avoids training on Freesound references whose licences are mixed or non-commercial.
- Whether training on CC BY imitations creates attribution duties for the weights is unsettled. Keep an attribution file anyway.
- Train on Runpod later. Export to ONNX: the MobileNetV3 backbones are plain CNNs [R].

---

## D. Open questions (consolidated, roughly by priority)

1. **How well does zero-shot CLAP do?** Measure it on VocalSketch acoustic-instrument imitations under the same-trials 10-way protocol (A4.2). Cheap on CPU; not yet run.
2. **Render-and-compare with off-the-shelf embeddings.** Does EfficientAT/CED/PANNs/CLAP render-and-compare beat descriptor rules at family level before any imitation training?
3. **How do people imitate an intended instrument when singing melodies?** No dataset exists, so E1 must be collected. Open design questions: prompts, the name-only vs audio-prompt gap, cross-language syllables.
4. **Do context priors dominate acoustic cues in real projects?** This needs E1-C3 free-choice takes with project context, plus E4.
5. **Licences of trained weights.**
   - Weights trained on VimSketch/VIS (per-file Freesound reference licences) or MR20VI (CC BY-SA): legally unsettled.
   - CED and LAION weights: fine.
   - MS-CLAP: inconsistent licence.
6. **GeneralUser GS provenance.** The author is "not 100% sure where all of the samples originated" [C25]. Is that acceptable for commercial defaults, or should MS Basic / FluidR3 be preferred?
7. **jRhodes3c.** Its BY-SA grant names "Strudel software". Does that cover Auralize? Ask Jeff Learman (contact in [C51]).
8. **Strudel example tunes.** "Blippy Rhodes" loads `rhodes` samples (`MK2Md2*.mp3`) from `loophole-letters.vercel.app` and declares its tune code CC BY-NC-SA 4.0 [D26]. The samples' provenance is unverified, possibly jRhodes. Do not ship Strudel example tunes or their sample URLs as defaults.
9. **Ogg playback in Tauri's macOS WKWebView** [B §8]. This affects SF3 and Ogg-based packs.
10. **Freesound API commercial terms** ("negotiated on a case by case basis") [C36]. This affects any `shabda:`-style in-app search.
11. **Unverified upstream terms:** SM Drums, Naked Drums, Greg Sullivan EPs, Splendid Grand (AKAI PD, second-hand), OLPC samples [C §6].
12. **Unread sources:** Stowell & Plumbley 2008; the SkAT-VG CMMR 2017 results; Japanese instrument-onomatopoeia studies; a cappella "mouth instrument" studies; Humtap; the Tone Transfer instrument list [A §6].


---

## Status, TODOs and leads for a later session

**State.** Every section of the brief is drafted. Remaining work is the measurement and verification items below. Nothing was launched on Runpod.

### TODO (not yet done)
- TODO: run E0 (A4.2), the zero-shot same-trials benchmark on VocalSketch acoustic-instrument imitations. Systems to compare: CLAP text prompts, CLAP audio↔reference, EfficientAT/CED embeddings for render-and-compare, descriptor rules. The audio is not downloaded yet; get VocalSketch v1.1.2 from Zenodo 1251982 (4.6 GB) into `/mnt/data/Auralize/datasets/`.
- TODO: benchmark offline rendering of K candidate presets with a buffer-returning variant of `renderPatternAudio` in Electron/Chromium, to confirm the 1–4 s budget estimate in C1.
- TODO: compute per-GM-program pitch-range percentiles and role priors from Lakh MIDI (LMD-matched, CC BY 4.0) for the range-fit and role terms (A3.5, A3.3).
- TODO: decide between GeneralUser GS and MuseScore_General/MS Basic as the second clean `gm_*` source (provenance caveat, D.6).
- TODO: email Jeff Learman about jRhodes3c for Auralize (D.7).
- TODO: design the E1 consent form and recorder (jsPsych); pilot with 5 people.

### Leads not checked (URLs or names)
- Stowell & Plumbley 2008, beatboxing vocal style report (QMUL tech report). Not found via OpenAlex.
- Marchetto & Peeters, CMMR 2017: https://hal.science/hal-01581122 (results not read).
- Kim & Pardo, ACM TiiS 2018, human-in-the-loop sound event detection: https://interactiveaudiolab.github.io/assets/papers/kim_pardo_tiis_2018.pdf (not read).
- Japanese onomatopoeia studies for instrument timbre, and empirical a cappella "mouth instrument" studies: none found.
- Humtap: how it picks instrumentation. Tone Transfer instrument list (magenta.tensorflow.org/tone-transfer). Unverified.
- Musical Artifacts entry claiming Chaos V20 is SC-55-derived (HTTP 403).
- Source code of the webaudiofont SF2→JS converter (`MuseScoreSF2.jar` / `sf2convert.jar`). Not located.
- GeneralUser GS homepage terms: https://www.schristiancollins.com/generaluser (not fetched; repo LICENSE v2.0 was read).
- SM Drums licence: https://smmdrums.wordpress.com/ ; Naked Drums original terms; Greg Sullivan's own licence statement (http://www.sullivang.net/).
- OLPC sample collections, per-collection licence text: http://web.archive.org/web/20191229080703/http://wiki.laptop.org:80/go/Free_sound_samples
- Ogg/Vorbis decode support in Tauri's macOS WKWebView.
- Freesound API terms for commercial use: https://freesound.org/help/tos_api/ (read by fork C; legal reading needed).
- SingSong (arXiv 2301.12662), a precedent for pairwise listening tests of accompaniment plausibility. Only the abstract was read.

### What is in `/mnt/data/Auralize/ext/03-presets/` (≈ 44 MB, created this session)

| Path | Contents |
|---|---|
| `vocalsketch/` | VocalSketch metadata CSVs: identifications, labels, recordings, imitations set 1 and 2 (no audio) |
| `vocalimitationset/` | VocalImitationSet README, class/licence/imitation/assessment tables (no audio) |
| `strudel/` (fork B) | gm tables (`gm_table.md/.tsv`, `gm_parsed.json`, `gm_head.tsv`) and the CDN JSON maps (`cdn/`) |
| `strudel-git-parent/` | sparse clone of Strudel `packages/` at `0a6d61e14a` (parent) |
| `sf2info/` | INFO-chunk dumps of the source SF2 banks (JCLive, Aspirin, Chaos, Soul Ahhs, LesPaul, SBAWE32, …) |
| `waf/`, `waf_README.md` | decoded webaudiofont preset samples and README |
| `GarageBand.pdf/.txt`, `GarageBandiOS.pdf`, `LogicPro.pdf/.txt`, `il_*.html/.txt` | Apple and Image-Line EULA texts |
| `cwm_README.md`, `cwm_FORMATS.md` | ConvertWithMoss docs |
| `ds_*.html/.txt` | DecentSampler format docs |
| `smplr_README.md`, `spessa_core_README.md`, `jssynth_README.md`, `tone_Sampler.ts` | tool docs and source used for B7 |
| `papers/` (≈ 15 MB) | PDFs read by fork A: VocalSketch, VIS, QBV, Kim & Pardo, Zhang thesis, Patel & Iversen, etc. |
| `qvim/` | QVIM challenge pages and result images |
| `audioset_ontology.json` | AudioSet ontology |

Scratch tables, including the merged `gm_*` table, the parsed gm data and the per-part drafts, are in `/mnt/data/Auralize/ext/prev-scratchpad/research/03-parts/`.


---

## References


### References A (Part A1–A2; fork A)

A1. Cartwright, M., Pardo, B. "VocalSketch: Vocally Imitating Audio Concepts." CHI 2015, pp. 43–46. doi:10.1145/2702123.2702387. PDF: https://interactiveaudiolab.github.io/assets/papers/cartwright_pardo_chi2015.pdf
A2. VocalSketch Data Set v1.0.4. Zenodo https://zenodo.org/records/13862 (CC BY 4.0); GitHub https://github.com/interactiveaudiolab/VocalSketchDataSet
A3. Kim, B., Ghei, M., Pardo, B., Duan, Z. "Vocal Imitation Set: a dataset of vocally imitated sound events using the AudioSet ontology." DCASE 2018 Workshop. https://interactiveaudiolab.github.io/assets/papers/DCASE2018_Kim.pdf
A4. Vocal Imitation Set v1.1.3. Zenodo https://zenodo.org/records/1340763 (CC BY 4.0); GitHub https://github.com/interactiveaudiolab/VocalImitationSet
A5. VimSketch Dataset. Zenodo https://zenodo.org/records/2596911 (CC BY 4.0); https://interactiveaudiolab.github.io/resources/datasets/vimsketch.html
A6. Fine-grained Vocal Imitation Set. Zenodo https://zenodo.org/records/3538534 (CC BY 4.0)
A7. Pishdadian, F., Kim, B., Seetharaman, P., Pardo, B. "Classifying Non-speech Vocals: Deep vs Signal Processing Representations." DCASE 2019. https://dcase.community/documents/workshop2019/proceedings/DCASE2019Workshop_Pishdadian_51.pdf
A8. Lemaitre, G., Rocchesso, D. "On the effectiveness of vocal imitations and verbal descriptions of sounds." JASA 135(2):862–873, 2014. doi:10.1121/1.4861245. HAL: https://hal.science/hal-01448925v1
A9. Lemaitre, G., Houix, O., Voisin, F., Misdariis, N., Susini, P. "Vocal Imitations of Non-Vocal Sounds." PLoS ONE 11(12):e0168167, 2016. https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0168167 ; data (CC0): https://zenodo.org/record/57468
A10. Lemaitre, G., Jabbari, A., Misdariis, N., Houix, O., Susini, P. "Vocal imitations of basic auditory features." JASA 139(1):290–300, 2016. doi:10.1121/1.4939738 (abstract via https://api.openalex.org/works/doi:10.1121/1.4939738). Earlier ASA abstract: JASA 137:2268 (2015), https://hal.science/hal-01256126v1
A11. Lemaitre, G., Scurto, H., Françoise, J., Bevilacqua, F., Houix, O., Susini, P. "Rising tones and rustling noises: Metaphors in gestural depictions of sounds." PLoS ONE 2017. doi:10.1371/journal.pone.0181786
A12. Lemaitre, G., Dessein, A., Susini, P., Aura, K. "Vocal imitations and the identification of sound events." Ecological Psychology 23(4):267–307, 2011. https://inria.hal.science/hal-00717963v1
A13. Mehrabi, A., Dixon, S., Sandler, M. "Vocal imitation of synthesised sounds varying in pitch, loudness and spectral centroid." JASA 141(2):783–796, 2017. doi:10.1121/1.4974825 ; data https://zenodo.org/record/1215802
A14. Mehrabi, A., Dixon, S., Sandler, M. "Vocal imitation of percussion sounds: On the perceptual similarity between imitations and imitated sounds." PLoS ONE 2019. doi:10.1371/journal.pone.0219955
A15. Mehrabi, A., Dixon, S., Sandler, M. et al. "Towards a comprehensive dataset of vocal imitations of drum sounds." 2nd AES Workshop on Intelligent Music Production, 2016 (cited in [3]; not retrieved)
A16. Mehrabi, A., Choi, K., Dixon, S., Sandler, M. "Similarity measures for vocal-based drum sample retrieval using deep convolutional auto-encoders." ICASSP 2018. https://arxiv.org/abs/1802.05178
A17. Friberg, A., Lindeberg, T., Hellwagner, M., Helgason, P., Salomão, G.L., Elowsson, A., Lemaitre, G., Ternström, S. "Prediction of three articulatory categories in vocal sound imitations using models for auditory receptive fields." JASA 144(3), 2018. doi:10.1121/1.5052438
A18. Helgason, P. "Sound initiation and source types in human imitations of sounds." FONETIK 2014. https://openalex.org/W2181302403
A19. Marchetto, E., Peeters, G. "A set of audio features for the morphological description of vocal imitations." DAFx 2015. https://hal.science/hal-01253651
A20. Marchetto, E., Peeters, G. "Automatic recognition of sound categories from their vocal imitation using audio primitives automatically derived by SI-PLCA and HMM." CMMR 2017. https://hal.science/hal-01581122 (results not read)
A21. Rocchesso, D., Mauro, D.A., Drioli, C. "Organizing a sonic space through vocal imitations." JAES 64(7/8):474–483, 2016. doi:10.17743/jaes.2016.0026
A22. Del Piccolo, A., Rocchesso, D. "Non-speech voice for sonic interaction: a catalogue." J. Multimodal User Interfaces, 2016. doi:10.1007/s12193-016-0227-6
A23. SkAT-VG project, CORDIS: https://cordis.europa.eu/project/id/618067
A24. Patel, A.D., Iversen, J.R. "Acoustic and perceptual comparison of speech and drum sounds in the North Indian tabla tradition: an empirical study of sound symbolism." ICPhS 2003, pp. 925–928. https://www.internationalphoneticassociation.org/icphs-proceedings/ICPhS2003/papers/p15_0925.pdf
A25. Traube, C., Lavoie, M. "The guitar as an extension of the voice – Phonetic gestures underlying guitar timbre perception and description." JASA 2008. doi:10.1121/1.2934963
A26. Sundberg, J. "Musical significance of musicians' syllable choice in improvised nonsense text singing: a preliminary study." Phonetica, 1994. doi:10.1159/000261965
A27. Proctor, M., Bresch, E., Byrd, D., Nayak, K., Narayanan, S. "Paralinguistic mechanisms of production in human 'beatboxing': A real-time magnetic resonance imaging study." JASA 2013. doi:10.1121/1.4773865
A28. Belyk, M., Johnson, J.F., Kotz, S.A. "Poor neuro-motor tuning of the human larynx: a comparison of sung and whistled pitch imitation." R. Soc. Open Sci. 2018. doi:10.1098/rsos.171544
A29. Bordonné, T., Kronland-Martinet, R., Ystad, S., Derrien, O., Aramaki, M. "Exploring sound perception through vocal imitations." JASA 2020. doi:10.1121/10.0001224
A30. Zhang, Y., Duan, Z. and co-authors: MLSP 2015 ("Retrieving sounds by vocal imitation recognition"), ICASSP 2016 (IMISOUND, https://labsites.rochester.edu/air/publications/zhang2016imisound.pdf), JAES 2016, WASPAA 2017 (IMINET), ICASSP 2018 (visualisation), TASLP 27(2):429–441, 2019 (Siamese/TL-IMINET). List: https://labsites.rochester.edu/air/projects/vroom/publications.html
A31. Zhang, Y. "Sound Search by Vocal Imitation." PhD thesis, University of Rochester. https://urresearch.rochester.edu/fileDownloadForInstitutionalItem.action?itemId=36258&itemFileId=189480
A32. Zhang, Y., Hu, J., Zhang, Y., Pardo, B., Duan, Z. "Vroom!: A Search Engine for Sounds by Vocal Imitation Queries." CHIIR 2020. https://interactiveaudiolab.github.io/assets/papers/zhang-et-al-2020.pdf ; also arXiv:1907.08661
A33. Kim, B., Pardo, B. "Improving Content-based Audio Retrieval by Vocal Imitation Feedback." ICASSP 2019. https://interactiveaudiolab.github.io/assets/papers/icassp19_Kim.pdf ; code https://github.com/bongjun/M-VGGish (MIT)
A34. Greif, J., Schmid, F., Primus, P., Widmer, G. "Improving Query-By-Vocal Imitation with Contrastive Learning and Audio Pretraining." DCASE 2024, pp. 51–55. https://arxiv.org/abs/2408.11638 ; code/checkpoints https://github.com/Jonathan-Greif/QBV
A35. QVIM, AES AIMLA Challenge 2025: https://qvim-aes.github.io/ ; baseline https://github.com/qvim-aes/qvim-baseline ; submission kit https://github.com/qvim-aes/qvim-submission ; result images https://qvim-aes.github.io/images/Objective_eva.jpg , https://qvim-aes.github.io/images/subjective_eva.jpg , https://qvim-aes.github.io/images/winners.jpg
A36. MR20VI (QVIM DEV/EVAL datasets). Zenodo https://zenodo.org/records/17453307 (CC BY-SA 4.0)
A37. Bhattacharjee, A., Plachouras, C., Chang, S., Benetos, E. "Finetuning Strategies for Querying Sounds by Vocal Imitation." arXiv:2608.19174, Aug 2026. https://arxiv.org/abs/2608.19174 ; demo https://thatsoundslike.me
A38. Peter, R., Mohan, V. "Class-Aware Hybrid Ensemble for Query-by-Vocal Imitation." AES AIMLA 2025 LBD. Zenodo https://zenodo.org/records/18289124
A39. Blancas, D.S., Janer, J. "Sound retrieval from voice imitation queries in collaborative databases." AES 53rd Int. Conf., 2014. https://openalex.org/W1532076566
A40. Roma, G., Serra, X. "Querying Freesound with a microphone." Web Audio Conference 2015. https://openalex.org/W604354567
A41. Cartwright, M., Pardo, B. "SynthAssist: Querying an Audio Synthesizer by Vocal Imitation." NIME 2014. https://interactiveaudiolab.github.io/assets/papers/cartwright_pardo_nime2014.pdf
A42. Cartwright, M., Pardo, B. "Social-EQ: Crowdsourcing an Equalization Descriptor Map." ISMIR 2013. doi:10.5281/zenodo.1415791
A43. Kim, B., Pardo, B. "A human-in-the-loop system for sound event detection and annotation." ACM TiiS, 2018. https://interactiveaudiolab.github.io/assets/papers/kim_pardo_tiis_2018.pdf (not read)
A44. Delgado, A., Demirel, E., Subramanian, V., Saitis, C., Sandler, M. "Deep Embeddings for Robust User-Based Amateur Vocal Percussion Classification." SMC 2022. https://arxiv.org/abs/2204.04646 ; PDF https://zenodo.org/records/6797666
A45. Amateur Vocal Percussion Dataset. Zenodo https://zenodo.org/records/5036529 (CC BY 4.0); paper arXiv:2009.11737
A46. Delgado Luezas, A. "Data-Driven Query by Vocal Percussion." PhD thesis, QMUL, 2023. doi:10.5281/zenodo.8211826
A47. Delgado, A., McDonald, S., Xu, N., Saitis, C., Sandler, M. "Learning Models for Query by Vocal Percussion: A Comparative Study." ICMC 2021. https://arxiv.org/abs/2110.09223
A48. Han, C., Lee, S., Ko, M. "Track Role Prediction of Single-Instrumental Sequences." ISMIR 2023 LBD; arXiv:2404.13286. https://arxiv.org/abs/2404.13286
A49. Lee, H. et al. "ComMU: Dataset for Combinatorial Music Generation." NeurIPS 2022 D&B; arXiv:2211.09385 ; code/data https://github.com/pozalabs/ComMU-code (code MIT; dataset CC BY-NC-SA 4.0)
A50. Dong, H.-W., Donahue, C., Berg-Kirkpatrick, T., McAuley, J. "Towards Automatic Instrumentation by Learning to Separate Parts in Symbolic Multitrack Music." ISMIR 2021. https://arxiv.org/abs/2107.05916 ; https://github.com/salu133445/arranger (MIT)
A51. Ens, J., Pasquier, P. "MMM: Exploring Conditional Multi-Track Music Generation with the Transformer." arXiv:2008.06048 ; reimplementation https://github.com/AI-Guru/MMM-JSB (Apache-2.0)
A52. Dong, H.-W., Chen, K., Dubnov, S., McAuley, J., Berg-Kirkpatrick, T. "Multitrack Music Transformer." ICASSP 2023. https://arxiv.org/abs/2207.06983 ; https://github.com/salu133445/mmt (MIT)
A53. Malandro, M.E. "Composer's Assistant: An Interactive Transformer for Multi-Track MIDI Infilling." ISMIR 2023. https://arxiv.org/abs/2301.12525 ; https://github.com/m-malandro/composers-assistant-REAPER (MIT)
A54. Lattner, S. "SampleMatch: Drum Sample Retrieval by Musical Context." ISMIR 2022; arXiv:2208.01141
A55. LAION-CLAP: https://github.com/LAION-AI/CLAP (CC0-1.0); weights https://huggingface.co/laion/clap-htsat-unfused , https://huggingface.co/laion/larger_clap_music_and_speech , https://huggingface.co/laion/larger_clap_music (Apache-2.0)
A56. Xenova ONNX conversions for transformers.js: https://huggingface.co/Xenova/clap-htsat-unfused , https://huggingface.co/Xenova/larger_clap_music_and_speech , https://huggingface.co/Xenova/larger_clap_general
A57. MS-CLAP: https://github.com/microsoft/CLAP (MIT, archived) ; https://huggingface.co/microsoft/msclap (license: ms-pl) ; https://zenodo.org/record/8378278 (cc-by-3.0-us)
A58. CED: https://github.com/RicherMans/CED (GPL-3.0) ; https://huggingface.co/mispeech/ced-tiny , …/ced-mini , …/ced-base (Apache-2.0, ONNX)
A59. EfficientAT: https://github.com/fschmid56/EfficientAT (MIT; weights in release v0.0.1)
A60. PANNs: https://github.com/qiuqiangkong/audioset_tagging_cnn (MIT) ; weights https://zenodo.org/records/3987831 (CC BY 4.0)
A61. AudioSet ontology: https://github.com/audioset/ontology (ontology.json)
A62. Caren, M., Chandra, K., Tenenbaum, J.B., Ragan-Kelley, J., Ma, K. "Sketching With Your Voice: 'Non-Phonorealistic' Rendering of Sounds via Vocal Imitation." SIGGRAPH Asia 2024. https://arxiv.org/abs/2409.13507 ; https://github.com/matthewcaren/vocal-imitation (no licence)
A63. Flores García, H., Nieto, O., Salamon, J., Pardo, B., Seetharaman, P. "Sketch2Sound." arXiv:2412.08550
A64. O'Reilly, P. et al. "The Rhythm In Anything: Audio-Prompted Drums Generation with Masked Language Modeling." ISMIR 2025. https://arxiv.org/abs/2509.15625 ; https://github.com/interactiveaudiolab/tria (MIT)
A65. DDSP: https://github.com/magenta/ddsp (Apache-2.0) ; DDSP-VST https://github.com/magenta/ddsp-vst (Apache-2.0, archived)
A66. Vochlea Dubler 2: https://vochlea.com/
A67. Wekinator: https://github.com/fiebrink1/wekinator (GPL-2.0)
A68. Sibling-agent CPU benchmark on the target laptop (i5-13420H), ONNX Runtime CPU, random input: `/mnt/data/Auralize/models/emb/bench/results_4.json` (4 threads) and `results_8_1.json`. Local file, in progress; not a publication.



### References B (Parts B5 and B7; fork B)

B1. Codeberg API, uzu/strudel: https://codeberg.org/api/v1/repos/uzu/strudel. Commit list: https://codeberg.org/api/v1/repos/uzu/strudel/commits?sha=main
B2. GitHub API, tidalcycles/strudel: https://api.github.com/repos/tidalcycles/strudel. Repo: https://github.com/tidalcycles/strudel
B3. Strudel LICENSE and README at the pinned commit: https://codeberg.org/uzu/strudel/raw/commit/0a6d61e14a37ad6f3c687c4b0397c8fbf57f37ca/LICENSE ; …/README.md
B4. npm superdough: https://registry.npmjs.org/superdough
B5. `packages/soundfonts/package.json`: https://codeberg.org/uzu/strudel/raw/commit/0a6d61e14a37ad6f3c687c4b0397c8fbf57f37ca/packages/soundfonts/package.json
B6. npm @strudel/sampler: https://registry.npmjs.org/@strudel/sampler
B7. prebake: https://codeberg.org/uzu/strudel/raw/commit/0a6d61e14a37ad6f3c687c4b0397c8fbf57f37ca/website/src/repl/prebake.mjs. CDN maps: https://strudel.b-cdn.net/piano.json , /vcsl.json , /tidal-drum-machines.json , /tidal-drum-machines-alias.json , /uzu-drumkit.json , /uzu-wavetables.json , /mridangam.json
B8. Salamander Grand Piano V3 metadata: https://archive.org/metadata/SalamanderGrandPianoV3 ; https://archive.org/details/SalamanderGrandPianoV3 ; dough-samples README: https://github.com/felixroos/dough-samples
B9. VCSL: https://github.com/sgossner/VCSL (README, LICENSE)
B10. tidal-drum-machines: https://github.com/geikha/tidal-drum-machines ; Strudel PR #237: https://github.com/tidalcycles/strudel/pull/237 ; thread: https://uzu.lurk.org/t/a-huge-drum-machine-library-for-tidal-72-drum-machines/3408
B11. uzu-drumkit: https://github.com/tidalcycles/uzu-drumkit (LICENSE = Unlicense)
B12. uzu-wavetables: https://github.com/tidalcycles/uzu-wavetables ; AKWF-FREE: https://github.com/KristofferKarlAxelEkstrand/AKWF-FREE (CC0-1.0)
B13. yaxu/mrid: https://github.com/yaxu/mrid
B14. Dirt-Samples: https://github.com/tidalcycles/Dirt-Samples ; issue #20: https://github.com/tidalcycles/Dirt-Samples/issues/20 ; yaxu on provenance: https://uzu.lurk.org/t/re-distribute-tidalcycles-dirt-samples/5547 ; Clean-Samples: https://github.com/tidalcycles/Clean-Samples
B15. superdough synth/zzfx/noise: https://codeberg.org/uzu/strudel/src/commit/0a6d61e14a37ad6f3c687c4b0397c8fbf57f37ca/packages/superdough/
B16. fontloader.mjs: https://codeberg.org/uzu/strudel/raw/commit/0a6d61e14a37ad6f3c687c4b0397c8fbf57f37ca/packages/soundfonts/fontloader.mjs
B17. gm.mjs: https://codeberg.org/uzu/strudel/raw/commit/0a6d61e14a37ad6f3c687c4b0397c8fbf57f37ca/packages/soundfonts/gm.mjs ; preset host: https://felixroos.github.io/webaudiofontdata/sound/ ; https://github.com/felixroos/webaudiofontdata
B18. Source SF2s: https://github.com/surikov/webaudiofontdata/tree/master/sf2 (raw: https://raw.githubusercontent.com/surikov/webaudiofontdata/master/sf2/<file>)
B19. webaudiofont README and LICENSE.md: https://github.com/surikov/webaudiofont
B20. webaudiofontdata issue #1 "Clarify sounds license": https://github.com/surikov/webaudiofontdata/issues/1
B21. FluidR3Mono licence (MuseScore v3.6.2): https://raw.githubusercontent.com/musescore/MuseScore/v3.6.2/share/sound/FluidR3Mono_License.md
B22. Polyphone soundfont DB, Chaos bank 2.0: https://www.polyphone.io/en/soundfonts/instrument-sets/53-chaos-bank-2-0
B23. sampler.mjs / util.mjs / superdough.mjs / helpers.mjs at the pinned commit (packages/superdough/); docs: website/src/pages/learn/samples.mdx (also https://strudel.cc/learn/samples/)
B24. Technical manual, sounds: website/src/pages/technical-manual/sounds.mdx
B25. Tauri file loader: website/src/repl/files.mjs
B26. idbutils.mjs and components/panel/ImportSoundsButton.jsx (website/src/repl/)
B27. @strudel/sampler source: packages/sampler/sample-server.mjs
B28. sfumato: https://codeberg.org/froos/sfumato (README, src/index.ts, package.json); Strudel wrapper packages/soundfonts/sfumato.mjs
B29. DecentSampler developer guide, groups and samples: https://decentsampler-developers-guide.readthedocs.io/en/latest/the-groups-element.html
B30. ConvertWithMoss docs: https://github.com/git-moss/ConvertWithMoss/blob/main/documentation/README.md and README-FORMATS.md ; LICENSE (LGPL-3.0)
B31. Native Instruments EULA: https://www.native-instruments.com/en/company/legal/eula/
B32. Ableton EULA: https://www.ableton.com/en/eula/
B33. Apple GarageBand SLA: https://www.apple.com/legal/sla/docs/GarageBand.pdf
B34. Apple Logic Pro X SLA: https://www.apple.com/legal/sla/docs/LogicPro.pdf
B35. Image-Line Software EULA: https://www.image-line.com/image-line-software-eula
B36. spessasynth_core: https://github.com/spessasus/spessasynth_core ; spessasynth_lib: https://github.com/spessasus/spessasynth_lib
B37. js-synthesizer: https://github.com/jet2jet/js-synthesizer
B38. soundfont2: https://github.com/Mrtenz/soundfont2 ; soundfont2-esm: https://codeberg.org/froos/soundfont2-esm
B39. Polyphone: https://github.com/davy7125/polyphone ; CLI: https://www.polyphone.io/en/documentation/manual/annexes/command-line
B40. MuseScore sftools: https://github.com/musescore/sftools
B41. @sfz-tools/core: https://github.com/sfzlab/sfz-tools-core ; https://registry.npmjs.org/@sfz-tools/core
B42. sfz-web-player: https://github.com/sfzlab/sfz-web-player
B43. sfizz: https://github.com/sfztools/sfizz ; sfizz-webaudio: https://github.com/sfztools/sfizz-webaudio
B44. smplr: https://github.com/danigb/smplr ; https://registry.npmjs.org/smplr
B45. Tone.js Sampler: https://github.com/Tonejs/Tone.js/blob/dev/Tone/instrument/Sampler.ts
B46. midi-js-soundfonts: https://github.com/gleitz/midi-js-soundfonts
B47. ilesinge gist: https://gist.github.com/ilesinge/a3782e7b918f26833f17cc5dbf2bf755 ; https://github.com/apostolos-geyer/StrudelSoundbanks



### References C (Part B6; fork C)
C1. Versilian, VSCO 2 CE page: https://versilian-studios.com/vsco-community/
C2. sgossner/VSCO-2-CE (LICENSE, commits, release 1.1.0): https://github.com/sgossner/VSCO-2-CE
C3. VSCO-2-CE Readme.txt: https://raw.githubusercontent.com/sgossner/VSCO-2-CE/master/Readme.txt
C4. Versilian, VCSL page: https://versilian-studios.com/vcsl/
C5. sgossner/VCSL (README, LICENSE commit 2026-01-14, release v1.2.2-RC): https://github.com/sgossner/VCSL
C6. VCSL Keys: https://versilian-studios.com/vcsl-keys/
C7. EtherealWinds Harp II CE: https://versilian-studios.com/etherealwinds-harp/
C8. Virtuosity Drums: https://versilian-studios.com/virtuosity-drums/ and https://github.com/sfzinstruments/virtuosity_drums
C9. Versilian FAQ: https://versilian-studios.com/questions/
C10. peastman/sso (README, LICENSE, releases): https://github.com/peastman/sso
C11. CC Sampling Plus 1.0 deed and legal code: https://creativecommons.org/licenses/sampling+/1.0/ and https://creativecommons.org/licenses/sampling+/1.0/legalcode
C12. Virtual Playing Orchestra: https://virtualplaying.com/virtual-playing-orchestra/
C13. Salamander Grand Piano V3 (archive.org): https://archive.org/details/SalamanderGrandPianoV3 (metadata: https://archive.org/metadata/SalamanderGrandPianoV3)
C14. Salamander Drumkit (archive.org): https://archive.org/details/SalamanderDrumkit
C15. endolith/Salamander-Drumkit README: https://github.com/endolith/Salamander-Drumkit
C16. FreePats acoustic grand pianos: https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html
C17. FreePats licences: https://freepats.zenvoid.org/licenses.html
C18. FreePats unsuitable licences ("samples of samples"): https://freepats.zenvoid.org/unsuitable-licenses.html
C19. FreePats GM sound sets: https://freepats.zenvoid.org/SoundSets/general-midi.html
C20. FreePats category pages: https://freepats.zenvoid.org/ (e.g. /Guitar/acoustic-guitar.html, /Guitar/steel-acoustic-guitar.html, /ElectricGuitar/clean-electric-guitar.html, /Synthesizer/synth-bass.html, /Percussion/electric-percussion.html, /Organ/electric-organ.html, /OrchestralStrings/harp.html)
C21. University of Iowa MIS: https://theremin.music.uiowa.edu/MIS.html
C22. Philharmonia sound samples: https://philharmonia.co.uk/resources/sound-samples/
C23. Debian fluid-soundfont copyright: https://metadata.ftp-master.debian.org/changelogs//main/f/fluid-soundfont/fluid-soundfont_3.1-5.3_copyright
C24. Debian fluid-soundfont-gm package: https://packages.debian.org/sid/fluid-soundfont-gm
C25. mrbumpy409/GeneralUser-GS (documentation/LICENSE.txt, README): https://github.com/mrbumpy409/GeneralUser-GS
C26. GeneralUser GS homepage (linked from the repo; not fetched): https://www.schristiancollins.com/generaluser
C27. MuseScore_General files (License.md, Readme.md, Sample_Sources.csv, VERSION): https://ftp.osuosl.org/pub/musescore/soundfont/MuseScore_General/
C28. MuseScore repo share/sound (MS Basic.sf3, MS Basic_License.md, SF_VERSION, FluidR3Mono_GM.sf3): https://github.com/musescore/MuseScore/tree/main/share/sound
C29. Arachno SoundFont documentation: https://www.arachnosoft.com/main/soundfont.php?documentation
C30. Karoryfer free samples: https://shop.karoryfer.com/pages/free-samples
C31. Pianobook EULA: https://www.pianobook.co.uk/terms-conditions/
C32. sfzinstruments GitHub org (repo licences via API): https://github.com/sfzinstruments
C33. SFZ Instruments site lists: https://sfzinstruments.github.io/drums/ , https://sfzinstruments.github.io/pianos/ , https://sfzinstruments.github.io/basses/ , https://sfzinstruments.github.io/vocals/ , https://sfzinstruments.github.io/brass/ , https://sfzinstruments.github.io/woodwinds/ , https://sfzinstruments.github.io/guitars/
C34. Freesound FAQ: https://freesound.org/help/faq/
C35. Freesound APIv2 resources: https://freesound.org/docs/api/resources_apiv2.html
C36. Freesound API terms: https://freesound.org/help/tos_api/
C37. DrumGizmo kits: https://drumgizmo.org/wiki/doku.php?id=kits (kits:crocellkit, kits:drskit, kits:muldjordkit, kits:shittykit)
C38. FreePats acoustic drum kit (MuldjordKit): https://freepats.zenvoid.org/Percussion/acoustic-drum-kit.html
C39. Hydrogen drumkit feed: https://hydrogen-music.org/feeds/drumkit_list.php
C40. Hydrogen bundled drumkits: https://github.com/hydrogen-music/hydrogen/tree/master/data/drumkits
C41. AVL Drumkits: https://www.bandshed.net/avldrumkits/ ; NBO directory: https://www.bandshed.net/sounds/sfz/
C42. Naked Drums SFZ port: https://github.com/sfzinstruments/WilkinsonAudio.NakedDrums
C43. SM Drums: https://sfzinstruments.github.io/drums/sm_drums/ ; https://smmdrums.wordpress.com/
C44. nbrosowsky/tonejs-instruments (LICENSE.md, sample-source-info.txt): https://github.com/nbrosowsky/tonejs-instruments
C45. Freesound: https://freesound.org/people/flcellogrl/packs/12408/ , https://freesound.org/people/quartertone/packs/11573/ , https://freesound.org/people/donyaquick/sounds/330410/
C46. Tonejs/audio: https://github.com/Tonejs/audio
C47. gleitz/midi-js-soundfonts: https://github.com/gleitz/midi-js-soundfonts
C48. FatBoy archived page: http://web.archive.org/web/20201130164133/https://fatboy.site/
C49. Musical Artifacts, Musyng Kite: https://musical-artifacts.com/artifacts/1883 (JSON API: https://musical-artifacts.com/artifacts.json?q=…)
C50. danigb/samples: https://github.com/danigb/samples ; smplr: https://github.com/danigb/smplr ; smpldsnds: https://github.com/smpldsnds
C51. jRhodes3c / jRhodes3d LICENSE files and history: https://github.com/sfzinstruments/jlearman.jRhodes3c , https://github.com/sfzinstruments/jlearman.jRhodes3d
C52. Splendid Grand Piano port: https://github.com/sfzinstruments/SplendidGrandPiano
C53. Greg Sullivan E-Pianos port: https://github.com/sfzinstruments/GregSullivan.E-Pianos ; author site: http://www.sullivang.net/
C54. Maestro Concert Grand (mcgreadme.txt): https://github.com/sfzinstruments/MatsHelgesson.MaestroConcertGrandPiano
C55. Headroom Piano port: https://github.com/sfzinstruments/BengtNilsson.HeadroomPiano
C56. Timbres of Heaven: https://midkar.com/SoundFonts/index.html
C57. Debian timgm6mb-soundfont copyright: https://metadata.ftp-master.debian.org/changelogs/main/t/timgm6mb-soundfont/unstable_copyright
C58. pedrolcl/sonivox: https://github.com/pedrolcl/sonivox
C59. NSynth: https://magenta.tensorflow.org/datasets/nsynth ; TFDS: https://www.tensorflow.org/datasets/catalog/nsynth
C60. TinySOL (Zenodo 3685367): https://zenodo.org/records/3685367
C61. OrchideaSOL (Zenodo 3740399): https://zenodo.org/records/3740399 ; Ircam Forum licence: https://forum.ircam.fr/legal/contrat-de-licence-forum-ircam/
C62. Good-sounds (Zenodo 4588740): https://zenodo.org/records/4588740
C63. Medley-solos-DB (Zenodo 3464194): https://zenodo.org/records/3464194
C64. OLPC sound samples v2 (archive.org): https://archive.org/details/olpc-sound-samples-v2.7z ; archived OLPC page: http://web.archive.org/web/20191229080703/http://wiki.laptop.org:80/go/Free_sound_samples
C65. 99Sounds licence: https://99sounds.org/license/
C66. Sonic Pi LICENSE.md and etc/samples/README.md: https://github.com/sonic-pi-net/sonic-pi
C67. Discord SFZ GM Bank: https://github.com/sfzinstruments/Discord-SFZ-GM-Bank
C68. Ethan Winer SoundFonts: https://ethanwiner.com/ewsf2.html
C69. Osiris Piano: https://github.com/sfzinstruments/Osiris_Piano



### References D (Parts A3–A4, executive summary, synthesis; parent agent)

- D1. VocalSketch dataset files used for the parent's 8-family re-analysis (`identifications.csv`, `sound_labels.csv`, `sound_recordings.csv`, `vocal_imitations.csv`, `vocal_imitaitons_set2.csv`):
  - GitHub: https://github.com/interactiveaudiolab/VocalSketchDataSet
  - Zenodo v1.0.4 (CC BY 4.0): https://zenodo.org/records/13862
  - Zenodo v1.1.2 ("other-open"): https://zenodo.org/records/1251982
  - Local copies: `/mnt/data/Auralize/ext/03-presets/vocalsketch/`
- D2. "Wah-wah (music)", Wikipedia: https://en.wikipedia.org/wiki/Wah-wah_(music) (raw wikitext fetched 2026-10-05)
- D3. General MIDI:
  - Wikipedia: https://en.wikipedia.org/wiki/General_MIDI
  - MIDI Association GM Level 1 page, which links the RP-003 specification: https://midi.org/general-midi-level-1
- D4. Strudel `packages/soundfonts/gm.mjs` at Codeberg HEAD `0a6d61e14a` (2026-10-04): https://codeberg.org/uzu/strudel/src/branch/main/packages/soundfonts/gm.mjs
  - Commit history: https://codeberg.org/api/v1/repos/uzu/strudel/commits?path=packages/soundfonts/gm.mjs
  - `superdough/util.mjs` (`getSoundIndex`): https://codeberg.org/uzu/strudel/src/branch/main/packages/superdough/util.mjs
  - Preset host tree: GitHub API, `repos/felixroos/webaudiofontdata/git/trees/master?recursive=1`
- D5. Strudel default maps:
  - CDN: https://strudel.b-cdn.net/vcsl.json , https://strudel.b-cdn.net/piano.json , https://strudel.b-cdn.net/tidal-drum-machines.json , https://strudel.b-cdn.net/uzu-drumkit.json , https://strudel.b-cdn.net/uzu-wavetables.json , https://strudel.b-cdn.net/mridangam.json
  - Dirt-Samples: https://raw.githubusercontent.com/tidalcycles/Dirt-Samples/master/strudel.json
  - Prebake: https://codeberg.org/uzu/strudel/src/branch/main/website/src/repl/prebake.mjs
  - Controls: https://codeberg.org/uzu/strudel/src/branch/main/packages/core/controls.mjs
  - Synths: https://codeberg.org/uzu/strudel/src/branch/main/packages/superdough/synth.mjs
- D6. Strudel offline renderer `renderPatternAudio`:
  - Source: https://codeberg.org/uzu/strudel/src/branch/main/packages/webaudio/webaudio.mjs
  - History: https://codeberg.org/api/v1/repos/uzu/strudel/commits?path=packages/webaudio/webaudio.mjs
- D7. VocalImitationSet metadata (`original_recordings_classes.txt`, `vocal_imitations.txt`, `vocal_imitations_assessment.txt`, README):
  - GitHub: https://github.com/interactiveaudiolab/VocalImitationSet
  - Zenodo: https://zenodo.org/records/1340763
  - Local copies: `/mnt/data/Auralize/ext/03-presets/vocalimitationset/`
- D8. Fine-grained Vocal Imitation Set: https://zenodo.org/records/3538534 ; VimSketch: https://zenodo.org/records/2596911
- D9. jsPsych (MIT): https://github.com/jspsych/jsPsych
- D10. ITU-T P.800: https://www.itu.int/rec/T-REC-P.800
- D11. ITU-R BS.1534 (MUSHRA): https://www.itu.int/rec/R-REC-BS.1534
- D12. choix (Bradley–Terry; MIT): https://github.com/lucasmaystre/choix
- D13. webMUSHRA (Fraunhofer licence, LICENSE.txt): https://github.com/audiolabs/webMUSHRA
- D14. BeaqleJS (GPL-3.0): https://github.com/HSU-ANT/beaqlejs
- D15. Woods, K.J.P., Siegel, M.H., Traer, J., McDermott, J.H. "Headphone screening to facilitate web-based auditory experiments." *Attention, Perception, & Psychophysics* 79:2064–2072 (2017), doi:10.3758/s13414-017-1361-2. Code (BSD-2-Clause): https://github.com/mcdermottLab/HeadphoneCheck
- D16. R package `ordinal` (GPL-2 | GPL-3; version 2026.7-26): https://cran.r-project.org/package=ordinal
- D17. MTG-QBH (Zenodo record lists CC BY 4.0): https://zenodo.org/records/1290712 ; https://www.upf.edu/web/mtg/mtg-qbh
- D18. MLEnd Hums and Whistles: https://mlenddatasets.github.io/ ; https://www.kaggle.com/datasets/jesusrequena/mlend-hums-and-whistles (Kaggle API licence field "Unknown")
- D19. HumTrans: https://huggingface.co/datasets/dadinghh2/HumTrans (card: cc-by-nc-4.0) ; https://arxiv.org/abs/2309.09623
- D20. vocadito (CC BY 4.0): https://zenodo.org/records/5578807
- D21. Lakh MIDI Dataset v0.1 (CC BY 4.0): https://colinraffel.com/projects/lmd/
- D22. Slakh2100: https://zenodo.org/records/4599666 ; BabySlakh: https://zenodo.org/records/4603870 (CC BY 4.0)
- D23. Amateur Vocal Percussion dataset: https://zenodo.org/records/5036529 ; Delgado et al. 2022, https://arxiv.org/abs/2204.04646
- D24. Dong et al. 2021, automatic instrumentation: https://arxiv.org/abs/2107.05916 ; https://github.com/salu133445/arranger (MIT). Multitrack Music Transformer: https://github.com/salu133445/mmt (MIT)
- D25. Strudel GitHub archive status and Codeberg move (see B2): https://github.com/tidalcycles/strudel
- D26. Strudel example tune "Blippy Rhodes", whose code is declared `@license CC BY-NC-SA 4.0` and which loads rhodes samples from `https://loophole-letters.vercel.app/`: https://codeberg.org/uzu/strudel/src/branch/main/website/src/repl/tunes.mjs
