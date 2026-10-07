# The product interface

_2026-10-06, session 3 part 6. Owner: "think deeply about the actual interface for the thing". This proposal turns what the
Lab has taught us into the app a musician would use. The Lab stays as the testing and labelling tool. A first working
cut of the interface below is in `apps/lab/studio.html` (http://127.0.0.1:8770/studio)._

## 1. What the Lab taught us (the constraints the interface must respect)

| Finding (where) | Consequence for the interface |
|---|---|
| A voice makes one note at a time. Transcriptions must never overlap (owner, review round 3). | Every recorded layer is a monophonic line or a beat. Chords and harmony come from editing or from stacking takes. |
| Personal calibration matters most: drums go from ~60% untaught to ~84% with 5 examples each. Voice-to-voice instrument matching gets top-1 0.38 vs 0.09; latency is 319 ms measured vs 230 ms guessed. | Calibration is part of first use (3 minutes) and keeps improving quietly as the user works. Never more than one short step at a time. |
| Takes go wrong all the time: a mistake, a cough, a late start. Cancel, discard and redo were the most-asked-for Lab features. | Recording must be cheap: one key starts it, the same key redoes it, Esc cancels. Nothing is "saved" until the user moves on. |
| Breath and static were the top complaints about Replicate results. Discrete notes are the default; legato is a choice (owner). | The clean, discrete version is the default. Articulation (glide, legato, flutter) is a per-layer setting that can be changed after recording. |
| Replicate takes 20–60 s; Melody about 2 s; Rhythm about 1 s; instrument matching a few seconds. | The record → hear loop uses the fast paths. A fitted "my sound" patch replaces the placeholder in the background when it's ready. |
| Rating every take is tedious. The note editor's corrections are the most valuable labels (exact answer keys). | No ratings in the product. What the user keeps, swaps, redoes and corrects is the feedback. |
| Instrument choice: categories first, specific picks optional, or none (owner). | A sound picker with category chips. Suggestions are ranked by how the user imitated the sound. |

## 2. The core loop

The product is a **loop-based sketchpad**. Everything serves one 10-second loop:

```
   listen ──► record over it ──► hear it back in the mix ──► keep / swap sound / redo ──► next layer
     ▲                                                                                      │
     └──────────────────────────────────────────────────────────────────────────────────────┘
```

- **Record over the loop** (overdub) with headphones: the existing layers play while you hum the next one. That's how
  people actually build music. Without headphones the loop is muted while recording and only the click plays, because
  echo cancellation would damage the analysis.
- **Hear it immediately, in context**: the new layer drops into the playing loop with its best guess. Switching sounds
  (1/2/3) is instant: the code changes and nothing is re-recorded.
- **Two intents**, chosen before recording (one key each):
  - **Beat** (beatbox → drums).
  - **Line** (hum, sing or whistle → notes played by a sound).

  Replicate ("make the sound I'm imitating") and the instrument matcher ("it sounded like a trumpet") answer the same
  question: *what plays this line?* In the product they become one **sound picker** on a Line layer:
  - the top 3 suggestions from the presets (matched to how you imitate them, filtered by category);
  - "**Fit my sound**", which runs Replicate on the take in the background and offers the fitted patch as a 4th option
    when it's ready (~30 s).

  The Lab keeps them as separate tabs for testing.
- **Auto-detect as a hint, not a switch**: the analysis already knows a beat from a line (`line_kind`). If you recorded
  a beat while Line was selected, the app says "That sounded like a beat. Make it drums? (B)" rather than silently
  switching.

## 3. Screens

### 3.1 The studio (the only main screen)

```
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│ ▶ Space  ■   90 BPM   loop 2 bars  │  ● R  Record [ Beat | Line ]  4 bars  count-in ✓  🎧 overdub ✓  │
├──────────────────────────────────────────────────────────────────────────────────────────────┤
│ LAYERS                                  bar 1            bar 2                    vol  M S  │
│ ┌ Drums      kit: 808 ▾                │ ● · ● · ● · ●  │ ● · ● · ● ● ● ·         ▮▮▮▯  · · │
│ ├ Bass       Synth bass 1 ▾  [1][2][3] │ ▬▬   ▬▬▬▬  ▬   │ ▬▬   ▬▬▬▬  ▬            ▮▮▯▯  · · │
│ ├ Lead       my sound (fit) ▾ glide ▾  │   ▬▬▬╱▬▬  ▬▬   │ ▬▬╲▬▬▬    ▬▬▬           ▮▮▮▯  · · │
│ └ + record a new layer (R)                                                                  │
├──────────────────────────────────────────────────────────────────────────────────────────────┤
│ CODE (live, editable)                                                    Copy · strudel.cc · WAV · MIDI │
│ setcps(90/60/4)                                                                             │
│ stack(                                                                                      │
│   s("<[bd ~ sd ~ ...]>").bank("RolandTR808"),                                               │
│   note("<[a1@2 ~ c2@4 ...]>").s("gm_synth_bass_1"),                                          │
│   note("<[e4@3 g4@3 ...]>").portamento(0.08, 2).s("sawtooth").lpf(2400)...                   │
│ )                                                                                           │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

- **Layers** are rows on a shared bar ruler: notes drawn as a mini piano roll, hits as dots per drum. Click a row to
  select it; **E** opens its editor (§3.2).
- **The sound control on each row** is the picker. Three numbered suggestions plus "More…" (category browser with
  preview on hover). For a Line there's also "Fit my sound".
- **Per-layer articulation** (Line layers on synth sounds): *notes / glide where I slid / always glide / follow my
  voice*. It can be changed after recording, since it only re-renders the code. The Lab asks before recording because it
  re-runs the analysis; the product shouldn't have to.
- **Octave** buttons (−/+) on Line rows. Bass lines are usually hummed an octave or two up. The matcher can propose
  the octave from the instrument's natural range (it already knows the ranges, `instruments.NAME_RANGE`).
- **The code panel** is always visible and is the source of truth. Editing it updates the rows where the edit can
  be parsed back, and otherwise marks the layer "custom code".

### 3.2 Editors (one per layer kind, opened in place under the row)

- **Line → piano roll.** The Lab's note editor: click, arrows for pitch and time, Shift+arrows for length, Delete,
  double-click to add. Plus **Q** quantise strength, **K** keep-in-key, transpose.
- **Beat → step grid.** Rows kick / snare / hat (and open hat, clap when taught), 16 steps per bar. Click toggles a hit;
  Alt-click sets an accent. A hit's colour shows its confidence, so the user knows where to look.
- **Sound → macro knobs** for fitted synth patches: *Brightness* (lpf), *Attack*, *Release*, *Glide*, *Wobble* (vib),
  *Space* (room/delay). Each knob maps to one or two parameters in the code, so the code stays readable.

Every edit is also a label. Corrected notes and hits become exact answer keys for that take, as the Lab's note
editor already does.

### 3.3 First use: "Get to know your voice" (3 minutes, skippable, resumable)

1. **Headphones + level**: say "ta" a few times, then the meter and a pass/fail tick.
2. **Timing**: sing back four clicks (or a 2-bar easy melody). This measures the round-trip latency. The Lab's
   sing-back calibration does exactly this and found 319 ms.
3. **Range**: hum your lowest comfortable note, then your highest. This sets the targets, the octave mapping and the
   calibration notes.
4. **Your drum sounds**: kick, snare and hat, 5 each (D17; 60% → 84%).
5. Later, and optional: **"Teach me your trumpet"** cards in the sound browser (the Lab's Calibrate flow: hear three
   notes, imitate them with the instrument underneath). A "knows your voice" meter per category shows how much
   matching has to go on.

### 3.4 Export

- **Copy code** / **Open in strudel.cc**. The URL fragment carries the code.
  - Studio v0 strips Auralize-only extensions (`.portamento()`) with a comment.
  - Later, glides could become per-note pitch slides (`penv`) where the patch has no pitch envelope of its own, or the
    contour form (`contour_code`) when the take's pitch line is kept.
- **WAV** (offline render, the same engine), **MIDI** (the layers' notes and hits: we have them exactly), and **stems**.

## 4. Keyboard (the whole loop works without the mouse)

| Key | Action |
|---|---|
| Space | play / stop the loop |
| R | record a new layer (count-in, then the take, over the playing loop) |
| X | throw away the layer just recorded (then R records it again) |
| B / L | record intent: Beat / Line |
| Esc | cancel a recording (nothing saved) |
| 1–9 | pick the selected layer's sound: 1–3 matched instruments, 4–6 "my sound" A–C once fitted (F) |
| ↑ ↓ | select layer · M mute · S solo · Delete remove (Undo with Ctrl+Z) |
| E | open the selected layer's editor (not in Studio v0) · F fit my sound · G cycle glide · −/= octave |
| C | copy the code |

## 5. Learning without ratings

| User action | What it teaches |
|---|---|
| Keeps suggestion k | rank-k hit for the matcher (Lab: `ranking` per take) |
| Swaps to another sound | the first pick was wrong; the new one is a positive label |
| Redoes the take right after hearing it | a weak negative for the transcription; the pair (bad take, good take) is useful |
| Corrects notes or hits | exact answer key (the most valuable label) |
| Changes articulation | a glide/legato preference per user; it becomes their default |
| Teaches a sound / calibrates an instrument | direct calibration data |

The Lab's explicit ratings, A/B votes and tags stay where they belong: in the Lab, for development.

## 6. Speed budget (what makes the loop feel alive)

| Step | Target | Today (Lab, this laptop) |
|---|---|---|
| Beat → hits playing in the loop | ≤ 1.5 s | ~1 s analysis + render |
| Line → notes on a preset | ≤ 3 s | ~2–5 s (SOME + matching) |
| Switch suggestion | instant | code swap + re-render of the loop (~1 s) |
| Fit my sound | background, ≤ 30 s | 20–60 s |

## 7. How this maps onto what exists

| Product part | Exists today | Missing |
|---|---|---|
| Record over a loop | Lab recording (count-in, click, latency) | overdub playback (Studio v0 has it), headphones check |
| Beat | Rhythm tab + teaching + hit correction | step-grid editor |
| Line on presets | Instruments → Match (+ calibration) | octave proposal, "more sounds" browser |
| Fit my sound | Replicate (3 options) | background job + progressive swap-in |
| Articulation | portamento off / where I slid / always; legato contour option | post-hoc switch (Studio v0: re-renders from the take's notes) |
| Layers + code | Track tab (layers, volume, mute, solo, code) | parse-back from code edits, sections/song form |
| Export | code copy, track WAV render | strudel.cc link + extension translation, MIDI, stems |

Roadmap fit:
- M2 (shell + playback) and M4 (timeline) are this screen.
- M3 (record + perform) is the record bar and first use.
- M5 is "Fit my sound".
- M6 is §3.4.

## 8. What Studio v0 does (apps/lab/studio.html, http://127.0.0.1:8770/studio)

- **Recording:** one loop; Beat / Line layers recorded over it, with count-in, optional click and headphone overdub.
- **Sound picker:** instruments first, then "Fit my sound" adds three fitted synth patches as options 4–6.
- **Per-layer edits:** glide (off / where I slid / always, on synth sounds) and octave. Both re-write the code only, with
  no re-analysis.
- **Mix and code:** volume, mute, solo, rename, delete + undo, and X to throw away the last take. Live code, Copy, WAV
  download, and Open in strudel.cc (`.portamento` is stripped with a comment, because faking glides with `penv` would
  overwrite fitted patches' own pitch envelopes).
- **Auto-octave:** an instrument suggestion starts in the octave that puts the line in its playing range (§3.1); a
  manual octave change wins.
- **Shared data:** it shares the Lab's Track (track.json), takes and trash.
- **Not yet:** editors (§3.2), first-use flow (§3.3), MIDI export (§3.4), the beat-vs-line hint beyond "no
  notes / no hits found", and analysing a new take while a fit runs. Loop renders and sound swaps already work during a
  fit, because the render servers are thread-safe per request.

## 8b. From loops to a song (built 2026-10-06)

People already think in parts ("the verse", "the chorus"), so the most approachable model is **loops as named parts,
and a song as those parts in order**:

- **A loop is a part:** a set of layers, its own length (bars), and a name (Intro, Verse, Chorus…).
  - **New loop** (N) keeps the current one and starts empty.
  - **Duplicate** (D) starts from a copy. That is how variations are made: the chorus is the verse plus a lead layer,
    the drop is the verse with the drums muted.
- **The song is a strip of sections**, each with its repeats: Intro ×1 → Verse ×4 → Chorus ×4 → Verse ×4 → Chorus ×4.
  - A new loop joins the strip automatically (×2), so "Play song" (P) works straight away.
  - Sections are reordered with ◂ ▸ and their repeats changed with − / +.
- **Every section starts its loop at bar 1.** Bar lines line up because all loops share the song's tempo.
- **Export:** the song exports as plain Strudel, `arrange([bars, loop], …)`. "Whole song" in the code panel shows it.
- **Next steps** (in the Lab's Ideas tab for approval):
  - fills at section changes (a drum fill or a riser in the last bar);
  - the count-in of a new loop playing the end of the previous one, so the new part follows on naturally;
  - projects, for several songs.

## 8c. Adjusting a sound with words (built 2026-10-06)

"Needs more / needs less" is how people describe sound. So every result has an **Adjust** table, opened with J or the
Adjust button on a Studio layer.
- **The words:** 13 everyday ones, each with a "less" and a "more" side:
  - darker / brighter;
  - colder / warmer;
  - softer attack / punchier;
  - shorter / longer notes;
  - less / more resonant;
  - cleaner / grittier;
  - smoother / buzzier;
  - steadier / more vibrato;
  - drier / more reverb;
  - less / more echo;
  - less / more scoop;
  - less / more breath;
  - no / more glide.
- **Each word moves fixed settings in a fixed direction**, so the same request always does the same thing.
- **On a fitted sound, Refit keeps it yours:** the words become limits, and the rest is re-fitted to the recording.
- **The result is a new option**, so before and after can be compared.

## 8d. Who is recording, first use, favorites, songs (built 2026-10-06)

The owner's decisions on the Ideas tab, built into the Studio:
- **Profiles:** "me" (the owner's Lab data) or "guest". Choosing guest always starts a fresh one (the previous guest's
  recordings, songs, favorites and drum examples are removed), so other people can try it. A guest's takes stay out
  of the Lab's History. Server: every Studio call carries `?p=guest`; guest data lives in `lab/profiles/guest/`.
- **First-use setup** (opens for a new guest; the Setup button re-runs it; every step skippable):
  1. Headphones? (no: the loop is silent while recording, and the in-take click too);
  2. timing: "ta" on 8 clicks after a 4-click count-in (the device delay; rejected if the "ta"s are uneven);
  3. range: lowest and highest comfortable hum;
  4. voice colour: "ooh", "eee", "mmm", "hhh" (the references Replicate and the instrument matcher compare against);
  5. drum sounds: kick, snare, hat, 5 each (D17).
- **Metronome on screen** whenever recording: four dots (count-in grey, take in colour) and the bar number. Says
  when the loop is muted for lack of headphones.
- **A new loop's count-in** plays the last bar of the loop before it (in the song, else in loop order), with
  headphones, so the new part follows on.
- **Favorites:** ☆ next to a line layer's sound saves it under a name (a fitted patch, an instrument, or the code).
  Favorites appear at the end of every line's sound list and as "★ Favorites" in the sound category, where a new
  line is played on each favorite.
- **Learning from picks:** choosing an instrument for a line (1–9 / the sound list / Other) is remembered on the layer;
  once it settles (the next recording, a loop or song switch) that line's notes become calibration examples for the
  instrument, for this profile only. Only the sound the layer ends up on counts (§8e). The Lab's "best option" verdict
  on an Instrument take does the same at once.
- **The owner's calibrations are everyone's starting point:** a profile with no examples of its own for an instrument
  uses the owner's Calibrate imitations of it (a smaller boost than its own). Its own examples always win: one of its
  own replaces the owner's for that instrument, and where its own examples recognise a sound, the owner's step aside.
- **Songs (projects):** the song menu in the header: new, switch, rename, delete. Each song keeps its own loops and
  arrangement.

## 8e. After the owner's guest test (built 2026-10-06)

The owner's notes after trying the Studio as a guest, and what changed:
- **"I dont hear much difference from the adjust buttons, make them do more":** every word is now one clearly audible
  step, and works on instruments, drums and plain recordings too (before, brighter, punchier, more resonant and
  buzzier did nothing on an instrument). A word that can't change the layer is greyed out. Ticking it again goes further.
- **Audio** (third mode next to Beat and Line, key A): records anything and keeps it as it is: no notes, no
  instrument. The layer shows its loudness over time, loops with the others, and takes the effect words.
- **Drag with the mouse in the editor:** drag a note to move it (time and pitch), drag its right end to change its
  length, drag on empty space to draw a note; in the beat grid, drag across squares to paint or erase hits. The arrow
  keys still work.
- **"Other instrument…"** at the end of every line's sound list (or O): all 114 instruments by category, with a search
  box. A click plays the layer's notes on that instrument at once; try as many as you like. The ones tried stay in the
  layer's sound list.
- **Calibration was far too strong:** one pick of Tremolo strings made it the top suggestion for every line after,
  and Agogo was always offered. Switching back and forth did not count extra (only the sound a layer ends up on
  teaches), but any instrument with examples was always ranked first, however different the new sound was. Now an
  instrument you picked before is only boosted when the new recording is close to the one you picked it for (and
  picks count half as much as a Calibrate imitation). Such suggestions say "(learned)". A layer you later change
  stops teaching its old instrument.
- **"My impression recordings ... should be the baseline across all accounts"** (2026-10-07): the owner's Calibrate
  imitations now guide every profile's suggestions until that profile has taught its own (see "Learning from picks").
  Suggestions from the owner's calibrations carry no label; only a profile's own say "(learned)".

## 9. Decisions this asks of the owner

1. **Merge Instruments and Replicate into one sound picker on Line layers?** Recommended (§2).
2. **Overdub requires headphones?** Recommended: yes. Without them, the loop is muted while recording.
3. **Song form**: start with one loop (a groovebox), then add sections A/B/C chained with `arrange()`? Recommended:
   one loop first.
4. **The `.portamento()` extension**: ship it in Auralize's own app, stripped or translated on export (§3.4)?
   Recommended: yes.
5. **D11, Electron vs browser-first.** The Studio prototype runs in the browser against the local Python server.
   That's fine for testing, but a shipped app needs the analysis bundled (Python sidecar or ONNX/WASM; see D16 for the
   SOME licence).
