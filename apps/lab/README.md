# Auralize Lab

A local app for checking each stage on its own, with built-in feedback (owner request, 2026-10-05).
Everything you rate goes straight to `/mnt/data/Auralize/lab/feedback.jsonl`. There's nothing to copy or paste.

```sh
bash apps/lab/restart.sh            # (re)starts it; then open http://127.0.0.1:8770
```

## Tabs
- **Melody:** hum, sing or whistle. Use a count-in and click at a BPM, or set Bars = 0 for free timing.
  - You get two transcriptions over your pitch line (orange), each played on a plain piano with no effects:
    - **A (filled boxes)** is the default: note boundaries from SOME, a pretrained singing model, with Auralize's own pitch and key spelling.
    - **B (outlined)** is the previous onset-first transcriber.
  - Rate A with 1/2/3, then pick the closer one with 4 (A), 5 (same) or 6 (B).
- **Rhythm:** beatbox → kick/snare/hat hits on the grid, played on a plain kit.
  - **Teach your sounds first:** press *Teach kick*, make the sound ~5 times, then press it again. Do the same for snare and hat.
  - In tests on 50+ people's own sounds, drum accuracy went from ~60% untaught to ~84% with 5 examples each.
  - Click a hit to correct its drum. Corrections are learned too (re-clicking the same hit re-labels it, so there are no stray examples).
  - **Beat editor** (tempo takes):
    - right-click a hit removes it;
    - double-click an empty spot on a row adds a hit;
    - Shift+click selects a hit: ←/→ moves it a 16th, ↑/↓ changes its drum, Delete removes it.

    The corrected beat is re-rendered (P / M) and saved as the take's answer key (`corrected_hits`; the detector's
    original is kept as `hits_auto`).
  - *Start over* forgets the taught sounds (a backup file is kept).
- **Replicate:** imitate a synth sound or line → the line is transcribed and three different synth patches are fitted. ~20–60 s.
  - 1/2/3 plays and picks an option, 0 = none fits.
  - The *profile* box uses your voice calibration.
- **Note editor** (Melody / Instruments, tempo takes): click a note, then ↑/↓ pitch, ←/→ move, Shift+←/→ length, Delete removes;
  double-click an empty spot adds a note. **L** plays your corrected notes with your take; Enter saves them with your rating
  (they become an exact answer key for that recording). "＋ Track" after L adds the corrected version.
- **Track:** "＋ Track" (**A**) on any result adds the option you last played; the Track tab plays all layers together
  (Space), with per-layer volume / mute / solo and the whole track's Strudel code.
- **Portamento** (header switch, set before recording), for Replicate and the Melody tab's plain synth:
  - **off**: every note re-attacks (as before).
  - **where I slid**: glides only into notes your voice slid into, at your own slide speed; the other notes re-attack.
  - **always**: all touching notes glide, over the *glide ms* you set.
  - A phrase plays on one continuous voice, like a mono synth in legato mode. It glides over bar lines (and held notes) and starts fresh at the loop point.
  - It's an Auralize engine extension, `.portamento(glide, bars)` (+ optional per-note `.glide("...")`). It works on the basic synth
    waves, not on sampled instruments.
- **Sing-back test** (Melody and Rhythm tabs, key **T**): recordings with an answer key.
  - The Lab plays a 1-bar count-in and a 2-bar target (a melody in your range, or a kick/snare/hat beat).
  - Then you copy it over the click; by default the target plays quietly in your headphones as a guide.
  - The result shows the target as dashed boxes plus a score for each transcriber. "Did you sing it right?" (1/2/3) marks takes where you slipped, so they don't count against the transcriber.
  - Levels 1–4 control difficulty (1 = easy: quarter/half notes, stepwise, 5-note range; quarter-note beats); G plays the target again.
- **Instruments** (the instrument matcher):
  - **Match:** pick a category (Brass, Woodwind, Strings, Guitar, …), optionally tick specific instruments, or leave it on "none".
    Record a line (R) and get the 3 best-matching presets playing your notes: 1/2/3 play and pick, 0 = none fits.
  - **Calibrate:** one preset at a time. **P** plays its three notes (replay as often as you like). **R** gives 3 clicks, then the
    instrument plays again underneath while you imitate it. **O** plays your take, R again redoes it, **N** / → next, ← previous.
    Filter by category; "only ones I haven't done" skips finished ones.
  - Calibrated instruments are matched voice-to-voice (your new take vs your own imitations); the rest use the sound-unit matcher.
- **Review:** a queue of items prepared for you (e.g. your earlier takes re-run with new code).
  - Same keys as above. Enter saves and opens the next item; `]` skips.
  - This replaces the separate listening pages.
- **Adjust** (Replicate and Instruments results, key **J**): tick what the sound "needs less" / "needs more" of
  (brighter, punchier, more reverb, …), pick the option, Refit. Replicate options are refitted to your take inside
  those limits; otherwise the words edit the code. The result is added as a new option (keys 1–9).
- **Ideas:** my recommendations to approve / reject / postpone (with a note), your own ideas, and a shared to-do list.
  Saved in the Lab data folder and read at the start of the next session.
- **History:** every take with its verdict. Click one to reopen it; 🗑 deletes a take and its feedback (kept in `trash/`, with Undo).

## Studio (http://127.0.0.1:8770/studio): the product-interface prototype
A first cut of the app itself (design: [docs/INTERFACE.md](../../docs/INTERFACE.md)):
- **Recording:** one loop. Pick **Beat** or **Line**, press **R**, and record 1/2/4 bars over the playing loop (use headphones).
  **✕ Cancel** (or Esc) stops a take during the count-in, the recording or its analysis; nothing is kept.
- **Sound:** a Line starts on its 3 best-matching instruments (1–3). **F** "fit my sound" adds three synth patches made from
  your recording (4–6).
- **Per-layer controls:** glide (G), octave (−/=), volume, mute, solo, and Delete (Ctrl+Z undo). **X** throws away the take you
  just recorded.
- **Octave:** a Line on an instrument starts in that instrument's playing range (a hummed bass line drops to the bass register).
  Your own −/= choice wins, even after you swap sounds.
- **Loops and song:** N new loop (the current one is kept), D duplicate (to vary it), [ / ] switch, double-click a loop
  to rename it. The **Song** strip plays the loops in order with repeats (− / +, ◂ ▸, ✕, "+ add a loop"); P plays the
  whole song; the code panel shows "this loop" or "whole song".
- **Edit** (E, or a layer's Edit button): a piano roll for lines (click a note, arrows, Shift+arrows, Delete, double-click
  adds) or a step grid for drums (click toggles). Space hears it, Enter keeps it, Reset goes back to the recording. Edits
  are kept on the layer (also across sound swaps); the take and its answer keys are untouched.
- **Adjust** (J, or a layer's Adjust button): "needs less / needs more" words. "My sound" layers are refitted to your
  recording (a new option in the sound list); instrument and drum layers get the words as code edits (Reset removes them).
- **MIDI:** the code panel's MIDI button exports "this loop" or "whole song" as a .mid file (one track per layer).
- **Code and export:** the whole loop's Strudel code is live underneath, with Copy, **Open in strudel.cc** (glides are left out
  there; the Lab's Track tab has the same button) and a WAV download.
- **Shared data:** it shares the Track, takes and trash with this Lab. Rating and correcting stay in the Lab.

## Showcase video of the loop
`MEM=2G scripts/capped.sh /mnt/data/Auralize/venv/bin/python apps/lab/showcase/make_showcase.py` makes an MP4 (1080p, ~1 min)
of how the current Studio loop was made, layer by layer:
- your voice take (with the loop so far underneath);
- a time-lapsed "thinking" step;
- what you did to the layer (picked another suggestion, fit my sound, octave, glide);
- the loop so far playing;
- at the end, the whole loop and its code.

How it works and options:
- It only reads the saved track and takes. Output goes to `/mnt/data/Auralize/showcase/<time>/`.
- `--stills` writes one PNG per step instead, to check the layout. `--final-s` sets how long the finished loop plays.
- The audio is rendered by the Lab's engine. The pictures come from `showcase/showcase.html`, which is filmed frame by frame
  (`capture.mjs` → ffmpeg), so the picture and sound are in exact sync.

## Keys
- R record/stop · Esc cancel a recording / sing-back / teach (nothing saved) · X discard the take on screen (Undo offered) · T sing-back test · G target · O your take · P piano/kit · M mix (take + transcription) · B / V transcriber B piano / mix · S plain synth · Space replay · Esc stop
- 1/2/3 verdict · 4/5/6 A-vs-B · tag keys as shown · N note · Enter save

## Admin
- **Fill the review queue:**
  - `python apps/lab/queue_import.py melody <recorder session>`
  - `python apps/lab/queue_import.py replicate <replicate_lines out dir> <recorder session>`
- **Transcriber B / SOME setup:** run once with `apps/lab/setup_some.sh`; it needs its own venv, `/mnt/data/Auralize/venv-some`.
  - Without SOME, A falls back to the onset-first transcriber and B is hidden.
  - SOME's weights are non-commercial: fine for this Lab, not for a shipped product (L11).
- **Restart one Lab:** `apps/lab/restart.sh [port]`. It only kills the Lab on that port.
  - A scratch instance for tests: `AURALIZE_LAB=<dir> bash apps/lab/restart.sh 8779`.
- **Data:** takes, results and renders are in `/mnt/data/Auralize/lab/{takes,renders}`; taught drum sounds are in `rhythm_examples.jsonl`.
- **Latency** defaults to the calibration profile's measured offset (`AURALIZE_PROFILE`).
- **Advanced** (under each result): tweak the detector and re-analyse the same take. Parameters are stored with your feedback.
