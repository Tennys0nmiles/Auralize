# Part D — Rhythm quantization, pitch cleanup, expression, Strudel output (Fork D)

_Status: in progress. Tags: [V] = verified against a primary source fetched this session; [R] = recalled, unverified._

## D.S Strudel API: what was verified, and how

All of this was checked this session against the **Codeberg `uzu/strudel` main branch**. The last commit was `0a6d61e1` on 2026-10-04, and the repo has moved from GitHub to Codeberg (Codeberg repo created 2025-06-12) [D1]. I read the source files directly. I also ran the cookbook snippets through the npm packages `@strudel/core`, `@strudel/mini` and `@strudel/tonal` 1.2.6 (published 2026-01-17) in Node and printed the resulting haps [D2].
- The npm install needed two local workarounds, kept under `/mnt/data/Auralize/ext/strudel-node`.
  - `@kabelsalat/web@0.4.1` ships an empty `dist/`, so I stubbed it.
  - Some `@tonaljs/*` 4.9.x subpackages ship only `index.cjs`, so I symlinked them.
- Both are packaging bugs to remember if Auralize consumes Strudel from npm in Node, e.g. for headless tests [V].

**Licence.** The licence is AGPL-3.0-or-later. Evidence:
- the root `package.json` has `"license": "AGPL-3.0-or-later"`
- the root `LICENSE` file is the AGPL v3 text
- the per-file headers say "either version 3 of the License, or (at your option) any later version"
- `superdough` and `soundfonts` each declare AGPL-3.0-or-later in their `package.json` [V][D1]

The FAQ also says "the contributed examples and tracks are also separately licensed, and must not e.g. be used to train AI models without permission" [V][D3]. **This matters if anyone plans to train a code model on strudel.cc example tunes.**

**Preset sources (quick check only; another fork owns presets).**
- GM soundfonts are loaded from `https://felixroos.github.io/webaudiofontdata/sound/<font>.js` [V][D4].
- Each `gm_*` name maps to a list of font variants. `gm_piano`, for example, lists JCLive, FluidR3_GM, Aspirin, Chaos and GeneralUserGS, and `n`/`:index` picks the variant [V][D5].
- GitHub reports the `felixroos/webaudiofontdata` repo as MIT. The *per-soundfont* provenance (FluidR3_GM, GeneralUser GS, Aspirin, Chaos, JCLive) varies and was not verified here.
- `surikov/webaudiofont` (the player code) is GPL-3.0.
- VCSL (`sgossner/VCSL`) is CC0-1.0.
- `tidalcycles/Dirt-Samples` has no licence detected by GitHub. All of this comes from the GitHub API [V].

### Verified names and semantics

| Feature | Exact API | Semantics (verified) | Source |
|---|---|---|---|
| Pitch by name | `note("c4 eb4 g4")` | Note regex `^[a-gA-G][#bsf]*-?[0-9]*$`. Accidentals: `#` or `s` is +1, `b` or `f` is −1. `noteToMidi = (oct+1)*12 + chroma + acc`, so **c4 = 60, a4 = 69**. The default octave when none is given is **3**. | `packages/core/util.mjs` [V][D6] |
| Pitch by number | `note("60 60.5 61")` | MIDI numbers. **Decimals are microtonal**: `midiToFreq = 440·2^((n−69)/12)`, and the Node run shows `note: 60.5` passing through. Useful for Replicate mode. | util.mjs + docs [V][D6][D7] |
| Scale degrees | `n("0 2 4").scale("C4:minor")` | `.scale()` turns `n` into `note` and drops `n`. **With no octave the root defaults to octave 3**: the docstring says "The root note defaults to octave 3", and the Node run maps `n("0 2 4 7").scale("C:minor")` to C3 Eb3 G3 C4. Use `"C4:minor"` to get C4. Spaces in scale names become `:`, e.g. `"C:major:pentatonic"` and `"A:harmonic:minor"`. Steps take accidental suffixes (`"6#"`, `"1b"`, `"-4#"`), and negative steps wrap downward (`-1` in C4 minor is Bb3). Non-integer steps are `Math.ceil`'d. Out-of-scale steps come back with odd spellings (`6#` in C4 minor gives `Cb5`, `1b` in C major gives `C#4`), but the MIDI pitch is right. | `packages/tonal/tonal.mjs` [V][D8] |
| Scale snapping | `note("c4 db4 e4 f#4").scale("C4:minor")` | Given **note names**, `.scale()` **snaps each to the nearest scale tone, with ties resolved upward** (`preferHigher=true`). The Node run gives C4 D4 F4 G4, so e4 becomes F4 and db4 becomes D4. That is too naive for amateur singing (see D.5), so **snap in the analysis pipeline and emit exact notes or degrees**. | tonal.mjs `_getNearestScaleNote` [V][D8] |
| Scale names | tonaljs `Scale.names()` | 92 names, including major, minor, dorian, phrygian, lydian, mixolydian, locrian, harmonic minor, melodic minor, major pentatonic, minor pentatonic, major blues, minor blues and chromatic. | `@tonaljs/tonal` 4.10 [V] |
| Rests | `~` or `-` | Doc: "Alternatively, "-" can be used instead of "~". It means the same thing." | mini-notation docs [V][D9] |
| Elongation / tie | `a@3`, or `a _ _` | Grammar: `op_weight = ws ("@" / "_") a:number?`. Each bare `_` adds 1 to the previous step's weight. `@` accepts decimals (`c4@1.5 d4@0.5 e4@2` gives 3/8, 1/8, 1/2). | `packages/mini/krill.pegjs` + Node run [V][D10] |
| Replicate | `c4!3` | Repeats without speeding up. Each copy is a separate onset, which is the natural way to write repeated notes. | grammar + docs [V] |
| Subdivision | `[d4 e4 f4]` | The group occupies one parent step. `c4 [d4 e4 f4] g4 ~` puts **triplet 8ths on beat 2** (each 1/12 of the cycle). | Node run [V] |
| Feet | `c4 d4 . e4 f4 g4` | `.` separates sub-sequences as an alternative to `[]`. | grammar + Node run [V] |
| Polymeter | `{c4 d4 e4}%4` | Steps through the sequence at 4 steps per cycle. Rarely needed for transcription. | grammar + Node run [V] |
| Alternation | `<[bar1] [bar2]>` | One child per cycle. A **multi-bar melody** is written as `note("<[c4 d4 e4 f4] [g4 ~ g4 _]>")`, which gives the same haps as `note("c4 d4 e4 f4 g4 ~ g4 _").slow(2)`. Multi-line backtick strings are allowed. | docs + Node run [V][D9] |
| Ties across bar lines | flat string + `.slow(nBars)` | `note("c4 d4 e4 f4@2 g4 _ _").slow(2)` gives f4 from 3/4 to 5/4, **crossing the bar line**. The `<[..] [..]>` form cannot tie across bars. | Node run [V] |
| Length scaling | `.clip(x)`, alias `.legato(x)` | "Multiplies the duration with the given number. Also cuts samples off at the end if they exceed the duration." In code, `hap.duration = (value.duration ?? whole length) * clip`. Patternable per note, e.g. `.legato("1 0.5 1 0.3")`. | controls.mjs + `core/hap.mjs` [V][D11] |
| Absolute length | `.dur(x)` / `.duration(x)` | Overrides the event length **in cycles**: superdough receives `hap.duration / cps`, and the Node run shows `duration: 0.1` turning into dur 1/10 cycle. The docstring's "seconds" label is misleading. | hap.mjs + webaudio.mjs [V] |
| Loudness | `.velocity(0..1)`, `.gain(x)`, `.postgain(x)` | `velocity`: "Sets the velocity from 0 to 1. Is multiplied together with gain." In code, `gain *= velocity`. The defaults are gain 0.8, velocity 1 and postgain 1. `postgain` is applied after effects. **Gain is linear by default** (the identity `gainCurveFunc`) despite the doc's "exponential" wording; `setGainCurve(x=>x*x)` changes that globally. | controls.mjs + superdough.mjs [V][D11][D12] |
| Vibrato | `.vib(Hz)` (aliases `vibrato`, `v`) and `.vibmod(semitones)` (alias `vmod`) | `vib` is **rate in Hz**; `vibmod` is **depth in semitones**, "Only has an effect if vib is also set". Shorthand: `.vib("5:0.3")` is 5 Hz with 0.3 semitones. The implementation is a sine OscillatorNode feeding a gain of `vibmod*100` into the source's `detune` (cents), so **vibmod is the peak deviation**. The default vibmod is 0.5. | controls.mjs + `superdough/helpers.mjs getVibratoOscillator` [V][D11][D13] |
| Pitch envelope | `.penv(semitones)`, `.pattack`/`patt`, `.pdecay`/`pdec`, `.prelease`/`prel` (all in s), `.psustain`, `.pcurve(0 linear \| 1 exp)`, `.panchor(0..1)` | The envelope is active if any p-param is set. Defaults: penv 1 st and pattack/pdecay/psustain/prelease = 0.2/0.001/1/0.001. `panchor` defaults to psustain. The ADSR runs from `min = −penv·panchor` to `max = penv·(1−panchor)`. So **`.penv(k).pattack(t)` alone starts k semitones *below* the note and ramps up to it in t s** (panchor = psustain = 1). A negative k starts above. The curve is linear in cents, i.e. linear in log-frequency. | helpers.mjs `getPitchEnvelope`, `getParamADSR` [V][D13] |
| Amplitude ADSR | `.attack`/`att`, `.decay`/`dec`, `.sustain`/`sus`, `.release`/`rel`, `.adsr("a:d:s:r")`, `.hold` | Times are in seconds, sustain is 0–1, and release runs after the event's (clipped) end. | controls.mjs [V][D11] |
| Glide / portamento | **none for general synths, samples or soundfonts** | `slide` and `deltaSlide` exist **only for the ZZFX synths** (`z_sine`, `z_sawtooth`, `z_triangle`, `z_square`, `z_tan`, `z_noise`, `zzfx`). `portamento` appears only as a commented-out line (`// ['portamento'],`). **Emulate glides with a per-note pitch envelope** (`penv` + `pattack`). | controls.mjs + `superdough/zzfx.mjs` [V][D11][D14] |
| Do soundfonts honour modulation? | yes | `registerSoundfonts()` applies `getADSRValues` (amp ADSR, peak 0.3), `getVibratoOscillator(bufferSource.detune, …)` and `getPitchEnvelope(bufferSource.detune, …)`. The sampler (`sampler.mjs`) does the same. The official effects doc demonstrates `.s("gm_electric_guitar_jazz").penv(...).vib("4:.1")`. | `packages/soundfonts/fontloader.mjs`, `sampler.mjs`, `learn/effects.mdx` [V][D5][D15] |
| Swing | `.swingBy(x, n)`, `.swing(n)` | "breaks each cycle into n slices, and then delays events in the second half of each slice by the amount x, which is relative to the size of the (half) slice". Code: `pat.inside(n, late(seq(0, swing/2)))`. `swing(n)` is `swingBy(1/3, n)`. Node runs: `note("c4*8").swing(4)` puts the off-8ths at **2/3 of each beat** (triplet swing), and `swingBy(0.2,4)` puts them at 0.6 of the beat. **Mapping:** if the off-beat 8th lands at fraction p of the beat, then x = 2(p − 0.5). Swung notes keep their duration, so they overlap the next onset by (p − 0.5) of a beat; add `.legato(<1)` if that matters. | `core/pattern.mjs` + Node run [V][D16] |
| Micro-timing | `.late(cycles)`, `.early(cycles)` (patternable), `.nudge(seconds)` | late/early shift by cycles, and the Node run shows `.late("0 0.02 0 -0.01")` working per note. **`nudge` is only read by the sampler** (`const time = t + nudge`, with the comment "TODO: is this in seconds?"). It is ignored by synths and soundfonts, so use late/early instead. | pattern.mjs, sampler.mjs [V] |
| Tempo | `setcpm(bpm/4)`, `setcps(x)` | The `setcpm` docstring: "setcpm(140/4) // =140 bpm in 4/4", and the code is `setCps(cpm/60)`. The scheduler default is `cps = 0.5`, i.e. one cycle is 2 s, which is one 4/4 bar at 120 BPM. **Convention for Auralize: 1 cycle = 1 bar.** For 3/4 use `setcpm(bpm/3)`. | `core/repl.mjs`, `core/cyclist.mjs` [V][D17] |
| Offline render | `renderPatternAudio(pattern, cps, begin, end, sampleRate, …)` | Renders via an `OfflineAudioContext` to a WAV blob on main. Useful for automated A/B evaluation of emitted code against the take. | `packages/webaudio/webaudio.mjs` [V] |
| Default synth | `note(...)` with no `s` | "a triangle wave oscillator" | `learn/notes.mdx` [V][D7] |

