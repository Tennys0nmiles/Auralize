# For the owner: what to do when you're back

> **The live list is now the Lab's Ideas tab** (http://127.0.0.1:8770, "Ideas"). It has my recommendations to approve
> or reject, plus a to-do list we both tick off. This file is the snapshot from 2026-10-06.

## 0. New since you left (2026-10-06, evening)
- [ ] **Studio loops and song:**
      1. Press **N** for a new loop, or **D** to duplicate this one as a variation. Double-click a loop to name it.
      2. The **Song** strip plays the loops in order with repeats. Press **P** to play the whole song.
- [ ] **Adjust with words:**
      - **Lab:** press **J** on a Replicate or Instruments result.
      - **Studio:** use a layer's **Adjust** button.

      Tick "needs less / needs more" (brighter, punchier, more reverb…), then **Refit**. A fitted sound is re-fitted to your
      recording inside those limits, and the result is added as a new option. Tell me if the words do what you expect.
- [ ] **Fitting is about a third faster and now repeatable.** Same take, same result. The measured fits are unchanged.
      Listen to 2–3 new Replicate takes and flag anything that sounds worse.
- [ ] **The Ideas tab:** approve, reject or postpone my 18 suggestions.

The Lab is at **http://127.0.0.1:8770**. If it's down, run `bash apps/lab/restart.sh`; it runs inside a memory cap. Refresh the page first.
Everything you rate or record is saved automatically. You never need to copy anything out.

## 1. Try the new things (~20 min)
- [ ] **The Studio: http://127.0.0.1:8770/studio** (new). It's a first working cut of the actual app (design in
      `docs/INTERFACE.md`). With headphones:
      1. Press **B**, then **R**, and beatbox 2 bars.
      2. Press **L**, then **R**, and hum a bass line over the beat.
      3. Try other sounds with **1/2/3**, and **−** to drop an octave.
      4. Press **F** to fit your own sound (~30–60 s), then **G** for glide.

      Then tell me:
      - What feels wrong or slow?
      - What do you reach for that isn't there?
      - Should Instruments and Replicate merge into this one sound picker?
- [ ] **Portamento** (header, set before recording). There are three modes:
      - **off**: as before.
      - **where I slid**: glides only into notes you slid into, at your speed.
      - **always**: every touching note glides, over the glide ms you set; try 50–150.
      Record a Replicate line with connected notes in each mode. Phrases now glide over bar lines too. Rate as usual.
      In tags/notes, say whether the glide is too slow or fast, and whether it glides where you didn't want it or misses where you did.
- [ ] **Replicate option 3 "legato: follows your pitch line"** appears when slides are detected. It traces your actual
      pitch. Is it what you meant by fluid?
- [ ] **The wet option** (reverb + echo) is now one of the three Replicate options.
- [ ] **Track tab:** on any result press **A** (or "＋ Track") to add the option you last played as a layer. Open Track,
      press Space. Try a beat (Rhythm) + a bass line (Replicate or Instruments) + a lead. Say what's missing.

## 2. Data that helps most (pick any, ~5–15 min each)
- [ ] **Instrument Match takes** in categories you've calibrated (Keys & piano, Mallets & bells, Bass, Guitar):
      record a line imitating one instrument, pick 1/2/3 or 0. Gives real-world accuracy for the calibration matcher.
- [ ] **More calibration:** Brass (2 of 8 done), Strings (3 of 7), Woodwind (3 of 16), Synth lead/pad.
- [ ] **Melody sing-backs** at level 2–3 (press T). Press 1 only if you sang it right.
- [ ] **Rhythm sing-backs** (Rhythm tab, T), about 5 at levels 1–2. Nothing has been recorded there yet.
- [ ] **Fix your sloppy beat takes** with the new beat editor (Rhythm tab; History → open a rhythm take):
      - right-click removes a hit;
      - double-click an empty spot adds one;
      - Shift+click then ←/→ moves a hit.

      The fixed beat becomes that take's answer key, so the rhythm transcriber can be measured on your own beatboxing.
      Clicks that change a drum still teach the classifier, and re-clicking no longer leaves stray examples.
- [ ] **Correct melody notes** in the Lab's note editor (Melody / Instruments, tempo takes: click a note, arrows, Delete,
      double-click to add; L to hear, Enter to save). Fixed notes become exact answer keys for your own lines.

## 3. Decisions waiting on you (details in docs/DECISIONS.md and docs/INTERFACE.md §9)
- **Interface (INTERFACE.md §9)**, each with my recommendation:
  - merge Instruments + Replicate into one sound picker (yes);
  - require headphones for overdub (yes);
  - one loop before song sections (yes);
  - keep `.portamento()` as an Auralize engine extension (yes). strudel.cc doesn't have it, so "Open in strudel.cc"
    currently leaves it out with a comment. The alternatives are exporting glides as many small pitch events, or
    proposing it upstream.
- **D15 text hints:** local models were weak and slow. Give an API key (and a provider) if you want to try an online model.
- **D16 note segmenter:** SOME (transcriber A) has non-commercial weights; it's fine for the Lab, not for a product.
- **D17:** make "teach your drum sounds" part of first use.

## Known limits (no action needed)
- Studio:
  - while "fit my sound" runs (~20–60 s), sound swaps and the loop keep working, but a new recording's analysis waits
    until the fit is done;
  - overdub needs headphones, because the mic would hear the loop.
- Two notes sung half a semitone apart, right on the boundary, can get the same note name. The legato option keeps the difference.
- Instrument matching with no calibration is weak (about 18% family top-1 on public data). With your calibration it's 38%
  instrument / 60% category from a single note, on a same-session estimate.
