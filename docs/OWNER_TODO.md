# For the owner: what to do when you're back

The Lab is at **http://127.0.0.1:8770**. If it's down, run `bash apps/lab/restart.sh`; it runs inside a memory cap. Refresh the page first.
Everything you rate or record is saved automatically. You never need to copy anything out.

## 1. Try the new things (~15 min)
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
- [ ] **Correct melody notes** (see "Note editor" below, if built): fixing notes in the piano roll gives exact answer keys for your own lines.

## 3. Decisions waiting on you (details in docs/DECISIONS.md)
- **D15 text hints:** local models were weak and slow. Give an API key (and a provider) if you want to try an online model.
- **D16 note segmenter:** SOME (transcriber A) has non-commercial weights; it's fine for the Lab, not for a product.
- **D17:** make "teach your drum sounds" part of first use.
- **New: Portamento code** uses an Auralize engine extension (`.portamento()`), which strudel.cc doesn't have. OK for
  Auralize's own app? (Alternatives: export it as many small glide events instead, or propose it upstream.)

## Known limits (no action needed)
- Two notes sung half a semitone apart, right on the boundary, can get the same note name. The legato option keeps the difference.
- Instrument matching with no calibration is weak (about 18% family top-1 on public data). With your calibration it's 38%
  instrument / 60% category from a single note, on a same-session estimate.
