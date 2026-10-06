# How Auralize works (plain-language guide)

_2026-10-05, plain-language guide. **For the current technical details of every part** (engine, synth fitting, units
and instrument matching, transcription, timing, similarity measures, speed-ups), see [TECHNICAL.md](TECHNICAL.md),
2026-10-06. Since this guide was written, the Lab and the Studio (`apps/lab/`) have been built.
The other docs ([RESEARCH](RESEARCH.md), [APPROACH](APPROACH.md), [PROTOTYPE](PROTOTYPE.md), [research/](research/)) have
the evidence and numbers. "Measured" means we ran a test script on your laptop with public recordings._

---

## 1. The big picture

```
 you make a noise ──► Auralize records it (against a click, so it knows the tempo)
                          │
                          ▼
                 analysis: measure the recording
        (when do sounds start? what pitch? how loud over time? how bright/noisy?)
                          │
          ┌───────────────┴────────────────┐
          ▼                                ▼
     REPLICATE                          PERFORM
  "make code that SOUNDS          "work out the NOTES/BEATS you meant,
   like my recording"              play them on a real instrument"
          │                                │
          ▼                                ▼
   s("sawtooth").bandf(700)…        s("bd ~ sd ~, hh*8")  /  note("c4 e4 g4")
          └───────────────┬────────────────┘
                          ▼
            a track in your project = plain Strudel code
```

Everything ends as **Strudel code**, which is just text. You can read it, edit it and paste it into
strudel.cc. Nothing is a black-box audio file, except the "use the recording as a sample" fallback.

Two basic tools come up again and again:

- **A spectrogram** is the recording turned into a grid of numbers: time across, frequency up,
  loudness in each cell. Most "comparing sounds" in this project means comparing spectrograms,
  or numbers computed from them.
- **Rendering** means asking Strudel to play some code *silently and very fast* into memory
  instead of the speakers. We measured ~6 ms to render a 1-second sound, so the computer can try
  hundreds of candidate codes per second and listen to each one.

---

## 2. Replicate: "make code that sounds like this whoosh"

> **Goal revised (DECISIONS L8, 2026-10-05):** the result should sound like the *synth sound
> you were imitating*, not like your voice. The method below is the first spike, which still
> matched the voice's exact spectrum; the next version scores imitation-relevant features
> (pitch movement, loudness shape, brightness, noisiness, attack) and uses synth-only templates.

**The idea:** guess some code, render it, compare it with your recording, improve the guess,
repeat. This is called *analysis-by-synthesis*. It's how Synplant's Genopatch works, and the
research says it's the approach that works on real-world sounds.

### Step by step
1. **Measure the recording (analysis).**
   - **Pitch** (is it a note, and which one?) with a pitch tracker.
   - **Loudness over time**: how fast it starts, how long it lasts, how it fades.
   - **Formants**: the resonant peaks that make "aah" differ from "ooh". They come from a
     standard speech technique (LPC) that fits a smooth curve to the spectrum and reads off its
     peaks.
   - **Noisiness** (breath, "sss") vs **tone** (humming), and **brightness**.
2. **Pick a template.** A template is a fixed *shape* of Strudel code with blanks for the
   numbers. The one we tested has 4 layers:
   ```js
   stack(
     note(46).s("sawtooth").bandf(580).bandq(6).gain(1),    // buzzy tone, filtered to formant 1
     note(46).s("sawtooth").bandf(990).bandq(14).gain(.6),  // … formant 2
     note(46).s("sawtooth").bandf(3000).bandq(28).gain(.3), // … formant 3
     s("white").bandf(1160).bandq(1).gain(.05)              // breath noise
   ).attack(.13).decay(.5).sustain(.9).release(.08)        // loudness shape
   ```
   That's 21 numbers to choose. Step 1 fills them with a first guess.
3. **Search (CMA-ES).** CMA-ES is a well-known "smart trial and error" optimiser:
   - it makes **16 variations** of the current best guess (nudging the 21 numbers);
   - Strudel renders all 16 (in 8 hidden browser pages at once);
   - each render is **scored** against your recording (below);
   - it moves towards the better ones, learns which numbers matter and which move together,
     and repeats. 1,500 tries ≈ 94 rounds.
4. **Score = spectrogram distance.** Both sounds are turned into spectrograms at 5 different
   zoom levels (short windows catch clicks, long windows catch pitch detail). The score is how
   different the two grids are, cell by cell, on a log (decibel-like) scale, with loudness
   normalised first. **Lower is better.** This is a *distance* between spectrogram matrices, not
   a correlation, but it's the same family of idea.
5. **Write the code.** The best-scoring numbers go into the template, rounded so they stay
   readable.

### What we measured (10 real voice sounds: 4 sung notes, 2 hums, 4 beatbox hits)
- It **runs fine on your laptop**: ~35 s for a 1-second sound at 1,500 tries; 73% of the
  improvement comes in the first 250 tries (~6 s). Rendering isn't the slow part; the Python
  scoring is, and it can be made faster.
- The search **always improved** on the first guess (−29% distance on average).
- The **first guess from analysis helps a bit** vs starting at random (better on 9 of 10).
- Pitch stayed within 10–35 cents of the sung note. Good.
- It found sensible things by itself: for the beatbox kick it chose a fast downward pitch
  sweep, which is how synth kicks are made.

### Session 3 update (synth target)
- **Scoring now happens inside the hidden render pages:** no audio goes back to Python, so it's 4–5× faster.
- **The new loss compares what an imitation carries:**
  - pitch movement;
  - loudness shape;
  - brightness changes (relative to the sound's own average);
  - noisiness;
  - attack.
- **The templates are synth-only:**
  - one oscillator layer, with sine, triangle, saw or square tried in turn;
  - a pitch envelope that can rise and fall;
  - a filter with envelope, FM and vibrato;
  - optionally a noise layer, a click and effects (`distort`, `crush`, `room`, `delay`).
- **A cleanup pass** switches off every part that barely changes the score, so the code stays short.
- Listen at `/mnt/data/Auralize/renders/step_b_final/listen.html`. Details: [research/04 §5.7–5.8](research/04-sound-matching.md).

### What doesn't work well yet (session 2 spike)
- **The results are still clearly different from the recordings.** The 4-layer template can't
  express enough. Hums fit worst: a hum is a smooth tone with a nasal colour, and filtered
  sawtooth waves are too buzzy. Several numbers hit the edges of their allowed ranges, which is
  another sign the template is too narrow.
- **The score sometimes disagrees with what sounds closer** (once in 10 in our test, by a
  second measure). Only a listening test can settle "does it sound like my whoosh?".
- **The fix we're planning is a richer template, not a smarter search:**
  - let each layer choose its wave (sine / triangle / saw / square);
  - add a short "click/consonant" layer for attacks;
  - split long sounds into 2–4 time segments for glides like "weee-ooo".
- If that still isn't good enough, the fallbacks are: your recording as a sample with Strudel
  filters fitted on top, or the closest preset plus tweaks (DECISIONS D14).

---

## 3. Perform, drums: "beatbox a beat, get a drum pattern"

### Step by step
1. **Find each hit (onset detection).** Look for sudden jumps in energy, weighted towards high
   frequencies because consonants like "t", "k" and "ts" are bright. Measured: finds ~95% of
   hits within 50 ms on the public amateur beatbox dataset (AVP).
2. **Describe each hit with ~60 numbers ("features")**:
   - **MFCCs**: a compact summary of the spectrum's shape, the standard "timbre fingerprint" in
     speech and music analysis;
   - brightness, noisiness, low-vs-high energy, attack and decay times.
3. **Decide which drum it is by comparing with YOUR examples (k-nearest-neighbours).** Before
   recording, you make each of your sounds ~5 times ("this is my kick", "this is my snare"…).
   Each new hit is labelled like the most similar of your examples (smallest distance between
   their 60 numbers).
   - **Why per-user:** people make very different noises for "kick".
   - Measured on 28 amateurs: **~80% correct with your 5 examples vs ~60% with no examples**
     (4 classes, including the hard closed-vs-open hi-hat split).
   - Every correction you make becomes another example, so it improves as you use it.
4. **Snap to the beat grid.** Because you recorded against a click, each hit is moved to the
   nearest 16th note, or triplet if that fits the beat better.
5. **Write the code:** `s("bd ~ sd ~, hh*8")`, plus loudness per hit. The drum *kit* (808,
   909, acoustic…) is suggested by comparing your hits with each kit's samples.

### What doesn't work well
- **Closed vs open hi-hat** and **"k" vs "t"** get confused most.
- **Very fast rolls**, hits under a hum, breath noise detected as a kick, and laptop mics that
  squash loudness.
- **Neural shortcuts don't help here:**
  - An off-the-shelf model that transcribes *real* drums **fails completely** on beatboxing
    (measured).
  - Big general "sound fingerprint" networks were *worse* than the simple 60 numbers
    (measured).
  - Two US patents cover certain neural approaches to beatbox classification and
    transcription. The simple design above avoids their claim elements (not legal advice;
    DECISIONS D12).

---

## 4. Perform, melody: "hum a tune, get the notes"

1. **Pitch every 16 ms** with a standard pitch tracker (pYIN). SwiftF0, a tiny neural tracker, was tried in session 3;
   it's just as good at the note level here.
2. **Cut the sound into notes.** Two ways are built:
   - **A, the default in the Lab:** SOME, a small neural network trained on singing, decides where each note starts and ends.
   - **B:** our own rules. A new note starts where loudness dips and rises again (a new "da") or where the pitch moves
     to a new level. Scoops into a note and blips at its edges are merged away.
3. **Clean up the pitch:**
   - take each note's pitch from the middle of the note;
   - remove your overall sharp/flat offset;
   - find the key and round each note to the nearer of its two neighbouring semitones, preferring scale notes.
4. **Snap to the beat grid:** a small search that prefers on-beat positions and steady spacing, and absorbs a constant
   lag (e.g. Bluetooth latency).
5. **Write the code:** `note("<[a4@4 a4@4 a4@2 a#4 c5@2 d5@3] [...]>")`, one cycle per bar.

**How well it works (measured in session 3 on recordings it was not tuned on):**
- **Humming "da-da" to a beat** (150 HumTrans clips): 86% of notes start on the exact right 16th. 71% are right in both
  timing and pitch, and the note sequence is 73% right. Before session 3: 85% / 66% / 66%.
- **Singing with words** (Molina's 38 recordings): note starts within 50 ms 89% of the time with A, vs 55% with our
  own rules. The best older published systems manage 66%.
- **Remaining errors:**
  - one-semitone slips where the singer was between notes;
  - repeated notes on the same pitch sometimes merged or split;
  - octave mistakes on very low hums.
- **SOME's caveat:** its trained weights are non-commercial, fine for testing but not for a released product (DECISIONS
  D16).

---

## 5. Choosing the instrument: "it sounded like a trumpet"

**Session 3 result: built and tested; it's weak on its own.**
- **Built:** 122 General MIDI presets render offline, and three matchers rank them:
  - "sound unit" features;
  - neural fingerprints;
  - cue rules.
- **Tested** on 483 public imitations of 24 acoustic instruments (VocalSketch):
  - the right instrument *family* comes first 18% of the time (chance: 6%) and is in the top 3 38% of the time;
  - hearing the instrument before imitating it barely helps.
- **So:** a voice imitating a clarinet carries few clarinet cues. Auralize will lead with your own picks (3 options,
  learned preferences) and optional text hints ("trumpet", "warm pad"), using the sound match only as a weak extra
  signal.

The original plan, and an answer to "is it turning audio into matrices and correlating?":

- **Not raw correlation.** Correlating your hum's waveform or spectrogram with a trumpet
  recording barely works: the pitches, timing and the voice itself differ too much.
- **Plan, part 1, rules from cues you actually control:**
  - how high or low you sing (bass vs lead);
  - how notes start (plucky vs smooth);
  - vibrato;
  - what *kind* of noise you make (lip buzz "brrr" → brass, whistle → flute, hum → pad or organ,
    "da da" → piano or plucked).
- **Plan, part 2, render and compare fingerprints:**
  - play *your* transcribed notes on each candidate instrument (render ~100 presets: about a
    second);
  - turn each render and your recording into an **embedding**, a list of ~500–1,000 numbers
    from a neural network trained on millions of everyday sounds (EfficientAT; ~1 ms per
    clip);
  - rank by **similarity between those lists**, which is correlation-like (cosine similarity),
    but on "fingerprints" rather than raw audio.
- **Show the top 3, you pick, and it learns your choices.**
- **Why it isn't automatic:**
  - Research on "find the sound someone imitated" gets the right answer first only roughly
    20–60% of the time.
  - In our beatbox test these fingerprints did worse than simple features.
  - So the plan treats it as a suggestion list, not an answer.

---

## 5b. Optional text hints ("techno synth", "heavy bass, low bit depth, crunchy")

You can type a short description with a take. **By default the box is empty and nothing
changes.** If you fill it in:
- a language model always reads the text; there's no fixed word list, so any phrasing works.
  By default it's a small model that runs on your laptop (one-time ~1–2.5 GB download, no
  API key); you can point it at your own AI provider instead. It's given Strudel's full list
  of controls and your sound libraries, and turns your words into checked rules like
  "role = bass, low register, add bit-crushing and distortion, only synth presets";
- a separate text–audio model (CLAP) also scores candidates directly against your words,
  as a final check on the overall impression. Descriptive words still map to concrete settings:
  "airy" (light, spacious, ethereal) → big reverb (`room`, large `size`), soft delay, slow attack
  and long release, soft or gently detuned waves, a quiet high-passed noise "breeze", little low
  end and no distortion;
- those rules **narrow** what the audio analysis considers: which templates Replicate tries,
  which effects it may add (Strudel has `crush`, `coarse` and `distort` for "crunchy"), which
  preset families and drum kits are candidates;
- **the audio still decides the details**: timing, notes and the final numbers come from
  measuring your recording, never from the text.

Details: [APPROACH.md §5](APPROACH.md).

## 6. The engine underneath (why "desktop app" and "Chromium" keep coming up)

- Strudel plays sound through the browser's audio engine (Web Audio).
- Replicate fits sounds by rendering them, so **the engine used for the search must be the
  exact engine used for playback**. Otherwise a fitted patch sounds different when you press
  play. We measured a real difference between two engines.
- An Electron desktop app bundles one fixed Chromium, so they always match.
- A webpage would also work, but only guaranteed in Chromium browsers; see
  [DECISIONS](DECISIONS.md) D11.
- **We found and fixed two engine quirks:**
  1. **Renders weren't perfectly repeatable.** Strudel's cleanup of finished notes runs at
     slightly random moments during fast rendering, which cut off the ringing of `vowel`
     filters at different points.
  2. **Memory grew with every render.** Solved by restarting each hidden page every 100
     renders.
- Your laptop is **not a bottleneck** for using the app: each step takes seconds. Runpod is
  only for training models later.

---

## 7. What works, what doesn't (scorecard)

| Part | Status | Confidence |
|---|---|---|
| Rendering Strudel fast and repeatably for search | built (prototype scripts), measured | high |
| Finding beatbox hits | measured: ~95% | high |
| Classifying beatbox hits (kick/snare/hat) | measured end-to-end on real voices (session 3): ~60% untaught on people's own sounds, **~84% after teaching 5 of each** | medium-high; the Lab's Rhythm tab asks you to teach first |
| Pitch of hummed/sung notes | measured: ~98% of frames | high |
| Cutting pitch into notes | measured (session 3, held-out hums at a tempo): 86% exact 16th, 71% right step and pitch; sung words: 89% of note starts (SOME) | medium-high; the shipped version needs a licence-clean segmenter (D16) |
| Snapping to the beat | simulated: ~99% straight, ~80–90% fast triplets | medium-high |
| Replicate speed | measured (session 3): scoring moved into the render pages, 4–5× faster; with the old loss a first draft ~1 s and a refined fit ~5–8 s on 4 laptop pages. With the new synth-target loss: ~10 s per sound on a 32-core pod, ~20 s on the laptop | medium: Step B still needs the speed-ups listed in research/04 §5.8 |
| Replicate fidelity (synth target, L8) | measured on 10 sounds (session 3): loss falls ~2× from round 1 to the final patch; code is simplified automatically; results vary a lot between runs, so restarts help more than a longer search | **low–medium**; waiting on your listening test (`/mnt/data/Auralize/renders/step_b_final/listen.html`) |
| Instrument suggestions from the voice alone | measured on 483 VocalSketch imitations: right instrument family first 18% of the time (chance 6%), in the top 3 38% | **low**: use your picks and text hints first; sound matching is a weak extra |
| Replicate background noise ("static") | measured with a noise audit: lines_v2 had sound at −17 dB in gaps and 3.7× the take's hiss; cause found and fixed (noise-only patches on pitched lines) | re-measured on lines_v3 (HANDOFF) |

---

## 8. Choices waiting on you

| # | Question | Options | My recommendation | What it changes |
|---|---|---|---|---|
| — | **Record your test set** | ~45–60 min, protocol in [PROTOTYPE.md §4](PROTOTYPE.md) | do it before the prototype | every success/fail judgement uses it |
| D11 | **Desktop (Electron) vs lighter desktop (Tauri) vs webpage** | Electron: same sound everywhere, ~100 MB download. Tauri: ~10 MB but each OS has a different audio engine. Web: no install, Chromium-only guarantee | Electron, with the core kept browser-compatible | packaging only; the research and plan don't change |
| D12 | **Patents** | — | low risk: the drum design uses no neural network, so it avoids both patents' specific claims; optional attorney check before a *commercial* release | nothing for now |
| D13 | **Report the engine bug to Strudel's maintainers** | yes / no | yes, a short human-written report with the tiny reproduction | public post under your name |
| D14 | **How close must Replicate sound?** | decided by a listening test in the prototype | let the test decide; fallbacks are "sample + Strudel effects" or "custom synth" | whether Replicate stays pure code |
| D7/D8 | How mic results are inserted; where projects live | auto-insert with undo; local folders | as listed | later UI work |

---

## 9. Where to read more

| If you want… | Read |
|---|---|
| The plan and how we'll judge it | [PROTOTYPE.md](PROTOTYPE.md) |
| All options per mode with pros/cons | [APPROACH.md](APPROACH.md) |
| What exists already, licences, datasets, measured numbers, patents | [RESEARCH.md](RESEARCH.md) |
| How the app is put together | [ARCHITECTURE.md](ARCHITECTURE.md) |
| Decisions made and open | [DECISIONS.md](DECISIONS.md) |
| Deep dives | [research/01](research/01-vocal-percussion.md) beatbox · [02](research/02-melody-transcription.md) melody · [03](research/03-instrument-choice-presets.md) instrument choice + sound libraries · [04](research/04-sound-matching.md) Replicate · [05](research/05-strudel-audit.md) Strudel engine · [06](research/06-prior-art-products-oss.md) existing products · [07](research/07-embeddings.md) audio fingerprints · [08](research/08-verification.md) patents and licences |

### Glossary
- **Onset:** the moment a sound starts.
- **f0 / pitch tracker:** the fundamental frequency (the note's pitch), measured every few
  milliseconds.
- **MFCC:** ~13 numbers summarising a spectrum's overall shape (timbre).
- **Embedding:** a list of numbers a neural network produces to summarise a sound; similar
  sounds give similar lists.
- **k-NN:** label something like its most similar known examples.
- **CMA-ES:** an optimiser that improves a guess by trying many variations and learning
  which directions help.
- **Template / patch:** a code shape with numeric blanks / that code with the numbers filled
  in.
- **Cents:** 1/100 of a semitone.
