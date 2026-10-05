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
