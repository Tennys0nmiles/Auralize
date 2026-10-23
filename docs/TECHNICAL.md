# Auralize: technical reference

_2026-10-06 (updated the same day: speed-ups, adjust words, loops and song). How each part works, at the level of methods. For the plain-language version, see [HOW_IT_WORKS.md](HOW_IT_WORKS.md);
for measured results, see [HANDOFF.md](HANDOFF.md), [DECISIONS.md](DECISIONS.md) and [research/](research/)._

Code locations: the engine and analysis library are in `spikes/render-poc/` (it runs as `data/ext/render-poc/`: on the owner's
laptop a copy on the SSD, `/mnt/data/Auralize/ext/render-poc/`; on a new machine a link to the repo's, SETUP.md), and the Lab
and Studio in `apps/lab/`. Data and tools live in `data/` (`apps/lab/home.py`).

---

## 0. Overview

```
mic take ──► window + latency ──► analysis (pitch, loudness, spectra, onsets)
                                     │
        ┌────────────────────────────┼─────────────────────────────┐
        ▼                            ▼                             ▼
   Melody / Line                  Beatbox                       Replicate
   notes on a 16th grid           hits → kick/snare/hat         synth patch fitted by
   + instrument matching          on a 16th grid                analysis-by-synthesis
        └────────────────────────────┼─────────────────────────────┘
                                     ▼
                     Strudel code (one bar per cycle) ──► offline engine ──► audio
```

| Area | Main code |
|---|---|
| Engine, in-page scoring | `src/render-core.mjs`, `src/score.mjs`, `src/seed.mjs`, `src/porta.mjs`, `browser-renderer.mjs`, `score-server.mjs`, `fastfit.py` |
| Replicate | `synthtpl.py`, `step_b.py`, `replicate_lines.py` (fit_excerpt, line_code, clean-ups), `harm.py`, `calib.py` |
| Melody | `replicate_lines.py` (line_events, spell, mark_slides/trills), `some_worker.py`, `rquant.py`, `apps/lab/analysis.py` |
| Beatbox | `apps/lab/analysis.py` (rhythm), `apps/lab/drums.py` |
| Instruments | `units.py`, `match.py`, `apps/lab/instruments.py`, `apps/lab/server.py` (run_instrument) |
| Lab / Studio | `apps/lab/server.py`, `index.html`, `studio.html`, `showcase/` |

---

## 1. The engine: Strudel rendered offline

The same engine both plays the music and scores candidates during a search. A fitted patch therefore sounds the
same when it's played back.

**Build** (`build.mjs`):
- esbuild bundles Strudel from a pinned local clone into one browser bundle.
- AudioWorklets are bundled separately, with a seeding banner, and inlined as data URLs.
- Auralize's own extensions (portamento) are compiled in.

**Code → audio** (`render-core.mjs`):
1. Evaluate the code with Strudel's transpiler in a REPL whose scheduler never runs. This gives a Pattern and its cps.
2. Query the pattern over the requested cycles (`queryArc`) and keep the haps that have onsets, sorted by time.
3. Create a fresh `OfflineAudioContext` and pass each hap to superdough at its onset time.
4. Call `startRendering()` and read back the float samples.
- Long patterns render in chunks of cycles with tails, overlap-added. Cost stays linear instead of quadratic.

**Determinism:**
- **The bug:** superdough frees voices in `ended` callbacks. In offline rendering these fire at random wall-clock
  moments, which cut ringing filters at different points on each run.
- **The fix:** those listeners are suppressed, so every voice rings out in full.
- `Math.random` is reseeded per render (mulberry32). Noise buffers are generated once from a fixed seed.
- Renders wait until the reverb impulse responses have been generated.

**Assets and memory:**
- **Sample packs and soundfonts:** loaded from disk by intercepting requests to a fake `localhost` origin. That origin
  also gives the page the secure context that AudioWorklets require.
- **Memory:**
  - Ordinary render garbage is only collected lazily, so a page runs a forced GC every 40 renders, and right after
    batches with reverb, echo or worklets. Pages stay flat at about 200 MB.
  - Worklet contexts (distort, crush, …) and reverb/echo contexts are only freed by a page reload. A page reloads
    after 48 such renders, or after 1000 renders as a safety net. Reloads are staggered across pages.
  - Score targets are kept per page (the 6 most recent) and restored lazily when next used after a reload.

**Render servers** (`fastfit.ScoreServer`):
- One headless Chromium with K pages, driven over a JSON-lines pipe.
- Jobs: render, set a target, score a batch, compute features.
- Calls are serialised per server by a lock, so threads can share one.
- The Lab runs two servers: a 24 kHz scoring server (search) and a 48 kHz render server (playback).

**Portamento** (`src/porta.mjs`, Auralize-only):
1. `.portamento(glide, bars)` groups notes that touch into one event per legato phrase.
   - "Touching" means the next note starts before the previous one stops sounding, with `clip` taken into account.
   - Phrases may cross bar lines, but only inside fixed blocks of `bars` cycles. Every scheduler slice therefore sees
     the same phrases.
2. The phrase carries its pitch path. An optional `.glide()` pattern gives each note its own glide time; 0 means
   re-attack.
3. The basic waves are re-registered with an exact copy of superdough's synth voice. For phrase events, that voice
   ramps the carrier and FM-modulator frequencies exponentially along the path, and scales FM depth along with them
   so the timbre stays the same.
4. The first note keeps its pitch envelope. Later notes don't retrigger it, as on a mono synth in legato mode.

---

## 2. Signal representations

**Fourier analysis:**
- **STFT:**
  - Hann window, hop of a quarter window.
  - Magnitude spectra at several window sizes (multi-resolution): short windows resolve attacks, long ones resolve
    pitch and partials.
  - In the page it's a hand-written radix-2 real FFT (complex half-size FFT plus split step), cached per size. In
    Python it's numpy/librosa.
- **Log-mel spectrogram:** STFT power pooled into mel-spaced bands, in dB. Used for beatbox onsets.
- **MFCC:** the DCT of the log-mel energies. It summarises spectral shape (timbre), and is used for drum features and
  voice-to-voice instrument matching.
- **FFTs of slow signals:**
  - of the loudness envelope, to find flutter ("krrr", 12–45 Hz);
  - of the detrended pitch track, to find vibrato.

**Per-frame descriptors:**
- **Loudness envelope:** short RMS frames in dB relative to the peak.
- **Brightness:** spectral centroid (log-frequency), plus "alpha", the share of energy in the upper-mid band.
- **Noisiness:** spectral flatness (log). Also roll-off, bandwidth and zero-crossing rate for drums.
- **Attack:** rise time to near the local peak, at each onset.

**Pitch:**
- **YIN:** the difference function, computed from an FFT autocorrelation, with a threshold dip, an octave fix and
  median smoothing. Fast; used inside scoring and analysis.
- **pYIN** (melody):
  - YIN under many thresholds gives candidate pitches with probabilities;
  - an HMM with Viterbi decoding picks a smooth voiced/unvoiced pitch path;
  - the ceiling is raised automatically when a take is mostly whistle-high.
- **Octave fix:** folds short runs that jump an octave away from their neighbours.

**Other analyses:**
- **LPC formants:** autocorrelation, then a Toeplitz (Levinson-type) solve, then the roots of the polynomial give the
  peaks. Used only to seed the first-generation template.
- **Harmonic-to-noise ratio** (`harm.py`):
  1. Comb-search the sounding f0 near the note.
  2. Sum the energy near its harmonics.
  3. Compare it with the rest of the band.

---

## 3. Scoring: how a candidate is compared with the target

All scoring runs inside the render page; only numbers go back to Python. The target's spectra and features are computed
once per page and cached.

**Spectral loss** (`mss`):
1. RMS-normalise both signals.
2. At each STFT resolution, compute:
   - spectral convergence (the norm of the magnitude difference relative to the target);
   - L1 distance between the log magnitudes.
3. Add the two and average over the resolutions.
- **Residual vector** (for Levenberg–Marquardt): per resolution, the differences in log band power over mel-spaced bands.

**Feature loss** (`feat`; the synth-target loss, decision L8). It compares what a vocal imitation actually carries,
not the voice's exact spectrum. Terms:
- loudness envelope (dB difference);
- relative brightness movement: each sound's own mean is removed, and frames are power-weighted;
- absolute brightness, within a dead zone, measured relative to f0 on pitched frames;
- noisiness (flatness difference);
- pitch (semitone error, clipped at an octave), and voicing mismatch;
- attack time (log ratio).

The terms are weighted and summed. Masks come from the target only, so the residual layout stays fixed.

**Voice profile** (optional, `calib.py` → `profile.json`):
- The user's calibration takes measure:
  - brightness from "ooh" to "eee";
  - flatness from "mmm" to "hhh";
  - range, attack style and timing offset.
- The scorer maps the take's brightness and noisiness onto that personal scale, so "my brightest" means bright, not just
  "brighter than average".

**Final options** are rendered at 48 kHz and decimated to the scoring rate before scoring.

---

## 4. Replicate: fitting a synth patch to an imitation

**4.1 Transcribe the take** (§5). This gives notes (a pitched line) or hits (percussive).

**4.2 Seed from analysis** (`synthtpl.plan`, `fit_excerpt`):
- **Pitch:** YIN gives the base note and a 3-point pitch contour (start / extreme / end). Small bends count as flat.
- **Vibrato:** rate and depth from an FFT peak of the detrended pitch.
- **Amplitude envelope:** attack (time to the peak), decay and sustain level, measured per note in the excerpt.
- **Brightness:** the filter cutoff is a multiple of the spectral centroid. The noise band is placed around the
  centroid.
- **Click:** on if the attack is very short.

**4.3 Template family** (`synthtpl.Structure`):
- **Layers:**
  - one oscillator (sine / triangle / sawtooth / square) with ADSR, pitch envelope, vibrato, a low-pass filter with
    envelope and resonance, FM, and oscillator noise;
  - optionally a noise layer with its own filters and ADSR;
  - a click;
  - effects (distort, crush, room, delay);
  - a second segment for two-part glides.
- **Encoding:** every parameter maps to [0, 1] on a linear or log scale with bounds. The optimiser works in this unit
  box.
- **Line mode** (whole melodic lines):
  - the sustained pitch sits on the note, so the pitch envelope only shapes the attack;
  - the FM ratio snaps to whole-number harmonic ratios.
- **Structures tried:**
  - pitched lines: three waves chosen by how bright the voice is, with no noise-only patches;
  - hits: white/pink noise plus sine/triangle, with a click.

**4.4 Excerpt.** Fit a short, representative stretch instead of the whole take, which is much cheaper:
1. Start at the note whose length is closest to the median length.
2. Add the following notes up to a short limit, plus a tail.
3. Breath-clean it (§4.7) and score it at 24 kHz.

**4.5 Search schedule** (`fit_excerpt`, `step_b`):
1. **R1, CMA-ES per structure:**
   - (μ/μ_w, λ) CMA-ES with weighted recombination, cumulative step-size adaptation and rank-1 + rank-μ covariance
     updates;
   - starts from the seed;
   - out-of-box parameters are penalised.
2. **Keep the two best structures.** A first draft exists at this point.
3. **R2, lockstep CMA-ES:**
   - the surviving searches run in lockstep;
   - all their populations are batched into one scoring call, so every page stays busy.
4. **Pick three different options** (§4.6).
5. **R3, Levenberg–Marquardt polish** (LMA) on the residual vector:
   - forward-difference Jacobian;
   - several damping values tried in parallel, a step accepted only if the true loss improves;
   - stops after repeated failures;
   - option 1 is polished at 48 kHz, the others at 24 kHz.

**4.6 Three different options:**
1. Describe each patch coarsely: wave, brightness, grit, noise, attack, tonal or not.
2. **Farthest-point selection:** keep the best patch, then repeatedly add the patch most unlike those already chosen,
   among patches that score close to the best.
3. If the options are still too alike, derive variants of the best and give each a short search:
   - another wave family;
   - darker;
   - brighter;
   - effects toggled.
4. **Wet option:** if no option has effects, an effects version of the best (reverb and echo audible, distortion and
   crush off) replaces option 2.

**4.7 Clean-up passes:**
- **Simplify:**
  - switch off parts greedily (effects, noise, click, vibrato, FM, envelopes, …) while the loss stays near the best;
  - noise is tried first;
  - a clear pitch bend or a detected vibrato is protected.
- **Pitched-line limits:** no noise layer, near-zero oscillator noise, and a filter floor above the lowest note.
- **`clean_breath`** (target side): quiet unvoiced stretches away from singing are attenuated before scoring, so breath
  isn't fitted.
- **`tame_noise`:** render with and without any sustained noise bed, and scale the bed down until it's far below the
  sound.
- **`harmonic_clean`:**
  1. Try removing the pitch envelope, FM and noise beds, in every combination.
  2. Measure harmonic-to-noise ratio at the sounding notes.
  3. Keep the most harmonic version whose loss stays close to the original.

**4.8 From fitted excerpt to whole-line code** (`line_code`):
1. Generate the patch's code at a placeholder pitch.
2. Replace the note with the line's bar patterns (§5.8). Notes held over a bar line get `.clip`.
3. Drop the fitted detune, which only absorbed the singer's tuning offset, so the line plays in tune.
4. **Mono releases:** each note's release ends when the next note starts. Tails ring only into rests.
5. Render every option at 48 kHz on the whole line and score it against the whole line. Sort by loss, with the
   articulated option kept last.

**4.9 Articulation** (option 3 when detected, or the portamento switch):
- **Legato that follows your voice** (`voice_contour`, `contour_code`):
  1. Take the de-tuned pitch line on a fine grid.
  2. Split each voiced phrase into straight segments (Douglas–Peucker).
  3. Play each segment as one gliding event, with the voice's loudness as gain and short crossfades.
- **Slides:** each slid note glides in from the previous note's pitch, via a pitch envelope.
- **Flutter:** a square tremolo, switched on only for the fluttered notes, at their rate.
- **Portamento** (§1): `.portamento(g, bars)`.
  - "Where I slid" adds per-note `.glide()` values: the slide's own speed on slid notes, 0 (re-attack) elsewhere.

---

## 5. Melody transcription

**5.1 Window:**
- With a tempo: cut from the end of the count-in plus the latency, to the end of the last bar. Times are relative to
  bar 1.
- Free timing: start at the first loud frame.

**5.2 Pitch:**
1. Resample to 16 kHz.
2. Run pYIN with the adaptive ceiling, then the octave fix.
3. Measure the voiced fraction over loud frames. Above a threshold the take is "notes", otherwise "hits".

**5.3 Segmentation A, the default** (SOME + rules):
1. **SOME** (Singing-Oriented MIDI Extractor, a neural note segmenter) runs as a persistent worker process. A little
   silence is padded in front.
2. **Rescue:** loud, voiced stretches SOME left uncovered become notes.
3. **Scoop merge:** a short piece is absorbed into the next note when:
   - it is close in time and pitch to that note;
   - there is no loudness dip between them.
4. **Dip split / merge:** touching notes on the same pitch merge, unless the loudness dips between them (a re-articulated "da").
5. **Minimum length:** very short same-pitch neighbours merge.

**5.4 Segmentation B** (onset-first, our own rules):
1. Find note starts from:
   - loudness rises over a recent minimum;
   - pitch-plateau changes;
   - voicing gaps.
2. Merge starts that are very close together.
3. End each note where its loudness falls well below its peak.
4. Send short scoops forward or back.
5. Merge same-pitch notes that have no dip between them, and fold blips into their neighbours.

**5.4b Segmentation C: Auralize's own note model** (D16, `render-poc/noteseg.py`; training in `spikes/noteseg`).
SOME's weights are research-only, so a product needs its own. A small network predicts, for every 10 ms frame,
whether a note is sounding, starting or ending; decoding turns that into note boundaries, and the pitch still comes
from our own f0 track (as with SOME).
1. **Input:** a log-CQT of 16 kHz audio: 168 bins, 24 per octave from 46 Hz (F#1) up to ~5.9 kHz, normalised per clip.
2. **Network:** three pairs of 3×3 convolutions with batch-norm, each followed by halving the frequency axis, then a
   linear projection, a bidirectional GRU and three outputs per frame (active, onset, offset). About 0.7 M weights,
   run with onnxruntime on the CPU.
3. **Training data (licence-clean):**
   - **synthetic hums and sung lines** with exact labels (`synth.py`): random melodies on a 16th grid; hum "mmm",
     "da-da", sung vowels or whistle; legato and detached notes, scoops, glides, vibrato, intonation error and drift;
     formants, breath, background noise, room, cheap-mic band limits, click bleed;
   - **N20EMv2** isolated vocals with note annotations (CC BY-SA 4.0), cut into ~30 s pieces at rests;
   - **validation:** N20EM's validation songs and Vocadito (CC BY 4.0). HumTrans (non-commercial) is evaluation only.
4. **Loss:** per-frame binary cross-entropy, onsets and offsets weighted up (they are rare).
5. **Decoding:** onset peaks above a threshold inside active regions start notes; an active stretch without an onset
   still makes one (soft entries); a note ends where activity drops or the next note starts.
6. **In the Lab:** transcriber B (`LAB_B=nn`, the default when the model file exists); `SEG_MODEL=nn` makes it the
   default everywhere instead of SOME.
7. **Result** (v1, `spikes/noteseg/RESULTS.md`): better than SOME on every test, e.g. HumTrans held-out right note on
   the right 16th 0.740 vs 0.726, Molina notes with pitch 0.780 vs 0.718 (with note ends 0.601 vs 0.364), the
   owner's sing-backs 0.982 vs 0.903. It runs in the Lab's own process (about 0.25 GB at peak, ~1 s for an 8 s take)
   instead of SOME's separate 1.1 GB worker.

**5.5 Pitch, tuning and key** (`spell`):
1. **Note pitch:** the median pitch over the middle of the note, ignoring the edges where scoops and fall-offs live.
2. **Tuning offset:** the duration-weighted circular mean of the fractional semitones, subtracted.
3. **Key:** the scale rotation that covers the most duration-weighted notes.
4. **Rounding:** each note picks the lower or upper semitone. Notes outside the scale are penalised, so a note sung on
   the boundary resolves to the scale note.

**5.6 Slides and flutter:**
- **`mark_slides`:** marks a slide on the second of two touching notes when all of these hold:
  - the boundary stays voiced;
  - there's no loudness dip;
  - the pitch passes through intermediate values.

  The slide's duration is the glide time.
- **`mark_trills`:** a strong, sustained peak in the 12–45 Hz band of the note's loudness envelope. It must be present
  in most quarters of the note.

**5.7 Grid quantisation** (`rquant`, `grid_events`):
- **Viterbi** over 16th-step positions for all onsets jointly. Each candidate step is scored on:
  - timing deviation (Gaussian);
  - metrical prior: beats are favoured over 8ths, and 8ths over 16ths;
  - consistency of inter-onset intervals between consecutive notes.
- **Global phase search:** the Viterbi is run at a range of whole-take offsets, up to just over a 16th either way, with
  a penalty for large shifts. This absorbs leftover latency; free takes used to land a 16th late.
- **`grid_events`:**
  1. Note ends move with their starts.
  2. A slightly late last note is kept.
  3. Overlaps are trimmed: one voice, one note per step.
  4. A one-step gap before the next note is filled.

**5.8 Code:**
- `note("<[bar 1] [bar 2]>")`: one bar per cycle, rests as `~@n`.
- A note held over a bar line gets `.clip(full / in-bar)`.
- Free takes: one cycle is the whole take, with `@` weights on a 10 ms grid.
- The Lab renders it on a plain piano and a plain synth. The synth gets portamento if it's switched on.

**5.9 Note editor** (Lab): corrected notes are saved with the take as an exact answer key and re-rendered.

---

## 6. Beatbox transcription

**6.1 Onsets** (`onsets_superflux`):
1. Compute a log-mel spectrogram.
2. Take the SuperFlux onset strength: the frame-to-frame increase with a small lag, against a frequency-max-filtered
   reference, which suppresses vibrato.
3. Peak-pick with a delta threshold, a minimum gap and local max/mean windows.
4. Backtrack each onset to the preceding energy minimum.

**6.2 Features per hit** (`drums.hand_features`), over a short segment from the onset to the next hit:
- MFCC means, deviations and early-part means;
- spectral centroid (overall and early), roll-off, flatness, bandwidth, zero-crossing rate;
- envelope timing: peak time, decay time, active time, temporal centroid;
- early band-energy fractions.

**6.3 Classification** (`classify`):
- **Untaught:** multinomial logistic regression trained on the public AVP beatbox dataset.
- **Taught** (enough examples of each class): weighted k-NN over the user's own examples, standardised with the
  AVP scaler. k grows as more examples exist.
- A user's correction at the same time position always wins.

**6.4 Teaching and corrections:**
- **Teach a sound:** record it a few times. Each hit becomes a labelled example tagged with its source take.
- **Click a hit:** its example is labelled or re-labelled (`set_example`). The take is then re-classified with what was
  learned.
- **Suspects:** leave-one-out 3-NN flags examples whose neighbours mostly carry another label.
- Deleting a take moves its examples to the trash with it.

**6.5 Grid and code:**
- Hits are quantised with the same Viterbi (§5.7).
- Velocity comes from each hit's level relative to the loudest.
- `stack(s("bd …").gain("…"), …)` with one line per drum.

**6.6 Beat editor** (Lab):
- Add, remove, move or re-class hits.
- The result is saved as `corrected_hits` (the answer key), next to the detector's original `hits_auto`.

---

## 7. Timing and calibration

**Capture:**
- A count-in plus a click.
- The browser records with echo cancellation, noise suppression and auto-gain turned off.
- Samples are placed by the audio clock.

**Latency:**
- Every take is shifted by the round-trip latency.
- **Auto-calibration** from sing-backs the user marked "sang it right":
  1. For each note, measure the offset to the nearest target onset.
  2. Take the median per take, averaged over the two transcribers.
  3. Take the median over takes.

**First-use setup** (Studio, for a new profile such as a guest):
1. **Timing:** 4 count-in clicks, then the user says "ta" on 8 clicks. Each "ta" is found with the drum onset
   detector; the device delay is the median offset from its click. Fewer than 5 "ta"s, or a spread over 60 ms, is
   rejected ("try again").
2. **Range:** the median pitch (pYIN) of a held low hum and a held high hum.
3. **Voice colour:** "ooh" and "eee" set the brightness scale (spectral slope); "mmm" and "hhh" set the noisiness
   scale (log flatness). These are the same references the owner's calibration profile has, so Replicate and the
   matcher use them unchanged.
4. **Drum sounds:** kick, snare and hat, about 5 each, stored as that profile's own drum examples.

**Sing-back targets:**
- **Melody:** generated from rhythm templates per level (easy = quarters/halves, steps within five scale notes) in
  the user's range.
- **Beats:** one kick/snare/hat pattern per bar.

**Sing-back scoring:**
- **Melody:**
  - onset-step F-measure, with and without pitch;
  - a sequence score from edit distance;
  - global octave shifts allowed.
- **Rhythm:**
  - onset F-measure;
  - exact (step + drum) F-measure;
  - drum accuracy on the matched hits.

---

## 8. Sound units and instrument matching

**8.1 Preset units** (`units.py cache`):
1. Render every General MIDI soundfont preset as a one-second note at a few pitches across the range, once, on the
   real engine.
2. Compute each render's unit features.
3. Check that the preset really sounds at that pitch: enough level, and a pitch near the request, octave-tolerant.

**8.2 Unit features** (`unit_features`). Voice-controllable descriptors, measured from the attack peak and relative to
the unit's own length:
- attack time;
- time to fall 20 dB;
- level at 40% and 90% of the note (sustain shape);
- brightness ("alpha") and its change over the note;
- noisiness (log flatness);
- vibrato depth;
- pitch and voiced fraction.

**8.3 Voice units:**
1. Transcribe the take and cut it into its notes or hits.
2. Describe each piece with the same features.
3. The typical unit is the medoid: the piece with the smallest total distance to the others.

**8.4 Sound-unit ranking** (`rank_unit`):
1. Compare at the cached preset pitch nearest the voice, allowing octave shifts with a small penalty.
2. **Relative mapping:** brightness, noisiness and attack are mapped by percentile, from the voice's own range (the
   profile or a default) to the presets' range at that pitch. A voice can't sound like a trumpet in absolute terms,
   but it can be at the trumpet end of its own range.
3. **Distance:** weighted L1 over the features, each divided by its spread across all presets.
4. **Hub penalty:** presets that are close to everything are pushed down. Each preset's mean distance to all other
   presets is used.
5. **Register prior:** the low part of the user's range favours bass, brass and strings; the high part favours flutes,
   leads and reeds.

**8.5 Also built and evaluated on public imitations (VocalSketch):**
- **EfficientAT embeddings:** cosine similarity, with a hub correction.
- **Cue rules:** plucky / sustained / breathy / bright / vibrato / register → family scores.
- **Reciprocal-rank fusion** of rankings.

Voice-to-acoustic-instrument matching is weak, so these are secondary to calibration.

**8.6 Per-user calibration** (voice-to-voice, `instruments.py`):
1. **Calibration take:** the Lab plays a preset's three notes, about a fifth apart and placed in the user's range. The
   user imitates them with the instrument playing underneath.
2. **Each imitated note** is cut out by its known timing and described by:
   - MFCC means and deviations over its loud frames;
   - the unit features, weighted up.
3. **Matching a new take:**
   1. Describe each of the take's notes the same way.
   2. Z-score all features against all calibration notes.
   3. A candidate's distance is the mean, over the take's notes, of the L1 distance to the nearest of that
      candidate's imitated notes.

**8.7 In the Lab and Studio:**
1. **Candidates:** a chosen category, ticked instruments, or all.
2. **Ranking** (`instruments.calibrated_boosts`, changed 2026-10-06 after the owner's guest test):
   - every candidate scores by its sound-unit rank: 1 / (10 + rank);
   - a calibrated candidate gains up to 0.1 (one top rank's worth) only as far as the take is close to this user's own
     examples of it: distance (mean over the take's notes of the nearest example note, on a FIXED feature scale,
     `calib_scale.json`) ≤ 22 gives the full boost, ≥ 30 none, linear between;
   - examples learned from picks count half (`PICK_WEIGHT`); explicit imitations (Calibrate) count fully.
   - **The owner's Calibrate imitations are every other profile's baseline** (added 2026-10-07: "my impression
     recordings ... should be the baseline across all accounts ... the individualization still overrides that";
     `server.base_calibrations`, read live from the owner's `calib/`, picks left out):
     - used only for presets the profile has no examples of; one example of its own replaces the owner's for that preset;
     - weight 0.75 (`BASE_WEIGHT`), times (1 − the closeness of the profile's own nearest examples), so the baseline
       steps aside wherever the user's own examples already recognise the sound;
     - the option's `how` is `calibration` (owner's) vs `your calibration` (own); only own ones say "(learned)" in the
       Studio; the result's `boosts` give `[boost, distance, 'own' | 'base']`, `baseline` counts the presets it covers.
     - **Measured** (`bench_calib_baseline.py`, `bench_results/calib_baseline_2026-10-07.txt`). There are no other
       voices' recordings yet, so the owner's 49 calibration recordings were pitch- and formant-shifted as stand-ins:
       - at ±2 semitones, when the owner calibrated the instrument meant: top 3 in 33% (sound match alone 10–14%);
       - at ±4 semitones the baseline rarely fires (the right instrument is boosted in 14–18%): 12–16% → 14–20%;
       - when the owner did not calibrate it: a wrong instrument moved to #1 in 0–2% (±2/±4), 20% for the owner's own
         voice; top 3 changes by at most 4 points;
       - a user who taught the right instrument by picks: top 3 within 1–2 points of their own examples alone (without
         the step-aside rule, at full weight, the owner's voice lost 6 points: 20% → 14%).
   - **Why:** the old reciprocal-rank fusion gave every calibrated candidate a slot in a calibrated-only ranking. With
     one pick, that preset was a guaranteed #1 for every take afterwards (the owner's guest: Tremolo strings on every
     line, Agogo always offered). Leave-one-out on the owner's 49 calibrations: when the true instrument is NOT
     calibrated, the old fusion put it in the top 3 in 0 of 49 cases (a wrong calibrated preset was always #1);
     the gated boost 4/49 (sound match alone 7/49). When it IS calibrated: top 3 in 38% (old), 29% (new),
     10% (sound match alone). The thresholds: the nearest wrong preset of a held-out recording is at median 29,
     5th percentile 22. The guest's later takes were 40–70 from their own examples, so nothing was boosted.
3. **Top 3:** with no category chosen, the best of each of the three best categories.
4. **Rendering:** each option plays the transcribed line.
5. **Studio auto-octave:** the shift that puts the most notes inside the instrument's playing range, then the smallest
   shift.
6. **Learning from picks:** each instrument take keeps its per-note descriptions (the same MFCC + unit features as a
   calibration note).
   1. Choosing an instrument for a Studio line (from its suggestions, or browsed under Other) marks the layer as picked.
      Keeping the first suggestion without choosing teaches nothing.
   2. When the choice settles (the next recording, a loop or song switch), the take's notes are appended to that
      instrument's calibration for this profile. Auditioning sounds with 1–9 therefore doesn't teach every option.
   3. **Latest choice wins:** each take teaches at most one instrument. A layer later switched to another instrument
      moves its take's examples there; switched to a fitted, favorite or other non-instrument sound, its examples are
      removed (`learn_settled`, `unlearn`).
   4. The Lab's "best option" verdict on an Instrument take is learned at once.
   5. A calibration redo keeps the examples learned from picks.
7. **Other instrument** (Studio): any of the 114 presets on a line layer, playing its own (or edited) notes
   (`/api/layer_instrument`; the layer's `which` is `gm:<preset>`, browsed ones stay in its sound list).

---

## 9. Similarity, distance and correlation at a glance

| Measure | Where | Why this one |
|---|---|---|
| Spectral convergence + log-magnitude L1, multi-resolution | Replicate `mss` | robust spectrogram distance across time scales |
| Weighted feature differences | Replicate `feat` | compares what an imitation carries, not the exact spectrum |
| Autocorrelation (via FFT) | YIN / pYIN pitch, LPC | periodicity → f0; spectral envelope → formants |
| Spread-normalised weighted L1 | sound units, preset hubs | features on different scales, robust to outliers |
| Z-scored L1, nearest neighbour | calibrated voice-to-voice matching | small per-user sample sets |
| Cosine similarity | EfficientAT embeddings (evaluated) | standard for neural embeddings |
| Percentile mapping | voice → preset brightness / noise / attack | relative position, not absolute value |
| Reciprocal rank + gated boost | instrument ranking with this user's examples | a boost only where the take is close to them |
| Standardised Euclidean k-NN | taught drum sounds | few examples per class |
| Medoid | typical unit of a take | robust to one bad note |
| F-measure, edit distance | sing-back scoring | timing and sequence errors separately |
| Pearson correlation | engine tests only (sample-identical renders) | regression check |

No waveform or spectrogram cross-correlation is used for alignment. Timing comes from the count-in, the calibrated
latency and the quantiser's phase search.

---

## 10. Speed-ups

**Rendering and scoring:**
- **In-page scoring:** renders never leave the browser; only losses do.
- **Cached targets:** the target's spectra and features are computed once per page.
- **Pipelining:** the next candidate renders on the audio thread while the current one is scored.
- **K parallel pages** on one browser. Batches are split into contiguous chunks per page.
- **One OfflineAudioContext per candidate:** batching many candidates into one context grows quadratically.
- **Chunked rendering** for long patterns: linear instead of quadratic.
- **`fastLog`:** a bit-trick log on the candidate side.
- **Worklets on demand:** AudioWorklets are skipped when no hap needs them. Scoring renders use a short tail.

**Search:**
- **Lower resolution:** search at 24 kHz with three STFT sizes; only finals at 48 kHz.
- **Excerpt fitting:** search on a short excerpt; render the whole line once per option at the end.
- **Lockstep CMA-ES:** several searches share every scoring call.
- **Fewer, smarter structures:** waves chosen from the voice's brightness; effects only on request or for the wet
  option.
- **LM polish:** a few Jacobian-guided steps instead of more random search; full resolution only for option 1.
  - Jacobian columns whose step doesn't change the generated code are exact zeros and aren't rendered.
  - Noise-level columns are zeroed, and the Marquardt scaling has a floor.
  - This also made fits deterministic: the browser's 1-ulp mixing noise had been turning into random jumps.
- **Integer `@` weights in mini-notation:** they render much faster than fractional ones.

**Analysis:**
- Vectorised YIN in numpy for analysis.
- SOME is loaded once in a persistent worker. Its weights are memory-mapped from the checkpoint (identical results,
  about 0.4 GB less private memory).
- pYIN pitch tracks are memoised per audio. A take is tracked several times: line, contour, units.
- Preset units are rendered once and cached.

**Lab and Studio:**
- Per-server locks let Track and Studio loop renders run during a fit.
- Option 1's polish on the 48 kHz server runs at the same time as options 2–3 on the 24 kHz server. The three
  options' whole-line clean-up and render run in parallel.
- The Lab scorer uses 3 pages.
- Studio layer edits (octave, glide, sound swap) are code rewrites: nothing is re-analysed.

**Measured** (`apps/lab/bench_fit.py`: the Lab's own `replicate()` on 5 takes, exact option codes compared):
147 s → 94 s in total, with identical fits apart from one noise-level case, and peak memory 2.0 GB (was 3.75 GB).

---

## 11. Studio, Track and export

**Track:**
- **Code:** one `stack(...)` of the layers' code with `.postgain`, under the track tempo. Bar counts are aligned with
  their least common multiple.
- **Loop playback:**
  1. Render two passes.
  2. The browser loops the second pass, which already contains the tails from the first.
  3. While recording, the loop starts so its bar 1 lands on the take's bar 1.

**Layer edits** are idempotent code rewrites on the layer's base code:
- **Octave:** `.add(note(±12k))`.
- **Glide:** `.glide(...)` / `.portamento(...)` rebuilt from the take's notes and slides.
- **Sound swap:** the layer is replaced in place and its settings are carried over.

**Fit my sound:** Replicate runs on the line's own recording as a new take, and its options join the sound list.

**Adjusting a sound with words** (`adjust.py`, "needs more / needs less"):
- **The words:** 13 of them (brightness, warmth, punch, sustain, squelch, grit, buzz, wobble, space, echo, swoop,
  air, glide). Each one moves fixed controls in a fixed direction.
- **Quick:** a deterministic code edit.
  1. Scale the numbers in a control's argument. Patterns are scaled per number, with weights after `@` left alone.
  2. Insert the control if it's missing.
  3. Clamp to sane ranges.
  It works on any layer, including instrument presets, drums, Audio layers and older takes. Sample sounds get their
  own edits where a synth control doesn't exist (brighter = high-pass at 500 Hz, grit = bit-crush, buzz = sample-rate
  reduction, punch = a short decay). One step is sized to be clearly heard (owner: "I dont hear much difference";
  `bench_quick.py`: on strings / piano the brightness words now move the spectral centroid 14–37%, punch +41%, vibrato
  ~+21 cents; brighter, punchier, resonance and buzz did nothing on instruments before). The Studio greys out a word
  that can't change the layer (`adjust.can`).
- **Refit** (Replicate options, which now save their patch: structure spec + values):
  1. The words become limits on the patch's parameters, e.g. brighter means cutoff ≥ 2.5× the fitted value, darker
     ≤ min(fitted / 2.5, 2.5 kHz) (an open filter halved is hardly heard). Brighter on an already open filter (≥ 9 kHz)
     also thins the body afterwards as a code edit.
  2. A request beyond the range end pins the parameter to that end.
  3. If effects are switched on for one word, the effects nobody asked for are held off.
  4. `refit_excerpt` rebuilds the same excerpt and target (`prepare_excerpt`, shared with `fit_excerpt`).
  5. It runs two short CMA-ES searches from the saved patch (narrow and wide), then LM on the better one, then
     simplification with the asked-for parts protected.
  6. Glide and swoop are applied as code edits afterwards.
  7. **Top-up** (`wordcheck.top_up`): the refit re-fits everything a word doesn't pin to the voice, and that can undo
     the word (brighter opened the cutoff 2.5× and the line came out exactly as bright). So the word's audio measure
     is compared before / after; below one audible step (brightness / warmth / punch 15%, held level or grit 1.5 dB,
     vibrato 10 cents) the word's code edit goes on top, and is kept with the option (`topped`, re-applied after note
     edits and in favorites). Same 4 owner takes, median change old → now: brighter +11% → +33%, darker +6% → +23%,
     warmer +1% → +20%, grit +2.8 → +6.4 dB, vibrato +16 → +30 cents, punchier +24% → +58%
     (`apps/lab/bench_results/words_refit_2026-10-06b.txt`). Steps are also larger (cutoff 2.5× / ÷2.5, resonance
     Q ≥ 10, room ≥ +0.35, delay ≥ +0.25, vibrato ≥ 0.5 st, distortion ≥ 0.8). Still weak by the measures: softer
     attack, longer notes, cleaner.
- **Result:** a new option of the take, so it can be compared, rated and put on the Track.

**Audio layers** (Studio "Audio" mode): the recording itself, no notes and no instrument. The take is cut from bar 1
(after the count-in, shifted by the device latency) for exactly its bars, faded 4 / 15 ms, peak 0.7, and written to
`render-poc/samples/rec/<take>.wav`, where the render pages load it (`samples()` before the first render that uses
it). Its code is `s("rec_<take>").slow(bars)`; the code-edit words (reverb, echo, darker…) work on it.

**Loops and song** (`song.json`; the loop being edited stays in `track.json`, so every Track feature keeps working):
- **Loops:** each loop is a set of layers. New, duplicate (to make a variation), rename and delete.
- **Song:** an ordered list of (loop, repeats). The song code is `arrange([loop bars × repeats, stack(...)], …)`:
  each section starts its loop at bar 1.
- **Playback:** the whole song is rendered once and played, with the current section highlighted.

**Profiles** (`?p=` on every Studio call; the Lab is always the owner):
- **"me"** is the owner's Lab data. **"guest"** lives in `lab/profiles/guest/` and is wiped when a new guest starts.
- **Per profile:** voice references and timing (`voice.json`), drum examples, instrument calibrations, favorites,
  songs, and the Studio settings (headphones, set-up done). The owner's Calibrate imitations are also every other
  profile's instrument-matching baseline (8.7), read-only: a guest's picks are written to the guest's own `calib/`.
  A copy ships with the repo (`setup/assets.tar.xz` -> `data/baseline/calib/`, `AURALIZE_BASELINE`), so on a new machine
  it is the baseline of every profile, "me" included; the live `calib/` of whoever runs that Lab overrides it per
  instrument for the other profiles. Takes are shared files tagged with their profile; the Lab's History hides guests' takes.
- **Per request:** a thread-local profile id, and the drum-example file the classifier reads.

**No headphones:** the loop and the in-take click stay silent while recording, so the mic hears only the voice. An
on-screen metronome (four dots, count-in grey, bar number) keeps time. A new loop's count-in plays the last bar of
the previous loop instead of nothing (with headphones).

**Favorites** (`favorites.json`): a starred sound is stored as what it is:
- a fitted patch (structure + values, rebuilt with `line_code` for any notes, plus its glide/swoop words);
- an instrument preset and sample number;
- or the layer's code (re-noted with `renote`).
Any word adjustments are kept and re-applied. A favorite can play any line, and "★ Favorites" as the sound category
plays a new line on each of them.

**Songs (projects):** the active song's `track.json` and `song.json` sit in the profile folder; switching moves them
to `projects/<id>/` and the other song's files back.

**Export:**
- Copy the code.
- WAV of the loop.
- strudel.cc link: the code is base64 in the URL fragment, with Auralize-only `.portamento` stripped.

**Showcase video** (`showcase/`):
1. Render each stage of the loop with the engine.
2. Lay the voice takes, a quiet bed and the stages out on a timeline.
3. Draw a replay page for any time t, screenshot it frame by frame, and feed the frames to ffmpeg with the soundtrack
   for exact sync.

---

## 12. What the system learns from

| Data | Stored in | Used for |
|---|---|---|
| Taught and corrected drum sounds | `rhythm_examples.jsonl` | k-NN drum classes |
| Instrument calibrations | `calib/*.json` | voice-to-voice matching |
| Voice calibration profile | `profile.json` | brightness/noise scales, range, register prior, default latency |
| "Sang it right" sing-backs | `feedback.jsonl` | latency auto-calibration, transcriber benchmarks |
| Corrected notes and hits | the take (`corrected_notes`, `corrected_hits`) | exact answer keys for evaluation |
| Ratings, tags, notes, picks | `feedback.jsonl` | choosing defaults; review queues; the Progress tab |
| Instrument picks (Studio, Lab) | the take's note descriptions → `calib/*.json` | voice-to-voice matching, per profile |
| First-use setup | `profiles/<id>/voice.json`, the profile's drum examples | a guest's timing, voice references and drums |
| Favorites | `favorites.json` (per profile) | reusable sounds on any line |

---

## 13. Running safely on a 16 GB laptop

- **Memory caps:** every heavy job (render servers, the SOME worker, the Lab, video capture) runs inside a hard cap
  (`scripts/capped.sh`, systemd `MemoryMax`). If it overflows, only that job is killed.
- **Locks:**
  - **Analysis lock:** analyses take one global lock, because they set process-wide tuning knobs.
  - **Per-server locks:** each render server's lock covers playback renders.
- **Startup guard:** render servers are created once, under a lock.
