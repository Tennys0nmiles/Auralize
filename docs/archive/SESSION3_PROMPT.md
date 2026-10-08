You were the first research session on Auralize (2026-10-05). You hit your usage limit, and a
second session picked up from your handoff. This prompt brings you up to date and gives you the
next work. Read it all before acting.

## 1. Orient (read these, in order)
1. `~/projects/Auralize/docs/HOW_IT_WORKS.md`: plain-language guide to the current design and
   the scorecard of what works.
2. `docs/HANDOFF.md`, section "Session 2 outcome". Ignore the session-1 parts below it; they're
   history.
3. `docs/DECISIONS.md`: decisions L1–L15 and open D11–D15. **L8 was revised** (§2 below) and
   **L15 is new** (text hints).
4. `docs/research/04-sound-matching.md` §5.6 and §9: the Replicate spike and its plan.
   `docs/research/05-strudel-audit.md` §4.4–4.8: the renderer and its gotchas.
5. Skim `docs/PROTOTYPE.md`, `APPROACH.md` (§1 Replicate, §4 instrument choice, §5 text hints)
   and `spikes/README.md`.

Repo: private GitHub **Tennys0nmiles/Auralize**, branch `main`, push over HTTPS with the stored
token (never the SSH key). Commit and push as you go. Big files stay on the SSD at
`/mnt/data/Auralize/`.

## 2. What session 2 did (short version)
- **Merged your partial notes** into clean `docs/research/01–08`. 01 vocal percussion and
  07 embeddings were rebuilt from your working files. 08 is new: patents, licences and
  re-checked claims.
- **Wrote the deliverables:** RESEARCH, APPROACH, PROTOTYPE, HOW_IT_WORKS. Revised README,
  ARCHITECTURE, DECISIONS and ROADMAP. Archived LANGUAGE.md. Your old scratchpad is backed up
  at `/mnt/data/Auralize/ext/prev-scratchpad/`.
- **Renderer** (`/mnt/data/Auralize/ext/render-poc`, copy in `spikes/render-poc`):
  - headless Chromium + superdough, 1 s candidate ≈ 6 ms in-page, ~190 renders/s on 8 pages;
  - **fixed non-determinism:** superdough's `ended`-event cleanup races offline rendering (the
    `vowel` ringing gets cut at random points), so `BrowserRenderer` ignores `ended` events;
  - **fixed a ~2 MB/render page leak** by recycling pages every 100 renders;
  - chunked overlap-add for long renders (61 s of dense music in 4.4 s);
  - batch server `render-server.mjs`.
- **CMA-ES Replicate spike** (`spikes/render-poc/cmaes_vocal.py`, results and WAVs in
  `/mnt/data/Auralize/renders/cmaes/`):
  - 10 real sounds: 4 vocadito sung notes, 2 HumTrans hums, 4 AVP beatbox hits;
  - 21-parameter template: 3 band-passed saws + band-passed noise;
  - loss −29% on average vs the DSP initialisation; 73% of the gain within 250 renders;
    ~35 s per 1 s sound at 1,500 renders;
  - the Python loss is the bottleneck (0.23 s vs render 0.12 s per batch of 16);
  - fidelity is template-limited.
- **Other measurements:**
  - AVP beatbox classification: hand-crafted features + k-NN = 0.82 calibrated, 0.80 with 5
    examples per sound, ~0.6 zero-shot; generic embeddings worse (0.67–0.78). Only the Personal
    subset finished.
  - HumTrans 50 clips: pYIN + note HMM onset F 0.83, onset+pitch 0.69 octave-invariant;
    basic-pitch 0.48.
  - f0 trackers: FCPE/RMVPE/CREPE-tiny ≈ 0.984–0.988 RPA, SwiftF0 0.980 but best OA at its
    default threshold. RMVPE weights are research-only, so SwiftF0 is the shippable pick.
  - Rhythm quantisation sim: ~99% for straight rhythms at ≤ 20 ms jitter; mixed triplets at
    fast tempos 81–89%.
- **Patents:** US 11,978,473 (Bace) and US 12,437,735 (ByteDance, granted 2025). Both need
  specific neural elements, and the drum design (DSP onsets + features + k-NN) uses none.
  Low risk.
- **Owner decisions this session:**
  - **L8 revised: Replicate = the synth sound the voice was imitating, not the voice.** Match
    imitation-relevant features (pitch movement, loudness shape and rhythm, relative brightness,
    noisy vs tonal, attack sharpness), not formants or breath. Use synth-only templates.
  - **L15:** optional per-take text hints ("techno synth", "heavy bass, low bit depth,
    crunchy"), **always parsed by an LLM, never a keyword table**. A small local model by
    default (Qwen3-1.7B/4B, Phi-4-mini, SmolLM3-3B or Granite-3.3-2B; D15 picks one). The output
    is grounded in Strudel's control registry and validated. Hints narrow the search; the audio
    decides. Off by default.
  - The owner prefers Electron (D11, still to confirm) and wants to listen and test whenever
    there is significant progress.

## 3. Approvals you have for this session
- **Runpod CPU pod, approved:** `cpu3c` Compute-Optimized, 32 vCPU / 64 GB RAM, ~20 GB disk,
  no GPU, ≈ $0.96/hour (live price checked 2026-10-05), for the Replicate experiments below.
  Delete it as soon as results are copied back. Anything beyond that (a GPU, more than ~2 hours,
  or a second pod) must be announced first with purpose, hardware, time and cost. Prepaid
  credit is only ~$11. Never top up.
- **VocalSketch download approved:** v1.1.2, Zenodo 1251982, ~4.6 GB, to
  `/mnt/data/Auralize/datasets/`.
- **L8 change:** already done in DECISIONS, HOW_IT_WORKS and APPROACH.

## 4. The work now (in this order; pause for the owner to listen/test after each step)
**Step A: fast scoring** (goal: a first draft 1–2 s after recording, refined ~5–10 s later).
1. Cache the target's spectrograms and features once; the spike recomputes them per candidate.
2. Move scoring into the render page with a WASM/JS FFT, so audio isn't shipped to Python and
   scoring runs in parallel on all pages.
3. Overlap rendering and scoring; use 3 resolutions at 24 kHz.
4. Progressive output: best-so-far after ~1–2 s, background refinement, stop when it stalls.
5. Compare CMA-ES alone vs CMA-ES (~300) + Levenberg–Marquardt polish with a finite-difference
   Jacobian (renders are deterministic, so this is fine). Report final loss vs render count.
6. A differentiable PyTorch proxy of the template is a later option, only if 1–5 aren't fast
   enough. The final answer must always be checked on real superdough.

**Step B: synth-target Replicate (L8) + richer template.**
- New loss on imitation-relevant features:
  - f0 contour in cents (relative to the analysed pitch);
  - loudness envelope;
  - spectral-centroid trajectory compared *relatively* (normalised per sound);
  - flatness / noisiness, and attack time;
  - an optional embedding re-rank (EfficientAT mn04, ~1 ms).
- Synth-only templates:
  - wave choice per layer (sine / triangle / saw / square / supersaw);
  - filter cutoff with envelope; FM; a transient/noise layer;
  - effects (`crush`, `coarse`, `distort`, `room`, `delay`);
  - 1–4 time segments for glides;
  - no `vowel` and no formant band-pass stacks.
- Outer loop over a few structures chosen from analysis; CMA-ES (+ LM) inside.
- Run on Runpod (approved pod). Package the setup as a reusable script in `spikes/`: Node 22,
  Playwright Chromium with deps, the built bundle from `render-poc`, a Python venv
  (numpy/scipy/librosa/soundfile/cma). Then re-run on the 10 spike sounds.
- **Give the owner** target + fit WAVs and the `.strudel` code, ideally as a small A/B listening
  page, before moving on.

**Step C: "sound unit" instrument matching** (owner's idea; replaces rendering the whole phrase
on every preset).
1. Segment the take into single sounds ("da", "bshh"), describe each one (features + an
   embedding), cluster them, and take the **medoid** as the user's typical unit, plus a measure
   of how much the units vary.
2. Pre-compute each preset's unit once, offline and cached: one note per preset at a few
   pitches and velocities. Use Strudel GM soundfonts (clean banks first), VCSL and drum banks.
3. Rank presets by unit-to-unit similarity at the nearest pitch, after pitch normalisation;
   optionally check the top ~5 by rendering the full phrase.
4. Evaluate on VocalSketch acoustic-instrument imitations (name-stimulus subset first), with
   MRR / top-1 / top-3 against the labelled instrument. Compare unit-matching vs
   full-phrase render-and-embed vs simple cue rules.
5. Show the owner a top-3 list per test phrase.

**Loose ends, if cheap:**
- the Fixed-subset half of the AVP classification (`classify_eval.py`; it was cut off by a time
  limit);
- the f0 timing table.

## 5. Practical gotchas (learned the hard way)
- **Token use:** the owner is watching it. Read docs in full only when needed, prefer targeted
  greps, and don't spawn subagents unless asked.
- **Run the CMA-ES/Python driver with `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`.** Otherwise
  BLAS threads spin and starve Chromium.
- **Never `pkill -f <pattern>` or `pgrep` with a pattern that also appears in your own command
  line**: it kills or stops your own shell. Use the `[c]hromium`-style trick or PIDs.
- **Keep page recycling on**, otherwise 8 pages fill 15 GB of RAM within ~4,000 renders.
- **The laptop must stay usable.** Heavy runs go to the approved pod; local runs use ≤ 4 pages
  and `nice`.
- **Datasets:** AVP and vocadito are CC BY 4.0. HumTrans is CC BY-NC (evaluation only). Check
  VocalSketch's licence file after download and note it in `08-verification.md`.
- **Update the docs** (04 §5.x, 03, HOW_IT_WORKS scorecard, DECISIONS if anything is decided)
  and save notes to the repo as you go, not at the end.

## 6. First message to the owner
Say in 3–4 lines what you understood and what you're starting with (Step A on Runpod, after
stating the pod details again). Then begin.
