# Session handoff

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
