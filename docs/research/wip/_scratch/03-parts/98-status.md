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

Scratch tables, including the merged `gm_*` table, the parsed gm data and the per-part drafts, are in `/tmp/claude-1000/-home-xesun/d2758244-e0ff-456e-ba41-7a66612c89cc/scratchpad/research/03-parts/`.
