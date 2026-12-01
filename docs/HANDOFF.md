# Session handoff

## Session 5 (2026-12-01): D16 is the default note finder; mic test button
- **Owner:** "if the other note model [is] much better then change it it seems to still not be very good in studio".
- **Switched** (D16 decided, idea `d16-switch` approved): `analysis.py` sets `SEG_MODEL=nn` by default, so A (the
  notes the Studio, the instrument matcher and Replicate use) = Auralize's note model; B = SOME (the old default) when
  installed, else onset-first. `SEG_MODEL=some` restores the old order. `some_raw` (A's raw boundaries) stores `null`
  pitches for D16 (NaN would break the browser's JSON). The Progress tab plots A / B by position, so its A line is
  SOME before 2026-12-01 and D16 after (B was onset-first, then D16, now SOME). Lab help text updated.
- **Measured on the switch** (`analysis.melody` from the new code, 318 ms latency): the owner's 8 sing-backs A (D16)
  0.982 vs B (SOME) 0.903 (7/8 perfect; SOME worse on 4). The owner's two Studio takes of today (the same riff twice)
  differ only in places: D16 kept the second take's even 2-step rhythm where SOME split two notes.
- **Not fixed by the switch:** in those takes the pitch, not the boundaries, wobbles (the same riff came out with
  different intervals: tuning +41 cents on the first take, close to the rounding edge) and the suggested instruments
  for a low F2–F3 riff were Harmonica / Dulcimer / Trumpet. Ask the owner what sounded wrong before changing either.
- **Tested:** scratch Lab from a worktree: `studio_e2e.py` ALL PASS, `calib_baseline_e2e.py` ALL PASS, `ui_fakemic.mjs`
  (a line through D16, no errors). Needs a Lab restart to take effect (server code).

## Session 5, first part: mic test button
- **Owner:** "in studio how to test if my mic is working ... just a little thing i can toggle on that shows how much the
  mic is receiving".
- **Built:** the top bar's "mic off" text is now a 🎤 button. On: opens the mic (the status line names the input device)
  and shows the level; off: releases the mic (the next recording opens it again by itself; refused while recording).
  The bar is now in dB (-60 dB empty, 0 dB full; it was linear, so quiet input barely moved it), red when clipping,
  with words beside it: silent (< -50 dB), quiet (< -30 dB), good, too loud (clipping), from a slower peak hold.
  The capture worklet is loaded once per page (a second `registerProcessor('cap')` would fail).
- **Tested:** `ui_mock.mjs` 27/27 (6 new: on/off/on, the fake mic's room noise reads quiet -44 dB and its singing
  good -15 dB, matching the file's -41 / -14 dB peaks; an Audio take recorded after turning it off). Front end only;
  the owner's Lab was restarted on 2026-12-01 with session 4's code, and this reaches it on a page reload.

## Session 4 (2026-10-23): setting up on a new machine. Read this first
- **Owner:** "could you highly compress things needed and put them in repo ... jsut needs to be able to clone and give
  repo to claude and have claude figure out how the setup works".
- **Built:** `SETUP.md` and `setup/`. `setup/assets.tar.xz` (3.5 MB, `make_assets.sh` rebuilds it byte-identically)
  carries what exists nowhere else: the D16 note model, the presets' fingerprints, the owner's voice profile, the
  owner's 49 Calibrate imitations as numbers (no audio, picks left out) and the built renderer. `setup/setup.sh`
  downloads the rest (soundfonts and the uzu drum kit, both checked to be byte-identical to the owner's; Node 22;
  `npm ci`; headless Chromium; Python packages pinned from the owner's venvs; the singing model at a pinned commit)
  and ends with `apps/lab/tests/setup_check.py` on a scratch Lab.
- **No more `/mnt/data` in the running code:** everything is under `data/` (`apps/lab/home.py`; `AURALIZE_HOME`
  overrides). On the owner's laptop `data` is a link to `/mnt/data/Auralize`. The renderer finds its data from its own
  folder (`<data>/ext/render-poc`). `scripts/capped.sh` runs uncapped, with a warning, where there is no `systemd-run`.
- **Shipped baseline:** `server.base_calibrations()` now also reads `data/baseline/calib/` (`AURALIZE_BASELINE`; empty
  turns it off, as the tests' scratch Labs do). On a new machine it is every profile's baseline, "me" included. The
  owner's laptop has no `data/baseline`, so nothing changes there.
- **Drift fixed:** the SSD's renderer had two files never copied back to the repo (`match.py`: voice-domain hub
  correction, `eval_vocalsketch.py`); the repo now has them. The owner's Lab still runs the SSD copy, whose paths are
  the old hard-coded ones (still correct there).
- **Tested:** a fresh clone on the SSD (`/mnt/data/aurtest`, removed after), `setup.sh` in an empty environment: all
  7 steps, then `setup_check.py` ALL PASS (114 instruments; a Perform line rendered on the soundfonts; the shipped
  baseline covering 49 instruments; a beat on the drum kit; a Replicate, 41 s; notes by SOME), 4.8 GB, git clean.
  On the owner's layout (`data` -> the SSD), from a worktree: `studio_e2e.py` 21/21, `calib_baseline_e2e.py` 15/15,
  `setup_check.py` all pass (baseline skipped: not unpacked there).
- **The owner's laptop:** `~/projects/Auralize/data` -> `/mnt/data/Auralize` exists. The main checkout was left at
  af39125 because the Lab was running: at the next restart `git pull --ff-only` first, then `bash apps/lab/restart.sh`.
- **Open:** making the owner's `ext/render-poc` a link to the repo's `spikes/render-poc` (as on a new machine) at a
  Lab restart, so they can't drift again; the open items of part 10 below.

## Session 3, part 10 (2026-10-07): the owner's calibrations as everyone's baseline. Read this first
- **Owner:** "my impression recording calibrations ... should be the baseline across all accounts so that there isnt no
  impression of the instruments. the individualization still overrides that".
- **Built** (TECHNICAL 8.7, INTERFACE §8e): `server.base_calibrations()` = the owner's `calib/` imitations (picks left
  out), read live, for every profile but "me". `instruments.calibrated_boosts(..., base)` uses them only for presets the
  profile has no examples of, at `BASE_WEIGHT` 0.75 x (1 - closeness of the profile's own nearest examples): one own
  example replaces the owner's for that preset, and own examples that recognise the sound make the baseline step aside.
  `how`: `calibration` (owner's) vs `your calibration`; `boosts` entries gained a source; `baseline` = presets covered.
- **Measured** (`bench_calib_baseline.py`; no other voices exist yet, so the owner's 49 recordings pitch/formant-shifted
  stand in): ±2 semitones, owner calibrated the instrument meant: top 3 33% vs 10–14% sound match alone; ±4: the
  baseline rarely fires (14–20% vs 12–16%); owner did not calibrate it: a wrong #1 in 0–2% (20% for the owner's own
  voice); a user's own picks keep their accuracy within 1–2 points (step-aside; without it the owner's voice lost 6).
  Real other voices will tell more: the guest's takes record `boosts` with their source.
- **Tested:** scratch Lab on 8779, `t_base.py` (15 checks: baseline boost and label for a guest, full own boost for the
  owner, a guest pick overriding and stepping aside, the owner's files untouched by guest learning and reset) and
  `t_e2e.py` again (21 checks); both now in `apps/lab/tests/` (`calib_baseline_e2e.py`, `studio_e2e.py`).
- **State at handoff (2026-10-08):** everything is committed and pushed; the main checkout is at origin/main. The
  data drive was ejected on 2026-10-07 02:59 (by the owner's account, a clean unmount) and the Lab stopped at the same
  moment: plug the drive in and run `bash apps/lab/restart.sh`. The Lab then runs all of parts 9 and 10 for the first time (the owner has not
  yet heard the stronger adjust words, Audio mode, the Other picker or the baseline in the live Studio).
- **Open:** the owner tries the Studio as a new guest (Ideas to-do `t-studio-guest2`); the D16 A/B decision (idea
  `d16-switch`); the baseline on a real other voice (needs that person's Calibrate-style imitations: a guest Calibrate
  option does not exist yet); the weak adjust words (softer attack, longer notes, cleaner); part 8's list below.

## Session 3, part 9 (2026-10-06 late): the owner's guest-test feedback. Read this first
The owner tried the Studio as a guest. Their notes and what changed (INTERFACE §8e, TECHNICAL 8.7 and "Adjusting"):
- **"Calibration far too aggressive"** (Tremolo strings first on every line after one pick, Agogo always offered).
  Cause: reciprocal-rank fusion gave any calibrated preset a slot in a calibrated-only ranking, so with one pick it
  was a guaranteed #1 whatever the sound. Switching back and forth did NOT count extra (only a settled pick teaches;
  the guest's files: each take taught one instrument). Now `instruments.calibrated_boosts`: sound-match rank +
  a boost only where the take is close to the user's own examples (fixed scale `calib_scale.json`, T0 30 / T1 22;
  picks count half). Leave-one-out on the owner's 49 calibrations: truth uncalibrated, top-3 0/49 (old) → 4/49 (sound
  match alone 7/49); truth calibrated, top-3 38% → 29% (alone 10%). The guest's later takes were 40–70 away from
  their own examples: no boosts. Learning is "latest choice wins" (`learn_settled` / `unlearn`).
- **"Other" button:** "Other instrument…" at the end of every line's sound list / key O: all 114 presets by category
  with search (`/api/layer_instrument`, `which` = `gm:<preset>`; browsed ones stay in the list; teaches once settled).
- **Plain recording:** Audio mode (key A): the take cut to its bars on the beat grid, a sample
  (`render-poc/samples/rec/<take>.wav`, `s("rec_<take>").slow(bars)`, loaded on the render pages by `ensure_rec`).
- **Mouse editing:** drag notes (move / right end = length / draw on empty space), paint / erase in the beat grid.
- **"Adjust buttons don't do much":** bigger steps, sample-capable code edits (`bench_quick.py`,
  `bench_results/quick_2026-10-06.txt`), greyed-out impossible words (`adjust.can`), and the refit top-up
  (`wordcheck.py`: a refit that undid its word gets the code edit on top; `bench_results/words_refit_2026-10-06b.txt`).
- **Tested:** scratch Lab on 8779 (`t_e2e.py`: 21 server checks, incl. learning order, Other, Audio render = the clip
  at correlation 1.0, song and MIDI with an Audio layer; a refit with top-up surviving a note edit), Playwright with
  route mocks (`ui_mock2.mjs`: picker, search, drag edits, beat painting, Audio layer, greyed words) and with the
  fake mic (`ui_e2e3.mjs`); now in `apps/lab/tests/` as `studio_e2e.py`, `ui_mock.mjs`, `ui_fakemic.mjs`. Developed in a detached worktree so the owner's running
  Lab (which serves its HTML from disk) never saw half-done pages.
- **Next:** the owner listens to the words again (especially resonance, echo, scoop: no reliable measure) and tries
  a new guest; softer attack / longer notes / cleaner are still weak by the measures. The part 8 list below stands
  (D16 A/B decision first).

## Session 3, part 8 (2026-10-06 night, owner away): the owner's approved ideas built; D16 trained
- **Start with** the Lab's Ideas tab: the owner approved most ideas (notes quoted in the tab). Built this part:
  - **Studio profiles** (`?p=`; `pdir()`, `CTX` thread-local in server.py, `analysis.CTX.cal`): "me" = the owner's
    Lab data, "guest" = `lab/profiles/guest/`, wiped whenever a new guest starts. Per profile: voice.json, drum
    examples, calibrations, favorites, songs, Studio settings. Guests' takes are tagged and hidden from History.
  - **First-use setup** (`/api/setup?what=timing|low|high|ooh|eee|mmm|hhh`, `/api/teach`): opens for a new guest,
    Setup button re-runs it. "me" writes `lab/voice_studio.json`, which overrides the calibration profile's values.
  - **Headphones / metronome:** no headphones → loop and in-take click muted while recording; on-screen metronome
    always while recording (and inside the setup's timing step).
  - **New-loop count-in:** `/api/track_render?loop=X` renders another loop; its last bar is the count-in.
  - **Favorites** (`favorites.json`, `/api/favorite`, `/api/layer_favorite`, `fav_code`): patch / preset / code kinds.
  - **Learning from picks** (`learn_pick`, `learn_settled`): explicit Studio picks are learned once settled; the Lab's
    best-option verdict at once. Instrument takes now store per-note `units`.
  - **Songs** (`projects.json`, `/api/projects`): active song's files in the profile folder, others in `projects/`.
  - **Progress tab** (Lab, `/api/progress`).
  - Tested on a scratch Lab (8779) with Playwright + fake mic (`ui_who.mjs`, `ui_tail.mjs`, `ui_metro.mjs` in the
    session scratchpad); Node 22 is `/mnt/data/Auralize/ext/node22/bin/node`, browsers
    `PLAYWRIGHT_BROWSERS_PATH=/mnt/data/Auralize/ext/pw-browsers`.
- **D16 note model** (`spikes/noteseg`, RESULTS.md; model `/mnt/data/Auralize/models/noteseg/`): CRNN on log-CQT,
  trained on Runpod (RTX A5000, 1.3 h incl. data, ~$0.36; pod deleted; balance $30.32). v1 = run 1's step-2000
  checkpoint (both runs peaked early and then drifted toward the synthetic data; more real data / augmentation is
  the next lever). Beats SOME everywhere: HumTrans held-out step+pitch F 0.740 vs 0.726, Molina COnP 0.780 vs 0.718
  (COnPOff 0.601 vs 0.364), owner's 8 sing-backs 0.982 vs 0.903. Replicate (`bench_fit.py`, `SEG_MODEL=nn` vs some,
  8 takes): best-option loss lower on 5, equal on 2, worse on 1 (023949, a sliding line the model heard as one long
  note); mean 2.54 → 2.33. Now the Lab's transcriber B (`analysis.melody`, `LAB_B`); SOME stays A and the default
  (owner: "Keep SOME until you've confirmed ... we can do some A/B testing"). Decision: idea `d16-switch`.
- **Adjust words measured** (`apps/lab/bench_words.py`, 8 owner takes × 13 words × both ways; renders and codes saved,
  `remeasure` recomputes the audio measures): refits mostly land closer to the voice (median loss −4 to −10%) except
  "smoother" (+62%, wave change) and "more glide" (+10%). Fixed: words capped by the fit's own limits (natural ranges),
  "darker"/"warmer" undone by FM, filter-envelope shape, attack (held now: `keep()`/`brightness_allies`), timid lower
  bounds (vibrato 0.3 st, breath 0.08, reverb +0.25, resonance Q 8 with the cutoff brought below 2.5 kHz), "warmer"
  step 0.7× (was 0.8×), "cleaner" may not brighten. Final table: `apps/lab/bench_results/words_2026-10-06.txt` (the
  controlled setting moves as asked wherever it can; the audio measures for resonance, echo, scoop, glide and breath are
  too crude to confirm them: listen).
- **Next:**
  1. The owner's A/B of the note model (Melody tab 4/5/6) and the `d16-switch` decision. If approved: `SEG_MODEL=nn` as the
     default (analysis.melody A, Replicate, Studio), and stop starting SOME's 1.1 GB worker.
  2. D16 v2 if wanted: augmentation (pitch shift, noise, room) and more real singing; both runs peaked by step 2000.
  3. The owner's Studio feedback (guest + Setup, favorites, songs, no-headphones metronome).
  4. Listen to the adjust words on a few takes (especially resonance, echo, scoop, glide).
- **Instrument recognition from other people's imitations:** tested on VocalSketch (supervised, unseen people):
  instrument top-3 0.39 vs 0.08 untaught matcher, family level barely above majority; licence unclear. Logged as
  idea `instrument-prior` (recommend later/reject).

## Session 3, part 7 (2026-10-06 evening, owner away): speed-ups, adjust words, loops/song, Ideas tab
- **Start with** the Lab's Ideas tab (`/mnt/data/Auralize/lab/ideas.json`): the owner's approve / reject decisions and
  notes on 18 ideas, and the shared to-do list. Seed: `apps/lab/ideas_seed.py`; append new ideas with new ids.
- **Fitting speed** (`apps/lab/bench_fit.py run/compare/refit`): the Lab's own `replicate()` on 5 owner takes, with
  exact codes compared.
  - **Result:** 147 s → 94 s, identical fits, peak memory 3.75 → 2.0 GB.
  - **Determinism:** identical runs used to differ (Chromium's 1-ulp mixing noise turned into random LM jumps). Now:
    - LM Jacobian columns with an unchanged code are exactly zero and aren't rendered;
    - noise-level columns are zeroed;
    - Marquardt scaling has a floor.
  - **Render pages:**
    - forced GC (`--expose-gc`) instead of reloads every 100 renders (the "leak" was lazy GC);
    - reload after 48 worklet / reverb / echo renders (those contexts only free on reload);
    - staggered reloads;
    - at most 6 targets per page, restored lazily.
  - **Also:**
    - SOME weights memory-mapped (identical output, about 0.4 GB less private memory);
    - the scorer uses 3 pages;
    - option 1's 48 kHz polish runs alongside options 2–3, and the options' final stage runs in parallel;
    - pYIN memo.
  - **Not done:** a shared 24/48 kHz page pool (noise buffers and reverb IRs are per sample rate); reverb IR caching
    (it depends on the RNG position).
- **Adjust words** (`apps/lab/adjust.py`): 13 words.
  - **Quick:** code edits.
  - **Refit:** limits on the saved patch, then `replicate_lines.refit_excerpt`.
  - **Storage:** options store `patch` (struct spec + values). Endpoints: `/api/adjust` (new option),
    `/api/layer_adjust` (Studio).
  - **Measured refits** (8–20 s): reverb + grit peaked over the 4 GB cap until the worklet reloads; now 3.3 GB.
- **Studio loops/song:**
  - `song.json` (loops + arrangement); the edited loop stays in `track.json`.
  - Endpoints: `/api/song`, `/api/loop`, `/api/song_render`.
  - Export: `arrange([bars × repeats, stack(...)], …)`.
- **Next:** build the approved ideas. Likely first:
  - Studio note and beat editors (the patch is saved, so lines can be regenerated from edited notes);
  - learning from instrument picks;
  - new-loop count-in.

## Session 3, part 6 (2026-10-06): true portamento, the Studio, interface design — read this first
- **Portamento** (owner: "we need true portamento as an option"), in `render-poc/src/porta.mjs`, bundled:
  - `.portamento(glide, bars)`: touching notes become one voice per phrase, gliding exponentially in frequency;
  - FM depth scales along, so the timbre stays constant; the first note keeps its pitch envelope;
  - per-note `.glide("…")` (0 = re-attack);
  - phrases cross bar lines and held notes inside fixed `bars`-cycle blocks, so a scheduler gets the same answer however it slices time (tested);
  - the basic waves are re-registered with the stock synth code: renders of ordinary code are sample-identical (corr 1.000000 on saved fits).
  - **Lab:** header off / where I slid / always (glide ms only for always). Melody synth and Replicate options get the
    code; the contour-legato option and sampled instruments don't.
- **Lab memory:** idle ~2.1 GB (SOME worker 1.1 GB), peaks 3.75 GB for a few seconds at the end of each Replicate.
  `LAB_MEM` now defaults to 4G; 3.5G got the Lab OOM-killed on a second Replicate.
- **Studio** (`apps/lab/studio.html`, `/studio`): the first working cut of the product interface
  (`docs/INTERFACE.md`).
  - **Recording:** Beat / Line layers recorded over the playing loop.
  - **Sound picker:** Instruments' top 3; "fit my sound" runs Replicate on the same take and adds options 4–6.
  - **Per-layer edits:** glide and octave via `/api/layer_edit`, which re-writes the code only.
  - **Track:** sound swaps in place via `track_add` + `replace`; the loop is rendered in 2 passes, with pass 2 looped
    seamlessly.
  - **Tests:** end to end with a fake mic in Playwright on a scratch Lab.
  - **Shares** track.json, takes and trash with the Lab.
- **Replicate takes** now store `slide` per note, so glide can be switched after recording.
- **Concurrency:** `fastfit.ScoreServer._call` holds a per-server lock, so threads can share a render server;
  `/api/track_render` no longer takes the Lab's global LOCK. Measured: loop renders 0.4 s during a 22 s fit, and the fit
  is unaffected. Analyses still take LOCK, because they set process-wide `os.environ` knobs. Server creation is guarded
  (`MAKE_LOCK`).
- **Studio extras:**
  - auto-octave (`auto_octave` in server.py: fewest notes outside the preset's range, then the smallest shift; a manual
    octave wins and survives swaps);
  - "Open in strudel.cc" in the Studio and the Lab Track tab: the code goes in the URL fragment, `.portamento` stripped.
- **Beat editor** (Lab Rhythm tab, tempo takes):
  - right-click removes a hit, double-click adds one, Shift+click + arrows moves it or changes its drum;
  - `/api/edit_hits` stores `corrected_hits` (the answer key) and `hits_auto` (the detector's original), and re-renders kit + mix;
  - `A.kit_code()` builds the kit from hits;
  - `A.set_example()` re-labels a hit's taught example instead of appending one per click (correct_hit uses it too).
  - **Next:** a rhythm bench on the owner's corrected takes (`corrected_hits` vs a fresh analysis).
- **Next:**
  - the owner's Studio feedback and the INTERFACE §9 decisions;
  - step-grid and piano-roll editors inside Studio rows;
  - first-use flow;
  - export to strudel.cc (translate `.portamento`) and MIDI;
  - run fits without blocking the other renders.

## Session 3, part 5 (2026-10-06): review round 4 — read this first
- **Fixed from the owner's notes:**
  - notes held across a bar line were cut at the bar line (`bar_clip`);
  - free takes ran one 16th late, so the grid snap now searches whole-take shifts up to 1.2 steps (`RQ_WIDE`);
  - a very short scoop from up to 4 st below a note now merges into it;
  - the legato option now follows the sung pitch line continuously (`voice_contour` + `contour_code`), not notes with glides.
- **Known ambiguity:** two notes sung 0.5 st apart, right on the rounding boundary (take 041228's F3/E3), both get the
  same note. Only the legato option reproduces the difference.
- **Instrument matcher:** the owner calibrated 49 presets (pitch within 0.14 st, 144/147 notes usable). Voice-to-voice
  with MFCC + unit features, leave one note out: instrument top-1 0.38, top-3 0.63; category top-1 0.60, top-3 0.85
  (8 unit features alone: 0.09 / 0.20). Optimistic, since the references come from the same session.
  - **Next:** measure on real Match takes, i.e. the owner's picks (`ranking` and `how` are saved per take).

## Session 3, part 4 (2026-10-06): sing-back results, timing calibration, Instruments tab
- **Owner's sing-backs** (feedback.jsonl, `test` field):
  - the easy level is mostly perfect;
  - timing was the main error: onsets were late (B +55 ms, A +105 ms at 230 ms latency).
  - **Latency is now auto-calibrated** from "sang it right" sing-backs: 319 ms from 8 takes (`timing_calibration` in
    server.py). Re-scoring the saved takes: B 0.75 → 0.92, A 0.69 → 0.85 step+pitch.
- **A (SOME):**
  - fills notes the model misses (`SEG_RESCUE`); merges scoop pieces (`SEG_SCOOP`) and slivers;
  - pads its input; 1/16 gaps are filled on the grid (`GAP_FILL`);
  - held-out hums: step+pitch 0.727, sequence 0.783;
  - onset snapping was rejected (`SEG_SNAP` off).
- **Replicate:**
  - pitched lines get no noise layers and no oscillator noise (owner, again: "static / brush high noise");
  - the filter never closes below 1.5× the lowest note;
  - option 3 is the "legato slides / flutter" version when those are detected (owner: discrete notes by default);
  - flutter threshold 8×/10 dB.
- **Instruments tab** (`apps/lab/instruments.py`): Match (category / specific / none → top 3 presets on the transcribed line)
  and Calibrate (a preset's 3 notes a fifth apart, replayable; record the imitation with the instrument underneath; each
  note → a sound unit). Calibrated presets are ranked voice-to-voice against the owner's own imitations.
  - **Next:** once ~20+ presets are calibrated, measure the matcher on the owner's Match picks (calibrated vs sound-unit
    ranking), and use the per-note imitation units to learn how this voice maps to instrument register/brightness.
- **Memory:** heavy jobs only inside `scripts/capped.sh`; the Lab cap is LAB_MEM (3500M used: peak 2.6 GB with Replicate).

## Session 3, part 3 (2026-10-06): owner's review round 2
The owner reviewed the 19-item queue (feedback in `/mnt/data/Auralize/lab/feedback.jsonl`; many notes apply across items):
- melody endings clipped;
- whistle octave drops;
- a held note split into copies;
- wanted legato slides;
- in Replicate: static/buzz across all notes, harmonics louder than the main note, overlapping notes ("a voice can't
  do that"), too dry, and "krrr" should be a machine gun.

The owner also said their recordings were sloppy, so new ones go through the Lab's sing-back test.

**Built:**
- **Lab:**
  - **Sing-back test** (T): a target melody/beat, an answer key and per-transcriber scores.
  - **Trash/Undo** in History.
  - `restart.sh` uses setsid.
- **Transcription:**
  - Adaptive pitch ceiling: 1050 Hz, rising to 2.1 kHz only for whistles. The fixed 1000 Hz cap had caused the whistle's octave drops; a fixed 2.1 kHz made breath read as pitch.
  - Late last note kept on the last step; end fall-off folded.
  - Held-note merge (no dip ≥ 6 dB).
  - Slides (`mark_slides`) and flutter (`mark_trills`) marked on notes, shown in the Lab and written as Strudel `penv` glides / `tremolo`.
  - Benchmarks: held-out HumTrans step 0.877 / step+pitch 0.716 / sequence 0.765 (was 0.860 / 0.707 / 0.727); Molina COnP 0.757 → 0.708 (the price of merging held notes).
- **Static:** `static_audit.py` (harmonicity per option, one feature off at a time).
  - The pitch envelope and non-integer FM were the static sources; noise layers came next.
  - Fixes: in-tune sustain, whole-number FM ratios, `harmonic_clean()`, noise beds dropped when the fit allows (else ≤ −30 dB).
  - lines_v4 median HNR is 14.4 dB vs the take's 10.2 (lines_v3: 6.4).
- **Monophonic lines:** per-note release patterns.
- **Sing-back takes need no A/B vote:** both transcribers are scored against the answer key (`test.A`, `test.B` in
  feedback.jsonl), and the owner only self-checks (1 sang it right / 2 mostly / 3 messed up; one key saves).
  Decide A vs B from the scores of "right" takes (and "mostly", weighted lower); ignore "wrong" ones.
- **Lab safety and controls:** Cancel/Esc, Discard (X), teach sessions as History entries with Undo, and heavy jobs only
  inside a memory cap (`scripts/capped.sh`; the machine crashed twice from stacked jobs).
- **Open from this review:**
  - "too dry / should be wetter" (imit_04): a wet option variant is not built yet;
  - "more wow-wow / vowel shape change as the note sustains" (imit_03, imit_07): a filter-movement template;
  - "options too similar" (imit_07);
  - "low bass should be caught better" (krrr).

## Session 3, part 2 (2026-10-05, owner away)
The owner asked, then left for a long time:
- make note detection and melody transcription work, with a tool that shows the transcription on a plain piano;
- the same for rhythm, separately;
- fix the white noise/static in Replicate, which wasn't filtering breath;
- think hard;
- make reviewing fast, with a dedicated feedback UI.

Everything below is committed and pushed.

### What the owner does when back (about 15 minutes)
1. Open the Lab at **http://127.0.0.1:8770**. If it's down, start it with `bash apps/lab/restart.sh`.
2. **Review tab:** a queue of your 7 earlier imitation takes, re-run with the new code.
   - Melody A/B items: 1/2/3 rates A, and 4/5/6 picks the closer of A and B.
   - Replicate items: 3 options each, with and without your profile, blind. 1/2/3 picks, 0 = none fits, and tag *too noisy / static* if it still hisses.
   - Enter saves and opens the next item.
3. **Rhythm tab:** teach your kick, snare and hat (about 5 each), then beatbox 2 bars. Correct wrong hits by clicking them.
4. **Melody tab:** hum or sing a couple of lines at a BPM, then rate them.

Everything lands in `/mnt/data/Auralize/lab/feedback.jsonl`. The next session reads it from there.
(Two feedback lines and 8 takes from my own headless UI tests had leaked into the real Lab earlier in the session. They were moved to
`/mnt/data/Auralize/lab/tests_backup/`. Tests now use a scratch Lab: `AURALIZE_LAB=<dir> bash apps/lab/restart.sh 8779`.)

### Melody transcription (benchmarks: `spikes/notes-bench/`)
New tempo-mode benchmark `bench_grid.py`:
- **Data:** HumTrans references are MIDI on a 16th grid.
  - 50 clips were used for tuning.
  - **150 other test clips are held out**, with a transcriber-neutral bar-1 offset.
- **Metrics:** exact step, exact step + pitch (octave-invariant), and note-sequence accuracy.
- **Second check:** Molina 2014 sung melodies (`eval_molina.py`; sung-pitch references).

| version | HumTrans held-out: step / step+pitch / sequence | Molina: onset F / onset+pitch F |
|---|---|---|
| session start (onset-first, plain rounding) | 0.848 / 0.657 / 0.664 | 0.559 / 0.483 |
| + key spelling + scoop/blip merging | 0.862 / 0.699 / 0.735 | 0.547 / 0.46* |
| SOME raw (pretrained singing transcriber, its own pitch) | 0.855 / 0.684 / 0.694 | 0.894 / 0.832 (float pitch) |
| **default now: SOME note boundaries + our pitch + spelling** | **0.860 / 0.707 / 0.727** | **0.894 / 0.757*** |
| published systems shipped with Molina (best) | — | 0.66 / 0.573 |

\* Molina scores the pitch as actually sung, often off-key children. Spelling to scale notes loses ~4 points there by design; it gains on HumTrans, which scores the intended notes.

What changed, all in `replicate_lines.py`:
- **`spell()`:** the singer's tuning offset (circular mean), then floor/ceil snapping with a 0.3 st penalty for leaving the best-fit diatonic scale.
- **Scoop / fall-off / blip merging** in the onset-first segmenter.
- **SOME** (openvpi, MIT code, **non-commercial weights**) runs as a persistent worker (`some_worker.py`, venv `venv-some`, `apps/lab/setup_some.sh`). `line_events` uses its note boundaries when installed; `segments=False` forces onset-first.
- **`rquant`:** sigma 0.05; no crash on sounds before bar 1.
- **Tried and rejected:**
  - SwiftF0 instead of pYIN: no gain on note level.
  - Other per-note pitch estimators: noise level.
  - Local tuning drift: worse.
  - Hybrid onset unions: worse than SOME segments.
- **Licence:** for a shipped product, SOME must be replaced by a licence-clean segmenter (open decision D16).

### Rhythm (benchmarks: `spikes/vocal-percussion/`)
- **Classifier** (`apps/lab/drums.py`): session-2 hand features plus logistic regression trained on AVP (`drums_model.json`).
  - Once ≥ 2 taught or corrected examples exist per class, it uses 1-NN on the user's own sounds (3-NN from 6 per class).
  - The old Lab rules scored **0.50** on AVP.
- **End-to-end benchmark** `rhythm_bench.py`:
  - 2-bar patterns built from real AVP voices of held-out people (LOPO model), with lag + 20 ms jitter and a count-in, through `analysis.rhythm` exactly like a Lab take.
  - Hits on the right 16th: **0.956**. Drum accuracy, untaught: **0.60** (people's own sounds are hard: AVP Personal zero-shot ≈ 0.7).
  - **Taught 3 / 5 per sound: 0.82 / 0.84.** That's why the Rhythm tab now asks you to teach first.
- **Bugs found and fixed:**
  - The level feature read the zero-crossing rate.
  - Taught examples were silently ignored: a feature-length check expected 61, but there are 56.
  - The teach flow double-triggered.
- **Tuning:** onset delta 0.07; quantiser sigma 0.05.
  - With sloppier 35 ms timing: hits 0.896 → 0.911.

### Replicate noise ("static")
- **`noise_audit.py`** measures:
  - the level in gaps between notes, which should be silent;
  - excess spectral flatness during notes vs the take;
  - the high-frequency share;
  - noise layers in the code.
- **lines_v2** (what the owner heard):
  - gaps typically −17 dB, with 11/30 options louder than −40 dB;
  - +5.6 dB more noise-like than the take, with 3.7× the take's HF energy;
  - 13/30 had a noise layer, 11/30 oscillator noise > 0.1.
- **Root cause of the worst cases:** when the short fit excerpt looked unpitched, the pitched-take protections were skipped. That allowed noise-only patches, e.g. "notone+pink" for the buzzy lazer take, and uncapped noise.
  - **Fixed:** a line that transcribes as notes is pitched, so it gets no noise-only patches and the noise caps always apply.
  - The final line is played in tune: the fitted detune only absorbed the singer's tuning offset.
- **Second cause:** the noise cap was an absolute gain (0.12). Next to a quiet fitted tone, a full-band bed still sat ~5 dB below the sound.
  - **Fixed:** `tame_noise()` renders the final line with and without each sustained noise bed and scales it to ≤ −24 dB of the whole. Attack clicks are left alone.
  - It's used in both the batch and the Lab Replicate.
- **Also fixed:**
  - fractional mini-notation weights (`@0.2`) made some search renders 10× slower (imit_04: 302 s → 31 s); weights are now integers;
  - "hits" lines kept the excerpt's note pattern on their tone layer.
- **lines_v3, all 30 options on the 5 pitched takes (both conditions), vs lines_v2:**

  | measure | lines_v2 | lines_v3 |
  |---|---|---|
  | gap level | −17 dB (11/30 louder than −40 dB) | digital silence (0/30) |
  | excess flatness vs the take | +5.6 dB | +1.9 dB |
  | HF energy vs the take | 3.7× | 1.2× |
  | oscillator noise > 0.1 | 11/30 | 0/30 |

  Noise beds are now present in 20/30 options, but all are ≤ −24 dB.
- Renders: `/mnt/data/Auralize/renders/lines_v3`, queued in the Lab's Review tab (14 Replicate items: 7 takes × with/without profile, blind).

### Step C (instrument from voice) on VocalSketch
- **Data:** 483 imitations of 24 acoustic instruments (`eval_vocalsketch.py`; `/mnt/data/Auralize/units/vs_eval.log`).
- **Result:** best GM family top-1 is 0.18 vs 0.06 chance; top-3 is 0.38; instrument MRR ≤ 0.115.
- **Conclusion:** vocal imitations of acoustic instruments carry weak cues. Instrument choice should come from the user's pick, prefs and text hints, with sound matching only as a weak prior. This is consistent with the 3-option design.

### Review and feedback (the "streamlined" ask)
- **The Lab is the single feedback UI:**
  - keyboard-only verdicts;
  - a **Review tab** that walks a prepared queue (`apps/lab/queue_import.py`), with auto-advance after each save;
  - feedback saved to JSONL;
  - no separate HTML pick pages or pasted JSON anymore.
- **Melody A/B data (4/5/6)** will decide whether SOME stays the default on the owner's own voice.

### Next (for the next session)
1. **Read `feedback.jsonl`:**
   - A vs B closer counts;
   - melody verdicts and tags;
   - Replicate picks and "too noisy" tags, per condition (`condition` in each take JSON).
2. If the owner taught drum sounds, check per-class accuracy on their beatbox takes. Consider an open-hat class.
3. **D16:** a licence-clean note segmenter. Options:
   - train a small onset/offset model on CC-BY data (vocadito, AVP-style hums);
   - check ROSVOT and others' licences;
   - keep onset-first as the shipped fallback.
4. **Replicate:** gaps are clean now. Next, check the owner's picks and "too noisy" tags per condition (with vs without profile).
5. **D15 hints:** all 5 local models are weak with the sparse format (`spikes/hints/hint_eval_sparse.py`):
   - best is Qwen3-4B: field accuracy 0.69, 19% invented constraints, 3/50 fully right, ~15 s per hint on the laptop CPU;
   - the dense format invented constraints 86% of the time;
   - recommendation: an online model via the user's key (DECISIONS D15). Test one hosted model when the owner gives a key.

## Session 3 status (2026-10-05, paused for the night)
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
8. **Then Step C** (unit-based instrument matching, archive/SESSION3_PROMPT.md §4).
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


## Session 2 outcome (2026-10-05)
**The research phase is done.** Start with [HOW_IT_WORKS.md](HOW_IT_WORKS.md) (plain language), then [PROTOTYPE.md](PROTOTYPE.md).
- Deliverables: RESEARCH.md, APPROACH.md, PROTOTYPE.md, HOW_IT_WORKS.md; revised README, ARCHITECTURE, DECISIONS (L1–L14 logged; open D11–D14, D2, D7–D10), ROADMAP; LANGUAGE.md archived.
- Research notes: `docs/research/01–08`, one per track, all complete (08 = patents, licences, re-checked claims). The session-1 WIP folder was merged and removed; it's still in git history, and the session-1 scratchpad is backed up at `/mnt/data/Auralize/ext/prev-scratchpad/`.
- Spike code: `spikes/` (renderer PoC with determinism fix, page recycling, chunked rendering and batch server; CMA-ES fits of 10 voice sounds; benchmark scripts and results).
- Repo: private GitHub `Tennys0nmiles/Auralize`, branch `main`.
- Small loose ends: the Fixed-subset half of the AVP classification (track 1 §3.3) was cut off by a time limit; a few DSP-tracker noise/reverb cells in track 2 §A.9 were still running; the f0 timing table was never filled.

**Next:** the owner records the test set (PROTOTYPE.md §4) and answers D11 (Electron recommended); then build P1 Replicate (richer templates + in-page loss), P2 drums (hand-crafted features + 5-shot k-NN), P3 melody (SwiftF0/pYIN + HMM + grid), P4 listening page.

---

## Session 1 handoff (2026-10-05)

The brief is [archive/SESSION1_PROMPT.md](archive/SESSION1_PROMPT.md). Its "ask me questions first" step is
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
