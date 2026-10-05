# 05: Strudel audio engine (superdough) audit: capability, sound sources, offline/headless rendering

Status: **complete for the prototype's needs** (session 2, 2026-10-05). Session 1 did the audit, both render routes and the
first benchmarks; session 2 finished the benchmarks on an idle machine, found and fixed a source of
non-determinism, added chunked rendering for long patterns, and ran a CMA-ES fitting spike on the renderer
(§4.8). Raw results: `render-poc/bench/results-session2.jsonl`. Tags: [V] read in source; [M] measured.
All file references are to the Strudel clone at `/mnt/data/Auralize/ext/strudel` unless noted
(paths are relative to `packages/`). The scripts are in `/mnt/data/Auralize/ext/render-poc/` (see its README.md).

## 1. Source, versions, licence

- Cloned from Codeberg: `git clone --depth 1 https://codeberg.org/uzu/strudel` (this succeeded, so the GitHub fallback wasn't needed).
  - **Commit `0a6d61e14a37ad6f3c687c4b0397c8fbf57f37ca`, 2026-10-04 17:44:52 +0200** ("Merge pull request 'New FAQ entry: what's a hap?' (#2088)").
- Licence: **AGPL-3.0-or-later** (root `LICENSE`, and every package.json). One exception: `vite-plugin-bundle-audioworklet` is MIT.
  - Embedded third-party code: `superdough/reverbGen.mjs` is Apache-2.0 (Alan deLespinasse, 2014). The `worklets.mjs` header says coarse, crush and shape are "adapted from dktr0's WebDirt", which is GPL-3.0. The ZzFX port is in `zzfx_fork.mjs`.
- Package versions in the repo HEAD and the latest npm releases:

| package | repo version | npm latest (date) |
|---|---|---|
| superdough | 1.3.0 | 1.3.0 (2026-01-18) |
| @strudel/core | 1.2.6 | 1.2.6 (2026-01-17) |
| @strudel/webaudio | 1.3.0 | 1.3.0 (2026-01-18) |
| @strudel/soundfonts | 1.3.0 | 1.3.0 |
| @strudel/web | 1.3.0 | 1.3.0 |
| @strudel/repl | 1.3.0 | 1.3.0 |
| @strudel/mini / transpiler / tonal | 1.2.6 | 1.2.6 |
| supradough | 1.2.4 | 1.2.4 |
| @strudel/dough | 1.3.2 | (wraps the `dough-synth` 0.2.4 WASM engine) |

  - **The npm releases are older than HEAD**, even though the version numbers match. The npm tarballs ship their sources, and diffing them against HEAD gives `core/pattern.mjs` (584 changed lines), `core/controls.mjs` (349), `core/repl.mjs` (358), `transpiler/transpiler.mjs` (680), `webaudio/webaudio.mjs` (114), `superdough/*` (small changes), and so on. The PoC therefore bundles the **HEAD sources** (render-poc/build.mjs).
- Other engines in the repo:
  - `supradough` (packages/supradough/dough.mjs) is "the superdough without dependencies". It is a per-sample pure-JS **reimplementation**, with a reduced feature set (§4.6).
  - `@strudel/dough` wraps the external `dough-synth` C/WASM engine.
  - There is also a Tauri desktop app (`src-tauri/`, `packages/desktopbridge`).

## 2. Synthesis capability inventory

Control names come from `core/controls.mjs` (`registerControl(main, ...aliases)`). An alias writes
the *main* key into the hap value. The implementation references are in `superdough/`.
**Registered ≠ implemented**: 77 registered controls are never read by superdough (they exist for
SuperDirt/OSC output); see §2.12.

### 2.1 Sound sources (`s` / `sound`)

| `s` value | implementation | parameters (aliases) and defaults | node type |
|---|---|---|---|
| `sine`, `sawtooth` (`saw`), `square` (`sqr`), `triangle` (`tri`) | synth.mjs:42-82, `getOscillator` synth.mjs:503-567 | ADSR (see 2.3); `noise` (pink-noise mix, 0–1); `partials`, `phases` (lists, for additive synthesis); **`n` doubles as the partial count** (`value.partials ?? value.n`, synth.mjs:505): `s("sawtooth").n(8)` gives an 8-harmonic band-limited saw. Pre-gain is 0.3 (synth.mjs:54) | native OscillatorNode (PeriodicWave when partials are set) |
| `user` | synth.mjs:457-500 (`waveformN`) | `partials([m1,m2,...])` magnitudes for harmonics 1..N, `phases([...])` in 0–1 (pattern.mjs:3993-4033). Without partials it falls back to a triangle | native PeriodicWave |
| `one` | synth.mjs:514-522 | a constant 1 (ConstantSourceNode), meant as a modulation source with `.bus()`/`bmod` | native |
| `sbd` | synth.mjs:84-151 | a synthetic kick: triangle wave plus a pitch drop, brown-noise click and tanh WaveShaper. `decay` (0.5), `pdecay` (0.5), `penv` (36 semitones), `clip` | native |
| `supersaw` | synth.mjs:153-217; worklet `supersaw-oscillator` worklets.mjs:466-578 | `unison` (5, 1–100), `spread` (0.6, stereo 0–1), `detune`/`det` (total spread in semitones, default `n` ?? 0.18). Gain is 0.3/√voices. **Each voice gets a random start phase** (`Math.random`, worklets.mjs:559) | AudioWorklet (polyBLEP saws) |
| `pulse` | synth.mjs:295-370; worklet `pulse-oscillator` worklets.mjs:751-850 | `pw` (0.5), `pwrate`/`pwr`, `pwsweep`/`pws`. These drive a pulse-width LFO: setting pwrate alone gives sweep 0.3, and setting pwsweep alone gives rate 1. A band-limited PWM ("half-Tomisawa") generator | AudioWorklet |
| `bytebeat` | synth.mjs:219-293; worklet worklets.mjs:897-985 | `byteBeatExpression`/`bbexpr`/`bb` (JS expression in `t`), `byteBeatStartTime`/`bbst`; `n` picks one of 15 preset beats | AudioWorklet |
| `white`, `pink`, `brown`, `crackle` | synth.mjs:407-452; noise.mjs | `density` (crackle; '.03' gives a click probability of density×0.01 per sample). Noise is a **2 s looped buffer generated with `Math.random`, cached per type for the process lifetime**. Crackle is regenerated on every trigger | native AudioBufferSourceNode |
| `bus` | synth.mjs:372-405 | plays audio bus `n` (fed by other patterns' `.bus(n)`) through an ADSR envelope | native |
| `zzfx`, `z_sine`, `z_sawtooth`, `z_triangle`, `z_square`, `z_tan`, `z_noise` | zzfx.mjs, zzfx_fork.mjs | see 2.9. Rendered to an AudioBuffer on the main thread in JS | native buffer |
| wavetables `wt_*` | wavetable.mjs; worklet `wavetable-oscillator-processor` worklets.mjs:1161-1415 | see 2.8 | AudioWorklet |
| samples (any loaded name) | sampler.mjs | see 2.10 | native AudioBufferSourceNode |
| `gm_*` (125 General MIDI names) | soundfonts/fontloader.mjs | see §3.2. ADSR (peak 0.3), `vib`, pitch env, `n` (which of the alternative fonts) | native buffer |
| custom node: control `source`/`src` | superdough.mjs:569-571 | `(t, value, dur, cps) => AudioNode` | anything |
| Kabelsalat modular graph: `K(...)` / `.worklet(src, ...inputs)` | pattern.mjs (`K` jsdoc, `Pattern.prototype.worklet` ~L4130); transpiler/plugin-kabelsalat.mjs; superdough.mjs:637-647; worklet `generic-processor` worklets.mjs:1496-1572 | an arbitrary per-sample DSP graph built from @kabelsalat/lib UGens: sine, saw, zaw, tri, pulse, impulse, noise, pink, brown, dust, adsr/ar/ad, filter, BPF, BiquadFilter, delay, distort, fold, lag, slew, slide, seq, hold, clock, math ops, `audioin` (the chain input), cc, and more. Strudel exposes `sFreq` and `sGate` | AudioWorklet (needs `initAudio()` to initialise kabelsalat) |

Pitch: `note` (a name like `c3`, or a MIDI number, **floats allowed, so microtonal pitch works**), `freq` (Hz), `octave`/`oct`
(helpers.mjs:605-617; the default note is 36). For samples, `speed` and note-keyed banks (2.10) set the pitch.

### 2.2 Gain and levels
- `gain`: default **0.8** (superdough.mjs:187). It passes through `setGainCurve(fn)`, which is the identity by default (superdough.mjs:66-86).
- `velocity`/`vel`: default 1. It just multiplies `gain` (superdough.mjs:633).
- `postgain`: default 1. A GainNode after the whole FX chain (superdough.mjs:946-949).
- `amp` is registered (controls.mjs:490) but **not implemented** in superdough.
- `clip`/`legato` multiply the event duration (hap.mjs:43-46). `duration`/`dur` overrides it.
- `setDefault(control, value)` / `setDefaultValue` change the defaults (superdough.mjs:211-241).

### 2.3 Amplitude envelope (ADSR)
- `attack`/`att`, `decay`/`dec`, `sustain`/`sus` (a level from 0 to 1), `release`/`rel`. The time values are in seconds (controls.mjs:788-826).
- They are implemented as **linear** `linearRampToValueAtTime` segments on a GainNode (helpers.mjs:55-114, `getParamADSR`).
- Defaults when none is set: synths [0.001, 0.05, 0.6, 0.01]; samples and wavetables [0.001, 0.001, 1, 0.01]. The default release is 0.01.
- "Smart" sustain (helpers.mjs:182-193): if only `decay` is given, sustain defaults to 0.001 (a pluck). If attack is set without decay, or neither is set, sustain is 1.
- **There are no amplitude curve parameters.** The amplitude ADSR is always linear. Curves exist only on the generic `env` modulator (acurve, dcurve, rcurve), the FM envelope (`fmenv` lin/exp) and the pitch envelope (`pcurve`).
- `hold` is registered but unused. `FXrelease`/`fxr` extends the life of FX tails (superdough.mjs:939-944).

### 2.4 Filters (per voice; superdough.mjs:678-788, helpers.mjs:234-305)

| | low-pass | high-pass | band-pass |
|---|---|---|---|
| frequency (Hz) | `cutoff` / `ctf` / `lpf` / `lp` | `hcutoff` / `hpf` / `hp` | `bandf` / `bpf` / `bp` |
| resonance (biquad Q, default 1) | `resonance` / `lpq` | `hresonance` / `hpq` | `bandq` / `bpq` |
| envelope depth (octaves) | `lpenv` / `lpe` | `hpenv` / `hpe` | `bpenv` / `bpe` |
| env A/D/S/R | `lpattack`/`lpa`, `lpdecay`/`lpd`, `lpsustain`/`lps`, `lprelease`/`lpr` | `hpattack`/`hpa` … `hprelease`/`hpr` | `bpattack`/`bpa` … `bprelease`/`bpr` |
| LFO | `lprate` (Hz), `lpsync` (cycles), `lpdepth` (relative), `lpdepthfrequency`/`lpdepthfreq` (Hz), `lpshape`, `lpdc`, `lpskew` | `hprate` … `hpskew` | `bprate` … `bpskew` |

- Shorthand: `lpf("800:8:4")` = cutoff, resonance, lpenv (multi-value controls, e.g. controls.mjs:1306).
- The filter envelope is active as soon as any env parameter is set. Its defaults are [0.005, 0.14, 0, 0.1], with **exponential** ramps. It sweeps from 2^(−env·anchor)·f to 2^(env−env·anchor)·f, clamped to 0–20000 Hz (helpers.mjs:265-279). `fanchor` defaults to 0 (0.5 under `setVersionDefaults('1.0')`, superdough.mjs:236-241). A negative env inverts the sweep.
- `ftype` takes 0/`12db` (one native biquad), 1/`ladder` (AudioWorklet Moog-style 4-pole with `drive`, default 0.69; worklets.mjs:365-427) or 2/`24db` (two cascaded biquads) (superdough.mjs:374-378).
- The filter LFOs are `lfo-processor` worklets on the frequency AudioParam.
- `djf`: a DJ filter on the whole **orbit** (0–0.5 low-pass, 0.5–1 high-pass; worklet worklets.mjs:313-362; superdoughoutput.mjs:41-51).
- **`vowel`** (vowel.mjs): **5 parallel native band-pass biquads** with fixed formant frequencies, gains and Qs per vowel, plus a makeup gain of 8. The tables are credited to WebDirt.
  - Vowels: `a e i o u ae aa oe ue y uh un en an on`, with the aliases `æ ø ɑ å ö ü ı`.
  - **It is discrete: one vowel per event, with no interpolation or morph parameter.** An unknown letter throws.
  - It can, however, be a modulation target (`vowel: {node:'vowel', param:'frequency'}`, superdoughdata.mjs:71). `lfo`/`env` shift **all five formant centre frequencies by the same absolute Hz offset**. That isn't a proper formant morph.

### 2.5 Pitch modulation
- Pitch envelope (helpers.mjs:341-359), applied in cents to `detune`:
  - `penv` (semitones; defaults to 1 when any p-parameter is set), `pattack`/`patt`, `pdecay`/`pdec`, `psustain`/`psus`, `prelease`/`prel`.
  - `pcurve` is 0 (linear) or 1 (exponential). `panchor` defaults to psustain.
  - Defaults are [0.2, 0.001, 1, 0.001].
  - It works for oscillators, supersaw, pulse, wavetables, samples and soundfonts.
- Vibrato (helpers.mjs:361-379): `vib`/`vibrato`/`v` (Hz) and `vibmod`/`vmod` (depth in semitones, default 0.5). It is a native sine OscillatorNode feeding `detune`, at a fixed rate and depth (but both are modulation targets).
- FM (helpers.mjs:423-507; controls.mjs:500-746):
  - `fm`/`fmi` is the index and `fmh` the harmonicity ratio (default 1).
  - `fmwave` is sine/square/sawtooth/triangle or a noise type.
  - The FM envelope uses `fmenv`/`fme` (`exp` by default, or `lin`), `fmattack`/`fmatt`, `fmdecay`/`fmdec`, `fmsustain`/`fmsus` and `fmrelease`/`fmrel`.
  - **Up to 8 operators**: add suffixes 2–8 (`fmi2`, `fmh3`, …). There is also a routing matrix `fmi{i}{j}` / `fm{i}{j}` (operator i → j, where j=0 is the carrier).
  - The modulator frequency is fixed at note start as carrier × fmh (`frequencyparam.value`, helpers.mjs:423-427).
  - FM applies to oscillators, supersaw, pulse and wavetables, not to samples.

### 2.6 Amplitude modulation, phaser, dynamics, distortion, panning
- Tremolo/AM (superdough.mjs:818-849): `tremolo`/`trem` (Hz), `tremolosync`/`tremsync` (cycles), `tremolodepth`/`tremdepth` (1), `tremoloskew`/`tremskew`, `tremolophase`/`tremphase`, and `tremoloshape`/`tremshape` (tri, sine, ramp, saw, square). It uses the LFO worklet on a GainNode.
- Phaser (superdough.mjs:352-372, 872-885): `phaserrate`/`phaser`/`ph` (Hz), `phaserdepth`/`phd`/`phasdp` (0.75), `phasercenter`/`phc` (1000 Hz), `phasersweep`/`phs` (2000). It is **one** notch biquad (numStages = 1) swept by the LFO worklet.
- Compressor (per voice, native DynamicsCompressorNode, helpers.mjs:163-176): `compressor` (threshold, −3 dB), `compressorRatio` (10), `compressorKnee` (10), `compressorAttack` (0.005), `compressorRelease` (0.05).
- Distortion (worklet `distort-processor`; algorithms in helpers.mjs:509-603):
  - `distort`/`dist` (the amount goes through expm1), `distortvol`/`distvol`, `distorttype`/`disttype`.
  - Types: `scurve soft hard cubic diode asym fold sinefold chebyshev`. Each has a shorthand: `.soft() .hard() .cubic() .diode() .asym() .fold() .sinefold() .chebyshev()` (pattern.mjs ~3880-3965).
- `shape` (deprecated) and `shapevol`; `crush` (bits); `coarse` (sample-and-hold factor). All three are worklets adapted from WebDirt.
- `transient` + `transsustain` (−1…1): a transient-shaper worklet (worklets.mjs:1417-1494).
- `pan` (0–1, native StereoPanner). `stretch` is a phase-vocoder pitch shift without a speed change (worklet; −4…∞; it adds 40 ms latency compensation).

### 2.7 Orbit (bus) effects, sends, sidechain (superdoughoutput.mjs, superdough.mjs:951-1002)
- `orbit`/`o` defaults to 1. Each orbit has one shared delay and one shared reverb.
- Delay: `delay` (send level), `delaytime`/`delayt`/`dt` (s), `delaysync`/`delays`/`ds` (cycles, default 3/16), `delayfeedback`/`delayfb`/`dfb` (0.5, clamped to 0.98). It is a native DelayNode feedback loop.
- Reverb: `room` (send level), `roomsize`/`size`/`sz`/`rsize` (decay, default 2 s), `roomfade`/`rfade` (0.1), `roomlp`/`rlp` (15000), `roomdim`/`rdim` (1000).
  - It is a native ConvolverNode with a **noise impulse response generated with `Math.random`** (reverbGen.mjs). The IR is decayed and low-passed by a nested OfflineAudioContext, **asynchronously**.
  - `ir`/`iresponse` (a sample name, plus `i` for its index), `irspeed` and `irbegin` use a sample as the IR instead.
- `dry`; `duckorbit`/`duck` (the target orbit or orbits), `duckdepth` (1), `duckonset`/`duckons` (0), `duckattack`/`duckatt`/`datt` (0.1). Ducking is a sidechain-style gain dip on the target orbit, **scheduled via `webAudioTimeout` callbacks** (superdoughoutput.mjs:102-125).
- `djf`. `bus` and `busgain`/`bgain` send to an audio bus, which is used by `s("bus")` and `bmod`. `channels`/`ch` sets output channels; `setMultiChannelOrbits`.
- `FX(fx1, fx2, …)` (pattern.mjs:4036-4063) builds an ordered per-voice insert chain. Inside FX, delay and room are inserts.
- `delayspeed` and `lock` are **registered but unimplemented**.

### 2.8 Wavetables (wavetable.mjs)
- Wavetables are registered through `samples()` with any key starting with `wt_` (sampler.mjs:385-392) or through `tables(url, frameLen)`. A table is a .wav file sliced into frames of 2048 samples.
- Parameters:
  - `wt`/`wavetablePosition` (0–1).
  - Position envelope: `wtenv`, `wtattack`/`wtatt`, `wtdecay`/`wtdec`, `wtsustain`/`wtsus`, `wtrelease`/`wtrel`.
  - Position LFO: `wtrate`, `wtsync`, `wtdepth`, `wtshape`, `wtdc`, `wtskew`.
  - `warp`/`wavetableWarp` (0–1) and `warpmode`/`wavetableWarpMode`, which has 22 modes: none asym mirror bendp bendm bendmp sync quant fold pwm orbit spin chaos primes binary brownian reciprocal wormhole logistic sigmoid fractal flip.
  - `warpenv`, `warpattack` …, `warprate`, `warpsync`, `warpdepth`, `warpshape`, `warpdc`, `warpskew`.
  - `wtphaserand`, `unison`, `detune`, `spread`.
- Built-in set: `uzu-wavetables.json` (7 `wt_digital*` tables, 21 files).

### 2.9 ZzFX (zzfx.mjs:8-79, zzfx_fork.mjs)
- Sounds: `zzfx`, `z_sine`, `z_sawtooth`, `z_triangle`, `z_square`, `z_tan`, `z_noise`.
- Parameters, in ZzFX order: `zrand` (0, the frequency randomness, which uses Math.random), `note`/`freq`, `attack` (0), `duration` (sets the sustain time), `release` (0.1), `curve` (1; 0 for square), `slide`, `deltaSlide`, `pitchJump`, `pitchJumpTime`, `lfo` (ZzFX "repeatTime"; this **name clashes** with the `.lfo()` modulator), `znoise`, `zmod`, `zcrush`, `zdelay`, `sustain` (0.8, the sustain *volume*), `decay` (0) and `tremolo`.
- Alternatively, pass a raw 20-element array with `zzfx([...])`.

### 2.10 Sample playback (sampler.mjs, util.mjs:87-111)
- Selection: `s` and `n` (the index wraps modulo the bank size; `s("bd:3")` sets n, and `bd:3:0.5` also sets gain).
- `bank` adds a prefix, giving `${bank}_${s}`; `aliasBank` defines bank aliases.
- `begin` and `end` are fractions from 0 to 1. `loop` (1), `loopBegin`/`loopb` and `loopEnd`/`loope` control looping.
- `speed`: a negative value plays a reversed copy of the buffer.
- `unit`: only `"c"` is implemented. It scales playbackRate by the buffer duration, so speed is measured in cycles.
- `cut` (cut groups, with a 10 ms fade of the previous sample), `clip`, `nudge` (seconds). `ir` sets the IR source.
- Note-keyed banks (an object of note names mapped to files) pick the nearest note and repitch from it.
- The `s("x")` duration is the sample-slice length, unless `clip`, `loop` or `release` is set (sampler.mjs:338-340).
- The pattern functions `chop`, `slice`, `splice`, `striate`, `fit`, `loopAt` and `scrub` live in `core` and rewrite begin, end, speed and unit (TODO: line refs).
- `accelerate`, `fadeTime` and `fadeInTime` are **not implemented** in superdough.
- `getDuration(s, n)` returns a sample's length.

### 2.11 Continuous modulation *within* one event
- Pattern values are **per event**. A hap's value is fixed when it is triggered, so continuous signals such as `sine.range()` are sampled once per hap. You discretise them with `.seg(n)`.
- Modulation that is continuous inside a note is available through:
  - the amplitude ADSR and the LP/HP/BP envelopes;
  - the pitch envelope and the FM envelope;
  - vibrato, tremolo, the phaser LFO and the filter LFOs;
  - the wavetable position and warp envelopes and LFOs, and the pulse-width LFO;
  - **the generic modulators** `.lfo({...})`, `.env({...})` and `.bmod({...})` (controls.mjs:3064-3315; modulators.mjs; superdough.mjs:1004-1049). These modulate any target in `CONTROL_TARGETS` (superdoughdata.mjs:8-146) at audio rate:
    - targets: gain, postgain, pan, all filter frequencies, Qs and LFO params, vowel, coarse, crush, shape, distort, compressor params, phaser, delay and room sends, delaytime and feedback, djf, oscillator frequency (`note`, `freq`, `s`), detune, wt, warp, fmi1-8, fmh1-8, pw, vib, vibmod, spread, transient, stretch;
    - `lfo` parameters: `control/c, subControl/sc, rate/r, sync/s, depth/dep/dr, depthabs/da, dcoffset/dc, shape/sh, skew/sk, curve/cu, retrig/rt, fxi`;
    - `env` parameters: `attack/att/a, decay/dec/d, sustain/sus/s, release/rel/r, depth, depthabs, acurve/ac, dcurve/dc, rcurve/rc`;
    - `bmod` parameters: `bus/b, control, depth, depthabs, dc`.
  - **Kabelsalat `K(...)`**, which allows arbitrary per-sample graphs.
- There is **no arbitrary breakpoint automation** within a note. The closest are:
  - `bmod` fed by a bus that carries a stepped control pattern (e.g. `s("one").seg(64).gain(...).bus(1)`). This gives a staircase at the segment resolution.
  - `K()` graphs.

### 2.12 Registered but not implemented by superdough (used only for OSC/SuperDirt or MIDI)
`accelerate chorus hold delayspeed lock amp fadeTime fadeInTime leslie lrate lsize squiz waveloss overgain overshape panspan pansplay panwidth panorient semitone voice expression sustainpedal fshift fshiftnote fshiftphase triode krush kcutoff octer octersub octersubsub ring ringf ringdf freeze xsdelay tsdelay real imag enhance comb smear scram binshift hbrick lbrick` plus all of the MIDI and OSC controls.
This list comes from grepping every main control name against the superdough sources, then reviewing the ambiguous hits by hand.

### 2.13 Native Web Audio vs AudioWorklet (this matters for headless rendering)
- **Native**: oscillators (sine/saw/square/tri/user/one), noise, samples, soundfonts, ZzFX buffers, gain and ADSR, biquad filters (12/24 dB, envelopes), the vowel filter, vibrato, FM, pitch envelope, pan, compressor, delay, convolver reverb, `sbd`.
- **AudioWorklet** (worklets.mjs, one bundled module): `supersaw`, `pulse`, `bytebeat`, wavetables, `ftype("ladder")`, `crush`, `coarse`, `shape`, `distort` (and the shorthands), `djf`, every LFO (filter LFOs, tremolo, phaser, pw LFO, wt/warp LFOs, `.lfo()`), `.env()`, `stretch`, `transient`, `K()`/`.worklet()`, supradough's `dough-processor`.

## 3. Sound sources and loading

### 3.1 What the REPL loads by default
- **strudel.cc** (`website/src/repl/prebake.mjs:13-159`) uses CDN `https://strudel.b-cdn.net`:
  - `registerSynthSounds()`, `registerZZFXSounds()`, `registerSamplesFromDB()` (user uploads kept in IndexedDB), and `registerSoundfonts()` (gm_*).
  - `samples('${CDN}/piano.json', '${CDN}/piano/')`. The comment cites the Salamander Grand Piano V3, "License: CC-by … Author: Alexander Holm" (1 sound, 29 files).
  - `samples('${CDN}/vcsl.json', '${CDN}/VCSL/')`. The comment cites github.com/sgossner/VCSL, "LICENSE: CC0" (128 sounds, 1908 files).
  - `samples('${CDN}/tidal-drum-machines.json', '${CDN}/tidal-drum-machines/machines/')` (683 sounds, 2348 files, `bank("RolandTR909")` etc.) and `aliasBank('${CDN}/tidal-drum-machines-alias.json')` (66 aliases such as tr909).
  - `samples('${CDN}/uzu-drumkit.json', '${CDN}/uzu-drumkit/')` (16 sounds, 41 files). **These are what plain `bd sd hh` resolve to.**
  - `samples('${CDN}/uzu-wavetables.json', '${CDN}/uzu-wavetables/')` and `samples('${CDN}/mridangam.json', '${CDN}/mrid/')` (13 sounds, 131 files).
  - A small Dirt-Samples subset from `${CDN}/Dirt-Samples/`: casio, crow, insect, wind, jazz, metal, east, space, numbers, num.
  - The JSON maps are mirrored in `website/public/*.json`; their `_base` values point to raw.githubusercontent.com (felixroos/dough-samples, tidalcycles/uzu-drumkit, tidalcycles/uzu-wavetables, yaxu/mrid).
- **@strudel/repl** (`packages/repl/prebake.mjs:24-48`) uses `https://raw.githubusercontent.com/felixroos/dough-samples/main/{tidal-drum-machines,piano,Dirt-Samples,vcsl,mridangam}.json`, `https://raw.githubusercontent.com/tidalcycles/uzu-drumkit/main/strudel.json`, and an alias file from `https://raw.githubusercontent.com/todepond/samples/main/tidal-drum-machines-alias.json`.
- **@strudel/web** loads only `registerSynthSounds()`; soundfonts are commented out (web/web.mjs:16-27).

### 3.2 `gm_*` soundfonts (@strudel/soundfonts)
- `registerSoundfonts()` registers **125 `gm_*` names** that map to **870 WebAudioFont presets** (gm.mjs).
- Each preset is fetched on demand from `https://felixroos.github.io/webaudiofontdata/sound/<preset>.js`, which is a JS file with base64 audio zones, and the client **`eval`s it** (fontloader.mjs:14-35). `setSoundfontUrl(url)` changes the base URL, which makes vendoring possible.
- Presets per source bank: GeneralUserGS 235, FluidR3_GM 210, Aspirin 175, JCLive 123, Chaos 101; a few more come from Stratocaster, LesPaul, SBAWE32, Acoustic_Guitar, Soul_Ahhs, LK_*.
- The playback root is computed from zone.originalPitch, coarseTune and fineTune. Zones loop when loopStart and loopEnd are set.
- Experimental: `loadSoundfont(url)` and `pat.soundfont(sf, n)` (soundfonts/sfumato.mjs) **parse real SF2 files** with the `sfumato` and `soundfont2` npm packages. This path bypasses superdough's effects and isn't used by the REPL. **There is no SFZ support** anywhere (grep).
- Licences of each soundfont bank: audited in [03 §B5](03-instrument-choice-presets.md) (FluidR3 MIT; GeneralUser GS v2.0 licence allows commercial music use; Aspirin/JCLive/Chaos moderate-to-high provenance risk; SBAWE32 is Creative material).

### 3.3 Loading your own samples
`samples(arg, baseUrl?, {prebake, tag})` (sampler.mjs:273-287) accepts:
- a sample-map object `{_base, name: path | [paths] | {note: [paths]}}`;
- a URL to a `strudel.json`;
- `github:user/repo/branch/path` (repo defaults to `samples`, branch to `main`) → `raw.githubusercontent.com/.../strudel.json`;
- `bubo:<repo>`;
- `shabda:<query>` and `shabda/speech/<lang>/<gender>:<words>` (the online shabda.ndre.gr service);
- `local:` → `http://localhost:5432`, which is the `@strudel/sampler` server (`npx @strudel/sampler`, packages/sampler/sample-server.mjs, run in the folder);
- custom URL schemes via `registerSamplesPrefix(prefix, resolver)`. The Tauri desktop app uses this for `~/music/<dir>` and writes a strudel.json automatically (website/src/repl/files.mjs:56-63).

Notes:
- Formats are whatever the engine's `decodeAudioData` accepts (wav, mp3, ogg, flac, ...). Wavetables must be .wav.
- On the website, the "import sounds folder" feature stores uploads in IndexedDB.
- Loading is `fetch()` + `decodeAudioData`, cached per URL for the session.

### 3.4 Network at runtime and vendoring
- Everything is fetched at runtime: sample maps, samples, wavetables, and soundfont .js files from GitHub Pages.
- To vendor for offline desktop use: mirror the JSON maps and their files, then rewrite `_base` or pass `baseUrl` to `samples()`. For soundfonts, mirror `webaudiofontdata/sound/*.js` and call `setSoundfontUrl()`. Alternatively, serve everything from a local origin or intercept requests (Electron protocol handler, or Playwright `route` as in render-poc).
- Vendored so far: `render-poc/samples/uzu-drumkit` (git clone of tidalcycles/uzu-drumkit @ 2f3e05c, 4.9 MB, **Unlicense / public domain**).
- Provenance and licences of Dirt-Samples, tidal-drum-machines, VCSL (CC0), piano (Salamander, CC BY), mrid (CC BY-SA), uzu-drumkit (Unlicense) and webaudiofontdata: see [03 §B5](03-instrument-choice-presets.md).

## 4. Offline / headless rendering

### 4.1 Built-in export
- `renderPatternAudio(pattern, cps, begin, end, sampleRate, maxPolyphony, multiChannelOrbits, downloadName)` is defined in `webaudio/webaudio.mjs:40-163`.
- It creates `new OfflineAudioContext(2, ((end-begin)/cps)*sampleRate, sampleRate)`, calls `setAudioContext`, sets a new `SuperdoughAudioController`, and calls `initAudio`.
- It queries the haps, sorts them by onset, `await superdough(...)`s each one, then calls `startRendering()`. Where `suspend` is available it renders in chunks of one cycle, with suspend/resume between chunks.
- It encodes 16-bit WAV and **triggers a browser download** (via `document.createElement('a')`), so it is browser-only as written.
- It is wired to the REPL's "Export to WAV" tab (`website/src/repl/components/panel/ExportTab.jsx`, `useReplContext.jsx:221-243`).
- Small issues found:
  - It passes the onset in *seconds* as superdough's 5th `cycle` argument, whereas live `webaudioOutput` passes cycles. This skews the LFO phase (tremolo, filter LFOs) when cps ≠ 1.
  - The output has no tail beyond `end`.
  - The reverb IR is generated asynchronously, so there is a race with `startRendering`.
  - superdough.mjs:304 has `(!audioCtx) instanceof OfflineAudioContext`, which is always false (esbuild flags it too).

### 4.2 Route that works best: **headless Chromium via Playwright** (`render-poc/browser-renderer.mjs`)
- One persistent page per worker loads the bundle built from HEAD (`dist/strudel-browser.js`). The worklet is a `data:` URL, as in Strudel's own vite build.
- Each candidate is rendered in its own `OfflineAudioContext`.
- Gotcha: **AudioWorklet is only exposed in secure contexts**, so the page origin is the intercepted `http://localhost:7357`. Samples are served from disk via `page.route`.
- Commands: see render-poc/README.md, e.g. `node render-browser.mjs --code 's("bd sd hh hh")' --samples samples/uzu-drumkit/strudel.json --out out/drums-browser.wav`.
- Verified output:
  - `note("c3 e3 g3 c4").s("sawtooth").lpf(800).lpenv(4).decay(.2)`: 2.5 s (1 cycle at the default cps of 0.5, plus a 0.5 s tail), onsets every 0.5 s, peak-bin pitches 164.8, 195.6 and 261.5 Hz (E3, G3, C4).
  - `s("bd sd hh hh")` with local uzu-drumkit samples is correct.

### 4.3 Route 2: **Node 22 + node-web-audio-api 2.2.0** (`render-poc/render-node.mjs`)
- This works for both test patterns, plus `.room()`. node-web-audio-api 2.2.0 **requires Node ≥ 22**, so a tarball is used at `/mnt/data/Auralize/ext/node22`. It supports AudioWorklet (Worker-thread based) and OfflineAudioContext with suspend/resume.
- Shims needed (src/install-globals-node.mjs, entry-node.mjs):
  - install the Web Audio globals *before* superdough is evaluated (vowel.mjs, feedbackdelay.mjs and reverb.mjs subclass or patch the globals at import time);
  - keep `window` undefined while the modules load (`signal.mjs`, `dspworklet.mjs` and `@strudel/draw` take DOM paths at import time), and install a stub afterwards for `reverbGen.mjs`'s `window.filterNode = …`;
  - make `addModule` accept `data:` URLs (convert them to `blob:`);
  - add `file://` support to `fetch`;
  - give a spent OfflineAudioContext a no-op `close()`, because `setAudioContext()` calls `close()` on the previous context and OfflineAudioContext has none per spec;
  - stub out the draw methods.
- **Worklet performance is the problem.** Native-node synthesis is very fast, but every AudioWorkletNode costs about 0.1–0.4 s of wall time per second of audio (each render quantum crosses threads). Pre-scheduled worklet voices are alive from t=0, so cost grows with notes × duration: 1 s of supersaw `c3*4` took 1.37 s, 4 s took 11.3 s and 16 s took 233 s.

### 4.4 Measured timings
The machine was **heavily loaded by other agents** (load average 18–25 on 12 threads) throughout. Treat medians as pessimistic and minimums as closer to uncontended. All runs use 48 kHz stereo.

| measurement | browser (Chromium headless shell 1243, Playwright 1.63) | Node + node-web-audio-api |
|---|---|---|
| startup | launch 110–650 ms, plus context, page, bundle and init 519–1072 ms | import and init 360–640 ms (spawn to ready 433–736 ms) |
| 100 × 1 s saw+lpf+env candidates, sequential, one context each | in-page median **15 ms** (min 9; 6.4 with worklets skipped); round trip incl. CDP transfer of 2×48k floats: median 33–43 ms | **median 9 ms (min 4)** when worklet loading is skipped (`worklets:'auto'`); median 168 ms (min 71) if worklets are always loaded (Worker spawn per context) |
| 100 × 1 s supersaw + ladder candidates | in-page median **96 ms** (min 30) | median **1263 ms** (min 791) ✗ |
| 100 × 1 s sample + vowel candidates | in-page median 22 ms (min 10.5) | median 13.8 ms (min 4.8) |
| 100 candidates batched into ONE context (100 s) | saw: 7.1 s render; supersaw: **172 s** ✗ | saw: 7.1 s render ✗ (N=10: 136 ms, 25: 483 ms, 50: 1725 ms, 100: 7117 ms, so quadratic) |
| dense 16-voice pattern, 30 cycles = 61 s, ONE context | 56–64 s (**1.1× real time**) ✗ (session 2, idle) | not re-run |
| same, **chunked** 1 cycle + 2 s tail per context (§4.7) | K=1: 10.1 s (6.1×); K=4: 5.0 s (12.3×); K=8: 4.9 s (12.7×); 2-cycle chunks, K=8: 4.4 s (**14.1×**) | – |
| parallel pages (K = 1, 2, 4, 8), 1 s saw candidates | 67 / 115 / 164 / **190 renders/s** | – |
| parallel pages (K = 1, 2, 4, 8), 1 s supersaw + ladder | 32 / 52 / 72 / **86 renders/s** | – |

**Session 2 re-measurement on an idle machine** (load average < 3; the leftover session-1 jobs were paused with SIGSTOP), browser route [M]:

| measurement | value |
|---|---|
| Chromium launch | median 40 ms (first launch 309 ms) |
| new page + bundle + init | median 162 ms |
| 1 s saw+lpf+env candidate, sequential | in-page median **5.7 ms**; round trip incl. transfer median **14.5 ms** |
| same with `worklets:'auto'` | in-page 5.2 ms; round trip 14.4 ms |
| 1 s supersaw + ladder | in-page 19.5 ms; round trip 29.4 ms |
| 1 s sample + vowel | in-page 5.6 ms; round trip 14.4 ms |
| 4-voice Replicate template (3 band-passed saws + band-passed noise, 1 s), 8 pages, in the CMA-ES loop | ≈ 25 renders/s end to end (incl. Python loss) |

The session-1 numbers in the table above were taken under load average 18–25; the idle numbers are 2–3× better.

- Why batching loses: superdough releases voices in `onended` callbacks (`webAudioTimeout`), which an offline render can't deliver mid-render. Every voice's node chain stays live for the whole render. Worklet voices also return `true` from `process()` before their `begin`. **So render each candidate in its own short context.** For long renders, schedule in chunks (suspend/resume, as `renderPatternAudioInChunks` does).

### 4.5 Determinism
- Every source of randomness in the audio engine is `Math.random`:
  - noise buffers (cached per process; crackle per trigger);
  - the reverb IR;
  - supersaw start phases (in the worklet);
  - wavetable `wtphaserand` (worklet);
  - ZzFX `zrand`;
  - an internal chain id, which doesn't affect the audio.
- Pattern-level randomness (`rand`, `sometimes`, `degrade`, ...) is a deterministic time hash (`core/signal.mjs:258-297`, optional `randSeed`).
- The PoC seeds `Math.random` per render (mulberry32) in the main thread, injects a seeded `Math.random` banner into the worklet bundle, and pre-generates the noise buffers with a fixed seed at init.
- Result so far: **Node route, same code rendered in two separate processes gives bit-identical output** (sawtooth case, max |diff| = 0).
- **Browser route, session 2** [M] (`bench/determinism.mjs`; 2 cycles + 2 s tail; seeded unless stated). Values are max |difference| (SNR):

| sound | same page, repeat | new page | new browser | chunked vs full | unseeded repeat |
|---|---|---|---|---|---|
| saw + lpf env | 0 | 0 | 0 | 3.7e-8 (161 dB) | 0 |
| supersaw | 0 | 0 | 0 | **0.30 (−0.6 dB)** | 0 |
| white noise | 0 | 0 | 0 | 0 | 0 |
| triangle + `room(.6)` | 3e-8 (164 dB) | 3e-8 | 3e-8 | 4.5e-5 (89 dB) | **0.12 (9 dB)** |
| drums (samples) | 0 | 0 | 0 | 0 | 0 |
| saw + `vowel`, **before fix** | **0.072 (29 dB)** | 0.025 (39 dB) | 0.076 (32 dB) | 0.072 (26 dB) | 0.085 (26 dB) |
| saw + `vowel`, after fix | 3e-8 (145 dB) | 3e-8 | 3e-8 | 9e-7 (114 dB) | 3e-8 |

- **Finding: `ended` events break offline determinism.** superdough frees each voice's nodes from `onended` callbacks. During an OfflineAudioContext render, Chromium dispatches those events on the main thread *while rendering continues*, at times that vary between runs. Nodes that keep sounding after their source ends (the `vowel` band-passes have Q 40–140 and ring) are then disconnected at random points. **Fix (in `browser-renderer.mjs`, on by default):** ignore `ended` listeners on `AudioScheduledSourceNode`s inside the render page. All tested sounds then reproduce to ≤ 3e-8. Side effect: ringing tails are kept in full, whereas live playback cuts them when the voice is freed; the difference is confined to post-release ringing.
- **Upstream issue [#2117](https://codeberg.org/uzu/strudel/issues/2117)** (open, 2026-08-28) reports that `renderPatternAudio` output differs in 3.4% of 768 renders of `note("c3 e3 g3 [b3 a3]").s("sine")` under 8-way concurrent load. **Our renderer does not show it:** 400 renders of that pattern on 8 concurrent pages at load average ~24 gave a single output, with and without the `ended` fix (`bench/issue2117.mjs`) [M]. A plain sine has no ringing after release, so the `ended` race cannot explain #2117. Its cause is more likely in `renderPatternAudio` itself, e.g. its suspend/resume chunked scheduling or the reverb-IR race (§4.1), which our renderer avoids [D, unverified]. The `vowel` non-determinism found here is a separate, reproducible issue.
- Supersaw's chunked mismatch is the random start phase of each voice: the worklet's seeded RNG restarts in every new context, so a voice gets different phases in a chunked render than in a full one. Perceptually equivalent, but not sample-identical. A per-voice seed derived from the hap would fix it.
- Unseeded `room` differs because the reverb impulse response is generated with `Math.random`.
- **Consequence for Auralize:** with seeding and the `ended` fix, candidate renders are bit-reproducible, so CMA-ES losses are not noisy and a fitted patch sounds the same when re-rendered.
- **Cross-engine output is NOT identical.** Saw+lpf: SNR 16.5 dB, with Node RMS about 1.4 dB higher (the oscillator band-limiting and normalisation, and possibly the biquad automation rate, differ). Drums: SNR 34.7 dB (decodeAudioData resampling from 44.1 to 48 kHz differs). **So the analysis-by-synthesis renderer must be the same engine Auralize uses for playback.** In practice that means Chromium (Electron) for both.

### 4.7 Chunked rendering for long patterns (session 2)
`render-chunked.mjs`: render each window of `chunk` cycles plus a tail (2 s) in its own context, spread across K pages, and overlap-add. Exact for linear global effects (room, delay) when the tail covers their decay, and for everything else except supersaw phases (§4.5). It turns the quadratic single-context cost into a linear one: a dense 61 s pattern renders in 4.4 s (14× real time) instead of 56 s. Limits: `duck`/compressor-style effects that depend on signal history across chunk boundaries would need longer overlaps, and orbit-level effects must stay linear.

### 4.7b Memory: pages leak ~2 MB per render (session 2) [M]
Rendering each candidate in a fresh OfflineAudioContext leaves memory behind in the page: one renderer process grew from **127 MB to 582 / 886 / 1,160 / 1,422 MB after 150 / 300 / 450 / 600** four-voice renders (`bench/leak.mjs`). With 8 pages this filled the 15 GB laptop and swap within ~4,000 renders, and the first CMA-ES run stalled in swap. **Fix:** `BrowserRenderer` now recycles its page every 100 renders (`recycleEvery`, ~160 ms per restart, sample maps re-registered); peak per-page RSS then stays ≈ 300–450 MB. The Auralize app must do the same in its search worker (a hidden BrowserWindow or utility process that is recycled).

### 4.8 Search-loop throughput and the CMA-ES spike
`render-server.mjs` keeps K pages alive and renders a batch of code strings per request (length-prefixed float32 over stdout). `cmaes_vocal.py` drives it. Results are summarised in [04-sound-matching.md §8](04-sound-matching.md) and PROTOTYPE.md.

### 4.6 supradough (pure-JS alternative, not used for the measurements above)
- `supradough/dough.mjs` is a sample-by-sample JS engine with no Web Audio dependency. `supradough/dough-export.mjs` is an official PoC that renders a pattern to WAV in Node.
- It implements: sine, saw/zaw, supersaw (mono sum), tri, pulse/square, pulze, dust/crackle, impulse, white/pink/brown noise, samples (nearest-neighbour), ADSR, penv, vib, one FM operator, LP/HP/BP TwoPole filters with envelopes, coarse, crush, distort, chorus, pan, and a global delay.
- It does **not** implement: reverb, vowel, wavetables, soundfonts, begin/end/loop, phaser, tremolo, compressor, ladder.
- Its sound differs from superdough (a different filter model, a squared gain curve).
- It would be the fastest deterministic option *only if* Auralize defined its sound as supradough's.

## 5. Programmatic API (embedding)
- **`repl({defaultOutput, getTime, transpiler, onUpdateState, beforeEval, afterEval, editPattern, ...})`** (core/repl.mjs:16) returns `{scheduler, evaluate, evaluateBlock, start, stop, pause, setCps, setPattern, setCode, toggle, state}`.
  - `webaudioRepl(options)` (webaudio.mjs:165) wires it to superdough. `@strudel/web` offers `initStrudel()`, `evaluate(code)` and `hush()`.
  - `evaluate(code, autostart)` transpiles (the `@strudel/transpiler` acorn plugins turn double-quoted strings and backticks into mini-notation `m("…", offset)`, labels into `.p('name')`, `K(...)` into kabelsalat) and evaluates the code in an async function. It returns the stacked Pattern.
  - The PoC uses a never-started repl just to evaluate code (render-core.mjs `evaluateCode`).
- **Tracks, mute and solo**:
  - `name: pattern` labels become `pattern.p('name')`; `$:` labels are anonymous.
  - **Mute**: a label starting or ending with `_` (`_bass:` or `bass_:`) gives silence (repl.mjs `Pattern.prototype.p`).
  - **Solo**: any label with more than one character starting with `S` (e.g. `S$:`, `Sbass:`) solos it. Beware that a label like `Snare:` therefore solos too.
  - **Hot swap**: `evaluate()` re-evaluates everything. `evaluateBlock(code, autostart, {range})` updates only the labelled blocks in range and keeps the others (block-based evaluation; anonymous `$:` isn't allowed there).
  - `all(fn)` and `each(fn)` apply global transforms.
- **Scheduler**: `Cyclist` (core/cyclist.mjs) uses a `zyklus` clock (interval 0.1 s, lookahead about 0.1 s, latency 0.1 s). On each tick it calls `pattern.queryArc(begin, end, {_cps})` and triggers `defaultOutput(hap, deadline, duration, cps, targetTime)` → `superdough(value, t, dur, cps, cycle)`. `NeoCyclist` syncs instances via a SharedWorker.
- **Querying events without audio**: `pattern.queryArc(beginCycle, endCycle, {_cps})` returns `Hap[]`, each with `whole`/`part` (Fraction timespans), `value` (the control object), `context.locations` and `hasOnset()`. `firstCycle()` is also available.
- **Source locations**: yes.
  - The transpiler passes each mini string's offset to `m(str, offset)`. Every leaf atom gets `.withLoc(start, end)` (mini.mjs:150-170, pattern.mjs:575-590), so haps carry `context.locations = [{start, end}]` as absolute character offsets in the code.
  - `repl.state.miniLocations` lists every leaf location, which is what the CodeMirror highlighting uses.
  - The parse is PEG (krill.pegjs), and errors report line numbers.

## 6. Audio input, MIDI, OSC
- **There is no mic or line-in source in superdough.** `getUserMedia` appears only in `getAudioDevices()`, which enumerates *output* devices (superdough.mjs:173-183).
- Kabelsalat's `audioin()` is the input of the effect chain, not a microphone.
- MIDI input: `midin(input)`, which gives CC values as refs, and `midikeys(input)`, which gives notes (midi/midi.mjs:533, 597).
- OSC: `@strudel/osc` sends to SuperDirt through a Node WebSocket→UDP bridge (osc/server.js); `tidal-sniffer.js` also exists.
- Not needed for the record-then-convert workflow (Auralize captures the mic itself with getUserMedia in Electron); not investigated further.

## 7. Next steps / TODO
1. ~~Dense-pattern throughput and parallel scaling~~ done (§4.4, browser route; Node route not re-run because the browser route is the recommendation).
2. ~~Browser determinism~~ done (§4.5), including the `ended` fix.
3. ~~Licences of built-in sources~~ see track 3 §B5.
4. ~~Chunked rendering~~ done (§4.7) with overlap-add rather than suspend/resume.
5. Report the `ended`-during-offline-render issue upstream (Codeberg uzu/strudel), with the minimal `vowel` repro. Also the 3 small bugs in §4.1.
6. Per-voice deterministic seeds for supersaw/wavetable phases.
5. Line refs for chop/slice/striate/fit; verify how continuous signals are sampled per hap.
6. Check whether `duck` and `bmod` (both `webAudioTimeout`-driven) are applied correctly in offline renders. Code analysis suggests they will be late or missing.
