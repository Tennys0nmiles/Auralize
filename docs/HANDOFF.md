# Session handoff

## Session 3 status (2026-10-05, paused for the night) — read this first
Owner stopped for the night mid-session. Everything below is committed; big files are on the SSD.

### Done this session
- **Step A, fast scoring:** in-page JS loss, cached targets, 24 kHz, pipelined; 4–5× faster.
  research/04 §5.7.
- **Step B, synth-target Replicate (L8):**
  - imitation-feature loss (loudness, pitch contour with octave fix, relative and absolute brightness, flatness, attack);
  - synth-only templates;
  - lockstep CMA-ES with restarts, then LM polish and a 48 kHz final stage;
  - greedy simplification;
  - note segmentation with rests, vibrato caps, clip-edge handling, protected bends;
  - **3 options per take**, with extra restarts when a fit is poor.

  research/04 §5.8–5.10.
- **Listening rounds:**

  | page | ratings file | result |
  |---|---|---|
  | preview | `listen_round1_preview.json` | mean 3.6 |
  | final | `listen_round1_final.json` | mean 4.3 |
  | v4 | `listen_round2_v4.json` | mean 4.0 |
  | 3-option picks | `picks_round3_v5.json` | the lowest-loss option was picked only 3/9 times; owner liked the spread but found several pairs too similar |

  All files are in `spikes/render-poc/results/`. `prefs.py` predicts 4/9 held-out picks, against 3/9 for "lowest loss wins" (too few picks to conclude).
- **Runpod works:**
  - The key is the Runpod plugin's OAuth token in `~/.claude-amiles/.credentials.json`, used with the v2 REST API. Recipe in `spikes/runpod/README.md`; the memory file has it too.
  - The blank `~/.runpod/config.toml` was deleted at the owner's request.
  - One cpu3c 32-vCPU pod ran for ~15 min ($0.24) and was deleted. Balance $10.83.
- **L16, per-user voice calibration:** decision logged, and a local recorder built (`spikes/recorder/`).
  - Start it with `python3 spikes/recorder/server.py`, then open http://127.0.0.1:8765.
  - It records with AEC/NS/AGC off and offers bar-length takes at a BPM with a 1-bar count-in.
  - The owner recorded session **`/mnt/data/Auralize/recordings/owner-20261005-0608/`**:
    - full calibration: silence, ooh, eee, ahh, mmm, hhh, siren, steady, ta, ma;
    - **7 labelled imitations:**
      1. "lazer/buzzy synth" (2 bars at 90 BPM)
      2. "thumping bass synth" (2 bars)
      3. "wowowow spacey synth, high" (2 bars)
      4. "splunky funky goopy sound" (free 4 s)
      5. "machine gun rapid 'krrr' just breath" (1 bar)
      6. "whistle notes/flute/whistley synth" (2 bars)
      7. "warping sounding synth" (2 bars)

      `meta.json` holds the click times, BPM and bars.
- **Timbre-word reference library, round 1:** 18 words × 3 patches.
  `/mnt/data/Auralize/renders/words_v1/words.html`, sources in `spikes/descriptors/`.
  **Waiting on the owner's picks.**

### Update later the same night (session 3, continued)
- **Word library** (`spikes/descriptors/library.json`): rounds 1–2 picked. Round-3 winners: **airy = round-3 B**
  (owner: "by a lot"; definition: light, spacious, ethereal, like a breeze); glassy round 3 is pending
  (`renders/words_v3_glassy`, built from flicked-glass physics). GM presets with these names (FX 3 crystal,
  Pad 2 warm, Pad 7 halo, …) are planned as references once Step C makes soundfonts renderable.
- **Calibration profile** (`calib.py` → `recordings/owner-20261005-0608/profile.json`, copy in
  `spikes/render-poc/profiles/`):
  - brightness via the upper-band energy ratio ("alpha": ooh −26.7, ahh −20.6, eee −14.7 dB; the power
    centroid misordered ee/ah);
  - flatness mmm −6.3 vs hhh −2.9;
  - pitch range E2–D#4;
  - jitter 12.5 cents;
  - **latency ~230 ms (Bluetooth)**.
  Optional profile mapping in the loss (alphaTarget, mapped flatness); no profile = the old behaviour.
- **Line pipeline** (`replicate_lines.py`):
  - count-in trim with latency, onset-first notes (lenient YIN, unpitched notes borrow a neighbour's pitch),
    grid phase alignment (±80 ms), bar-based code;
  - fit on a ≤ 1.5 s excerpt, diverse options;
  - **speed:** 3 shapes picked by brightness, no automatic fx round, full 48 kHz polish only for option 1
    (imit_02: 27 s total, draft after 7 s; was ~100 s).
- `results_noprof.json` is done; the profile pass is running; the pick page is `renders/lines_v1/pick.html`
  (6 blind options per take plus a "notes/rhythm right?" question).
- Pod 2 was created then deleted unused (~$0.13); balance $10.70.

### Next, in this order (the owner wants to listen and test after each significant step)
1. **Word library:** ingest the owner's picks (they paste JSON). Save them to `spikes/descriptors/picks_v1.json`. Round 2 varies around the winners and re-interprets words marked "none".
2. **Calibration profile** from `owner-20261005-0608`:
   - brightness scale: harmonic brightness from ooh to eee (ahh as the midpoint);
   - noisiness scale: flatness from mmm to hhh;
   - pitch range from the siren;
   - natural jitter/drift from the steady note, used as the vibrato and bend threshold;
   - timing offset and spread from ta/ma against the click times (beats 5–8 after the count-in);
   - attack scale from ta to ma;
   - noise floor from the silence take.
3. **Person-relative features:**
   - map the take's brightness and noisiness positions in the user's own range onto synth ranges, by passing target values and scales into `featLoss` (e.g. `absBright`, `centScale`);
   - vibrato/bend thresholds come from the steady-note baseline.
4. **Long-take pipeline** for 1–8-bar lines:
   - trim the count-in using `clickTimes`, then segment notes/hits across the line;
   - quantise to the BPM grid with the measured latency offset;
   - emit bar-based Strudel code (1 cycle = 1 bar, `setcps(bpm/60/4)`), readable mini-notation;
   - fit the patch on 1–3 representative note units (medoid), then render the full line once for the final check;
   - unpitched lines (the "krrr" machine gun) → hit patterns.
5. **Option diversity:**
   - enforce a minimum descriptor distance;
   - when the pool lacks variety, generate constrained variants (darker, brighter, grittier, softer attack);
   - notes and rhythm stay identical across options;
   - no note splitting on short percussive hits (the kick "discrete switch" complaint).
6. **Run on the owner's 7 imitations:** a 3-option pick page, with vs without calibration. Feed the picks to `prefs.py`.
7. **Speed** (laptop 14–134 s per sound; goal: first draft 1–2 s, refined 5–10 s):
   - show the round-1 best early;
   - worklet effects only when analysis or a text hint asks;
   - prune structures;
   - start the LM earlier;
   - optionally a pod for batch runs.
8. **Then Step C** (unit-based instrument matching, SESSION3_PROMPT.md §4).
9. **Loose ends:**
   - the AVP Fixed-subset classification;
   - the f0 timing table;
   - D13 upstream bug report (owner's call);
   - stereo (A2DP) silence on the owner's WH-1000XM4: a system issue; mono HFP works and is in use.

### Owner preferences learned this session
- **Listening and process:**
  - listening tests at every significant step;
  - always 3 options, *decently varied*, with notes and rhythm preserved;
  - picks should tune the fitter (`prefs.py`).
- **Sound:**
  - no forced consonant clicks; the natural note is fine;
  - repeated same-pitch "da da" must stay separate notes;
  - drums from voice are fine as "the synth the voice imitated", not real drums.
- **Scope:**
  - the real use case is **lines of a track (1+ bars)**, not 1-second clips;
  - brightness etc. are only imitated relative to the user's own voice, hence calibration.
- **Calibration is per user and optional, never hardwired.** The owner's profile is a test of
  personalization, at most a seed for a default baseline until more voices exist. The pipeline
  takes a profile file as input. Evaluate with vs without a profile.
- **Housekeeping:**
  - watch token use;
  - avoid subagents unless asked;
  - commit and push as you go.

### Where things are
- **Working copy of the search code:** `/mnt/data/Auralize/ext/render-poc/` (has node_modules and dist).
  Synced into `spikes/render-poc/`. Rebuild the bundle with `node build.mjs` (Node 22: `/mnt/data/Auralize/ext/node22/bin`).
- **Key scripts:**
  - `score-server.mjs` + `fastfit.py`: the K-page render+score server and its client;
  - `synthtpl.py`: templates, analysis and note segmentation;
  - `step_b.py`: the search; env K, K48, RESTARTS, NOPT, POOR, R1/R2/R3, SRC, OUT, ONLY;
  - `make_pick.py`, `make_listen.py`, `prefs.py`.
- **Results folders:** `/mnt/data/Auralize/renders/{step_a, step_b_local, step_b_final, step_b_v3, step_b_v4, step_b_v5, pod1, words_v1}`.
- **Run Python drivers** with `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`. Local runs use 4 pages at nice 10.
- **Recorder server:** stopped for the night. Restart with `python3 spikes/recorder/server.py`.
- **Audio on this machine:** PipeWire.
  - Sonic Pi was shut down; it had been left running from an old terminal.
  - The headphones are on profile `headset-head-unit-msbc` (mono); the input is the LCS USB mic.


## Session 2 outcome (2026-10-05) — read this first
**The research phase is done.** Start with [HOW_IT_WORKS.md](HOW_IT_WORKS.md) (plain language), then [PROTOTYPE.md](PROTOTYPE.md).
- Deliverables: RESEARCH.md, APPROACH.md, PROTOTYPE.md, HOW_IT_WORKS.md; revised README, ARCHITECTURE, DECISIONS (L1–L14 logged; open D11–D14, D2, D7–D10), ROADMAP; LANGUAGE.md archived.
- Research notes: `docs/research/01–08`, one per track, all complete (08 = patents, licences, re-checked claims). The session-1 WIP folder was merged and removed; it's still in git history, and the session-1 scratchpad is backed up at `/mnt/data/Auralize/ext/prev-scratchpad/`.
- Spike code: `spikes/` (renderer PoC with determinism fix, page recycling, chunked rendering and batch server; CMA-ES fits of 10 voice sounds; benchmark scripts and results).
- Repo: private GitHub `Tennys0nmiles/Auralize`, branch `main`.
- Small loose ends: the Fixed-subset half of the AVP classification (track 1 §3.3) was cut off by a time limit; a few DSP-tracker noise/reverb cells in track 2 §A.9 were still running; the f0 timing table was never filled.

**Next:** the owner records the test set (PROTOTYPE.md §4) and answers D11 (Electron recommended); then build P1 Replicate (richer templates + in-page loss), P2 drums (hand-crafted features + 5-shot k-NN), P3 melody (SwiftF0/pYIN + HMM + grid), P4 listening page.

---

## Session 1 handoff (2026-10-05)

The brief is [NEXT_SESSION_PROMPT.md](NEXT_SESSION_PROMPT.md). Its "ask me questions first" step is
**done**: the answers are below, so don't ask them again.

## Owner's answers (decided 2026-10-05)

- **Replicate = literal.** Produce the closest Strudel synth/sample/effects version of the *recording
  itself*, voice colour included (formants, breath, noise). Loading the take as a sample is only a
  trivial upper-bound baseline, not the goal.
- **Workflow = record a take, then convert.** Offline analysis is fine and a few seconds of latency
  is OK. Rhythmic takes are recorded against the project tempo with a count-in.
- **Perform presets may come from:**
  - Strudel's built-in sounds: GM soundfonts, VCSL, drum-machine banks, Dirt-Samples
  - free redistributable libraries we add
  - the user's own packs

  **Not** DAWs or VSTs driven over MIDI.
- **GitHub:** read-only API use of the stored token is OK. It was verified as account
  **Tennys0nmiles** (5000/h core, 30/min search). Extract it in a subshell and never print it:
  `TOK=$(sed -nE 's#^https://Tennys0nmiles:([^@]+)@github\.com.*#\1#p' ~/.git-credentials | head -1)`
- **Runpod:** OK for important or compute-heavy steps. Before each pod, say plainly what it's for,
  the GPU, the runtime and the cost.

Defaults assumed, which the owner didn't object to:
- amateur voices on laptop or headset mics in normal rooms
- the user picks the mode; auto-detection is a nice-to-have
- zero-shot first, improved by optional per-user calibration and corrections
- non-commercial (NC) models and datasets are fine for research and evaluation only; shipped assets
  must allow commercial use; GPL/AGPL are fine

## Environment

- **Laptop:** i5-13420H (12 threads), 15 GB RAM, Intel integrated graphics only (no CUDA). The root
  disk has only ~16 GB free, so put everything on the SSD.
- **SSD:** `/mnt/data`, 357 GB free. Workspace: `/mnt/data/Auralize/{ext,datasets,models,renders}`.
- **Python venv (ready):** `/mnt/data/Auralize/venv`, with torch 2.14.1 (CPU), torchaudio,
  librosa 1.0, soundfile, scipy, scikit-learn, cma, nevergrad, mir_eval, pyworld, praat-parselmouth
  and torchcrepe.
- **Host tools:**
  - Python 3.12, npm 9, ffmpeg, Docker (no sudo needed), runpodctl (configured)
  - Node 18.19 is old: use Docker `node:22` or a user-space Node 22 on the SSD
  - no gh, no uv
  - the project is not a git repo

## Research status

Seven research tracks ran as parallel subagents when the session ended, and may not have finished.
Their notes were to land in
`/tmp/claude-1000/-home-xesun/d2758244-e0ff-456e-ba41-7a66612c89cc/scratchpad/research/`. Any that
existed at handoff were copied to `docs/research/wip/`. Check both places and redo the missing
tracks with the same scope:

1. Vocal percussion: beatbox → drums, datasets (AVP, LVT …), few-shot calibration. File:
   `01-vocal-percussion.md`
2. Melody transcription: f0 trackers, note segmentation, humming datasets, rhythm quantization.
   File: `02-melody-transcription.md`
3. Instrument choice (voice → most plausible preset), plus free libraries and user-pack formats
   with licences. File: `03-instrument-choice-presets.md`
4. Sound matching / inverse synthesis (the core of Replicate): literature, losses, search
   strategies, open-source code. File: `04-sound-matching.md`
5. Strudel/superdough audit and headless-rendering proof of concept. File: `05-strudel-audit.md`.
   The clone is meant for `/mnt/data/Auralize/ext/strudel` and the scripts for
   `/mnt/data/Auralize/ext/render-poc/`.
6. Products and open-source prior art, and checking that nothing yet turns mic input into Strudel.
   File: `06-prior-art-products-oss.md`
7. Audio-embedding models: licences, CPU speed, query-by-vocal-imitation evidence. File:
   `07-embeddings.md`

## Working hypothesis (not yet verified)

- **Replicate** is analysis-by-synthesis:
  - **Representation:** a compact "patch IR" that maps 1:1 to readable Strudel code. It has 1–3
    layers (a tone oscillator with formant or band-pass filters, filtered noise, a transient), and
    optionally a few time segments.
  - **Initialisation** comes from DSP analysis: f0 contour, loudness envelope, LPC formants,
    harmonics-to-noise ratio and spectral centroid.
  - **Refinement** uses CMA-ES against the *real* superdough renderer, scored by a composite
    perceptual loss: multi-resolution log-mel, f0 error in cents, loudness envelope and cepstral
    envelope.
  - **Re-pitchable:** prefer fixed-frequency filters to baked waveforms, so a sound stays playable
    at other pitches.
  - **Level of detail** is user-controllable. Using the take as a sample is the upper bound and the
    fallback.
  - **Later options:** an inverse network trained on synthetic renders (on Runpod), or custom
    Auralize synth voices registered in superdough if its built-ins can't express formants well
    enough.
- **Perform, drums:**
  1. Detect onsets.
  2. Compute per-hit features or embeddings.
  3. Classify with a zero-shot classifier, plus few-shot kNN calibration.
  4. Quantize to the known grid, compensating for input latency.
  5. Emit an `s()` pattern.

  Choose the kit by similarity to the samples in Strudel's drum banks.
- **Perform, melody:**
  1. Track f0 (pYIN, CREPE or PESTO-class).
  2. Segment notes (HMM or neural).
  3. Estimate tuning and key.
  4. Quantize rhythm with a simplicity prior.
  5. Emit `note()` or `n().scale()`.

  Choose the instrument role from register, articulation, envelope, vibrato and brightness cues
  plus embeddings, offering top-3 suggestions that learn from the user's choices.
- **Practical notes:**
  - Disable getUserMedia's echoCancellation, noiseSuppression and autoGainControl; they wreck
    beatboxing and humming.
  - Measure input latency.
  - Prefer Electron, so Web Audio is Chromium everywhere and search-time renders match playback.

## Remaining deliverables

- `docs/RESEARCH.md`: prior art, a reuse table with licences, datasets and gaps. Put the detailed
  notes in `docs/research/*.md`.
- `docs/APPROACH.md`: candidate approaches per mode, with trade-offs, failure cases and evaluation.
- `docs/PROTOTYPE.md`: the recommended direction and a first prototype with success and kill
  criteria, plus a recording protocol for the owner's own test set.
- Revise `README.md`, `ARCHITECTURE.md`, `DECISIONS.md` (log today's decisions) and `ROADMAP.md`.
  Move the superseded `LANGUAGE.md` to `docs/archive/`.
- Worth doing to ground the recommendation: a quick spike measuring headless Strudel render speed,
  plus a CMA-ES fit on about 10 vocal sounds.

## Findings so far

- **Track 6 (prior art) finished.** The full report is `docs/research/wip/06-prior-art-products-oss.md`.
  It found that the "nothing turns mic input into Strudel" claim is **false**:
  - At least 8 small 2026 repos already turn a hummed melody into `note()` code. The most
    relevant are strudel-tuner (AGPL), melograph (GPL) and mujic (AGPL).
  - Nobody does beatbox → Strudel drums.
  - Nobody copies the timbre of a recording into Strudel code (Replicate).
  - Nobody produces idiomatic pattern code from audio.

  Other notable items:
  - Beatrice (MIT; beatbox → 4 classes, with an AVP benchmark)
  - Decomposer (arXiv 2607.01849; MIDI → readable Strudel; Apache-2.0)
  - Synplant 2 Genopatch, the model for Replicate
  - per-user beatbox classifiers: 0.90 accuracy, against 0.73 for a single generic model
    (Delgado, SMC 2022)
  - **patents to check:** US11978473B1 (Bace: CNN classification of a user's vocal percussion,
    active to 2042) and WO2023172194A2 (ByteDance: beatbox transcription)
  - **community positioning:** Strudel and Tidal maintainers are hostile to LLM-written code.
    Position Auralize as a transcription and authoring aid, and don't send LLM-written code upstream.
- **Track 4 (sound matching):** a notes file existed at handoff (`docs/research/wip/04-…`) but may be
  incomplete. Check it.
- **Tracks 1, 2, 3, 5 and 7** were still running. Look for their files in the scratchpad path above.
  `/mnt/data/Auralize/ext/` already holds their work in progress:
  - `strudel`, `strudel-src`, `strudel-node`, `node22`, `pw-browsers` and `render-poc` (track 5)
  - `f0bench`, `venv-f0`, `notes-bench`, `nakamura-RT` (track 2)
  - `ADTOF-pytorch`, `vp-pylib` (track 1)
  - `03-presets` (track 3)

## How the previous session ended (2026-10-05)

The session hit its usage limit with tracks 1, 2, 3, 4, 5 and 7 still running. Each was told to save
its partial notes to `docs/research/wip/NN-*.md`, mark unfinished parts as TODO, list unchecked
leads, and keep re-saving. Treat every wip file as **possibly incomplete**, even if it looks
finished. Check each one for TODO sections, and redo only what's missing. Look for an even newer
copy in the scratchpad path above. Track 6 (prior art) did finish completely.
