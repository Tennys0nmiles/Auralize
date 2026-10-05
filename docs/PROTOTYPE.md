# Recommended direction and first prototype

_2026-10-05. Based on [RESEARCH.md](RESEARCH.md) and [APPROACH.md](APPROACH.md)._

## 1. Recommendation in one paragraph

Build both modes on **one engine: Strudel's superdough running in Chromium**, used both to play the project and, headless, to score candidates during search. Electron gives exactly that on every OS. **Replicate** is analysis-by-synthesis: DSP analysis proposes a small Strudel patch from a few templates, CMA-ES refines it against the real renderer, and a simplification pass keeps the code readable. Effort goes first into **richer templates**, which the spike showed are the limit, rather than smarter search. **Perform** is a classic, mostly-DSP transcription pipeline that uses the known tempo heavily: DSP onsets, per-user k-NN drums, SwiftF0/pYIN plus an HMM for melody, and a grid DP for rhythm. Instrument choice is a ranked suggestion list. Every user correction is a training example. LLMs are optional. Neural models are small ONNX files with permissive licences. Anything trained on non-commercial data stays in evaluation.

## 2. What the prototype must prove (and how fast)

The riskiest assumption is that **Replicate can sound "like my sound" with compact Strudel code** on a laptop. Perform-drums is the second risk, with lower technical risk but patent constraints. Melody transcription is the best understood. So the prototype is three command-line tools on the owner's own recordings, plus a listening page. No UI.

| # | Tool | Input → output | Builds on (already on the SSD) |
|---|---|---|---|
| P1 | `replicate` | take.wav → `patch.strudel` + `fit.wav` + loss report | `render-poc/` (deterministic, chunked, recycled renderer; `render-server.mjs`), `cmaes_vocal.py` |
| P2 | `drums` | take.wav + tempo + calibration takes → `s("…")` pattern + render | `prev-scratchpad/exp/` (AVP onsets/features/classifier scripts) |
| P3 | `melody` | take.wav + tempo (+ key) → `note("…")` pattern + render | `f0bench/`, `notes-bench/`, `forkD-sim/` |
| P4 | listening page | pairs/MUSHRA over takes and fits | webMUSHRA or BeaqleJS (static) |

Copies of the spike scripts are in this repo under [`spikes/`](../spikes/).

### P1 Replicate: steps
1. Port the template to a **patch IR** with these extensions over the spike:
   - oscillator type per layer as a discrete choice (`sine`/`triangle`/`sawtooth`/`square`, plus `noise` mix);
   - a **transient layer** (short band-passed noise burst);
   - 1–4 **time segments** (attack/body/release, or glide segments);
   - pitch held from analysis (±30 cents at most).
2. Outer loop over at most ~8 structures chosen from analysis features; CMA-ES inside, budget 500–2,000 renders.
3. Loss: multi-resolution STFT + f0 cents + loudness envelope; EfficientAT re-rank of the top 20.
4. Move the loss into the page (JS FFT) to remove the Python bottleneck. Target: **≤ 10 s for 1,000 renders** of a 1 s sound.
5. Simplification pass, then emit code; save the fit WAV for listening.

### P2 Drums: steps
HFC + log-RMS onsets → latency correction → hand-crafted MFCC/spectral/envelope features → k-NN on the user's 5-shot calibration (AVP baseline: 0.80 accuracy over 4 classes incl. open vs closed hat) → grid DP → `s()` pattern with velocity; kit suggestion by embedding similarity to Strudel banks. Report onset F, class F and exact-slot accuracy against hand labels.

### P3 Melody: steps
SwiftF0 (fallback pYIN) → HMM notes + energy onsets → tuning/key → grid DP → `note()` per bar. Report COnP and exact-slot accuracy against hand labels.

## 3. Success and kill criteria

Measured on the owner's test set (§4), on the laptop, CPU only.

| Tool | Success (go) | Kill / pivot trigger | Pivot |
|---|---|---|---|
| **P1 Replicate** | In a blind MUSHRA-style test (≥ 5 listeners), the fit's **median score ≥ 60** for at least half the sounds and **clearly above the 1-layer anchor**; the owner rates ≥ 50% "recognisably my sound"; **≤ 30 s** per 1 s sound | Median **< 40** for the richer template after two template iterations, or > 2 min per sound | (a) "Replicate-lite": the take as a sample, with Strudel filters/envelopes/effects fitted on top; (b) retrieval of the nearest preset + parameter tweak; (c) a custom Auralize voice (R7), accepting less portable code |
| **P2 Drums** | After 5-shot calibration, **≥ 90%** of hits get the right class *and* the right 16th slot at 90 BPM (the roadmap's M5 criterion) with the user's own distinct sounds (AVP's harder 4-class baseline is 0.80 class accuracy, so this is a stretch goal that tests whether the user's own, consistent sounds do better); zero-shot ≥ 60% | < 80% after 5-shot calibration | More calibration shots; richer features; ask for distinct sounds per class |
| **P3 Melody** | **≥ 85%** of notes on the right pitch and slot for simple hummed phrases at 90 BPM; ≤ 1 correction per bar on average | < 70% | Stronger segmenter (basic-pitch onsets, small trained model); stricter key snapping; more calibration |
| Engine | Search renders match playback (same Chromium engine, seeded, `ended` fix) | Audible mismatch between search renders and live playback | Upstream fix, or render the final playback offline |

## 4. Recording protocol for the owner's test set

**Equipment and settings.** Record on the laptop's built-in mic *and* on the headset you'll actually use: two passes of everything if possible. Normal room, no treatment. Turn off OS-level noise suppression and "voice isolation"; Auralize will turn off the browser's processing itself. Use headphones for the click. 48 kHz WAV.

**Before each session:** one 10 s recording of room silence (noise floor) and one "say *ta* on the clicks" take (8 clicks at 90 BPM) for latency calibration.

**A. Replicate set (~30 sounds, each 0.5–3 s, 2 takes each):**
- *Tonal:* sustained "aah", "ooh", "eee" at a comfortable pitch; a hum "mmm"; a whistle; a lip buzz "brrr"; a sung glide up and down; a "wah".
- *Noisy:* "whoosh", "shhh", "ssss", "fff", a breathy "haa", wind.
- *Percussive:* tongue click, lip pop, "tk", "pff", "chk", finger snap (non-vocal control).
- *Effects:* laser "pew", "zap", siren "weee-ooo", "boing", "wub wub", growl/robot voice.
- Name files `replicate_<sound>_<take>_<mic>.wav`.

**B. Drums set (beatbox):**
- Calibration: each sound you use (kick, snare, closed hat, open hat, optional clap/rim) **5 times** separately.
- Grooves: 4 patterns × 2 tempos (80 and 110 BPM) × 8 bars, against the click with a 1-bar count-in. Include one groove with 16th hats and one with an open hat.
- Write down the intended pattern for each groove in the filename or a text file (e.g. `bd ~ sd ~, hh*8`), so ground truth is cheap to make.

**C. Melody set (hum, sing "da", whistle):**
- 6 short phrases (2–4 bars) you know well, at 90 BPM against the click: two hummed, two sung on "da", one whistled, one sung with words. Include repeated notes, a leap of an octave or more, and one phrase with triplets.
- Write each phrase's intended notes (any notation) in a text file.

**D. Instrument-choice set:** 8 hummed or sung phrases, each imitating a named instrument (trumpet, violin, flute, bass guitar, organ, synth lead, choir, electric piano). The instrument name is the label.

Put everything in `/mnt/data/Auralize/datasets/owner/` (not in git). Roughly 45–60 minutes of recording.

## 5. Order of work and rough effort
1. P1 template extensions + in-page loss (largest risk first): ~3–5 days.
2. P2 drums on AVP and the owner's set: ~2 days.
3. P3 melody: ~2–3 days.
4. Listening page and one round of tests: ~1 day.

Runpod is not needed for this prototype. It becomes useful later for training an amortised initialiser for Replicate or a clean-data note segmenter. Each pod will be proposed with its purpose, GPU, runtime and cost first.
