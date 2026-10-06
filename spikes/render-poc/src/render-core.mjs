// Engine-agnostic offline renderer for Strudel code, built from the Strudel repo sources.
// Works against whatever Web Audio implementation is installed globally:
//   - headless Chromium (Playwright)  -> native Web Audio + AudioWorklet
//   - Node + node-web-audio-api       -> Rust Web Audio implementation (see entry-node.mjs)
//
// It follows the logic of renderPatternAudio() in packages/webaudio/webaudio.mjs (HEAD), but
//   * returns the rendered channels instead of triggering a browser download,
//   * passes the hap onset in *cycles* as superdough's 5th argument (as the live webaudioOutput
//     does; renderPatternAudio passes seconds there, which skews LFO phase when cps != 1),
//   * waits for asynchronously generated reverb impulse responses before rendering,
//   * reseeds Math.random per render for reproducibility.
import * as core from '@strudel/core';
import { evalScope, repl as createRepl, silence } from '@strudel/core';
import * as mini from '@strudel/mini';
import * as tonal from '@strudel/tonal';
import { transpiler } from '@strudel/transpiler';
import * as webaudio from '@strudel/webaudio';
import {
  superdough,
  setAudioContext,
  setSuperdoughAudioController,
  loadWorklets,
  registerSynthSounds,
  registerZZFXSounds,
  samples,
  setLogger,
  resetGlobalEffects,
  initAudio,
  resetSeenKeys,
  setMaxPolyphony,
} from '@strudel/webaudio';
import { SuperdoughAudioController } from 'superdough/superdoughoutput.mjs';
import { getNoiseBuffer } from 'superdough/noise.mjs';
import { installSeededRandom } from './seed.mjs';
import { registerSoundfonts, setSoundfontUrl } from '@strudel/soundfonts';
import { registerPortamento } from './porta.mjs';   // Auralize: true portamento (.portamento(), porta_* synths)
import { setTarget, scoreSamples, targetLength, hasTarget, stftMag, decimate2, featuresOf } from './score.mjs';
export { setTarget, scoreSamples, targetLength, hasTarget, stftMag };
const nativeRandom = Math.random;

export { core, mini, tonal, webaudio, samples };

let logs = [];
let quiet = true;
export function setQuiet(q) {
  quiet = q;
}
export function getLogs() {
  return logs;
}

// ---- reverb IR tracking ------------------------------------------------------------------
// superdough generates the reverb impulse response asynchronously (reverbGen.mjs renders a
// lowpass sweep in a nested OfflineAudioContext and assigns convolver.buffer in oncomplete).
// If the main render starts before that, the reverb is silent for the first block(s).
const pendingIRs = new Set();
function findSetter(obj, prop) {
  let p = obj;
  while (p) {
    const d = Object.getOwnPropertyDescriptor(p, prop);
    if (d?.set) return d;
    p = Object.getPrototypeOf(p);
  }
}
function patchReverb() {
  const proto = globalThis.BaseAudioContext.prototype;
  if (proto.__auralizePatched) return;
  const origCreate = proto.createReverb;
  if (!origCreate) throw new Error('superdough reverb.mjs did not install createReverb');
  proto.createReverb = function (...args) {
    // create the convolver first, then intercept buffer assignment before generate() runs
    const origCreateConvolver = this.createConvolver;
    const ctx = this;
    this.createConvolver = function () {
      const conv = origCreateConvolver.call(ctx);
      const desc = findSetter(conv, 'buffer');
      let current = null;
      Object.defineProperty(conv, 'buffer', {
        configurable: true,
        get: () => current,
        set: (v) => {
          current = v;
          desc.set.call(conv, v);
          pendingIRs.delete(conv);
        },
      });
      // wrap generate (assigned by createReverb right after createConvolver returns)
      let gen;
      Object.defineProperty(conv, 'generate', {
        configurable: true,
        get: () => gen,
        set: (fn) => {
          gen = (...a) => {
            pendingIRs.add(conv);
            return fn(...a);
          };
        },
      });
      return conv;
    };
    try {
      return origCreate.apply(this, args);
    } finally {
      this.createConvolver = origCreateConvolver;
    }
  };
  proto.__auralizePatched = true;
}
async function waitForIRs(timeoutMs = 5000) {
  const t0 = Date.now();
  while (pendingIRs.size && Date.now() - t0 < timeoutMs) {
    await new Promise((r) => setTimeout(r, 1));
  }
  if (pendingIRs.size) throw new Error('reverb IR generation timed out');
}

// superdough's setAudioContext() calls previous.close() unless previous.state === 'closed'.
// OfflineAudioContext has no close() (per spec), so give it a no-op before switching.
let currentCtx;
function switchContext(ctx) {
  if (currentCtx && typeof currentCtx.close !== 'function') currentCtx.close = () => Promise.resolve();
  setAudioContext(ctx);
  currentCtx = ctx;
}

// ---- init ----------------------------------------------------------------------------------
let initialized;
let evalRepl;
export async function init({ sampleRate = 48000, seed = 1, log = false } = {}) {
  if (initialized) return initialized;
  quiet = !log;
  initialized = (async () => {
    setLogger((...args) => {
      logs.push(args[0]);
      if (!quiet) console.log(...args);
    });
    await evalScope(core, mini, tonal, webaudio, { samples });
    registerSynthSounds();
    registerPortamento();
    registerZZFXSounds();
    // General MIDI soundfonts (gm_*), served locally (vendored FluidR3/GeneralUserGS files under ./soundfonts)
    registerSoundfonts();
    if (typeof location !== 'undefined' && location.origin) setSoundfontUrl(`${location.origin}/soundfonts`);
    patchReverb();
    // A repl instance is only used to evaluate code the way the Strudel REPL does
    // ($: labels, _$: mute, S$: solo, setcps/setcpm, all/each). Its scheduler is never started.
    evalRepl = createRepl({
      defaultOutput: () => {},
      getTime: () => 0,
      transpiler,
    });
    // Pre-generate the cached noise buffers (white/pink/brown) with a fixed seed so that every
    // render in this process (and in every other process) uses identical noise.
    installSeededRandom(0xc0ffee);
    const warm = new OfflineAudioContext(2, 128, sampleRate);
    switchContext(warm);
    for (const type of ['white', 'pink', 'brown']) getNoiseBuffer(type, 0.03);
    return { sampleRate, seed };
  })();
  return initialized;
}

// Evaluate Strudel REPL code -> { pattern, cps, meta }
export async function evaluateCode(code) {
  await init();
  const pattern = await evalRepl.evaluate(code, false);
  if (!pattern) {
    throw evalRepl.state.evalError ?? new Error('evaluation failed');
  }
  return { pattern, cps: evalRepl.scheduler.cps, miniLocations: evalRepl.state.miniLocations };
}

// Query haps (no audio) - useful for timelines
export function queryHaps(pattern, begin, end, cps = 0.5) {
  return pattern.queryArc(begin, end, { _cps: cps });
}

// ---- render ----------------------------------------------------------------------------------
// Which hap values need superdough's AudioWorklets (see superdough.mjs / synth.mjs / helpers.mjs).
const WORKLET_SOUNDS = new Set(['supersaw', 'pulse', 'bytebeat']);
const WORKLET_KEYS = [
  'coarse', 'crush', 'shape', 'distort', 'djf', 'phaserrate', 'tremolo', 'tremolosync', 'lfo', 'env',
  'stretch', 'transient', 'workletSrc', 'pwrate', 'pwsweep',
  'lprate', 'lpsync', 'lpdepth', 'lpdepthfrequency', 'lpshape', 'lpdc', 'lpskew',
  'hprate', 'hpsync', 'hpdepth', 'hpdepthfrequency', 'hpshape', 'hpdc', 'hpskew',
  'bprate', 'bpsync', 'bpdepth', 'bpdepthfrequency', 'bpshape', 'bpdc', 'bpskew',
];
function needsWorklets(v) {
  if (!v || typeof v !== 'object') return false;
  const s = String(v.bank ? `${v.bank}_${v.s}` : (v.s ?? ''));
  if (WORKLET_SOUNDS.has(s) || s.startsWith('wt_') || s.startsWith('dough')) return true;
  if (v.ftype === 'ladder' || v.ftype === 1) return true;
  if (WORKLET_KEYS.some((k) => v[k] !== undefined)) return true;
  return (v.FX ?? []).some(needsWorklets);
}

// Renders [begin, end) cycles of `pattern` (+ tail seconds) and returns planar Float32 channels.
// options.batch: list of {pattern, at, begin, end, cps, orbit} to render several independent
//   candidates into ONE OfflineAudioContext (amortises context + worklet setup); `at` in seconds.
// options.worklets: 'always' (default, like strudel.cc) | 'auto' (skip AudioWorklet loading when
//   no hap needs one) | 'never'.
export async function renderPattern(
  pattern,
  { cps = 0.5, begin = 0, end = 1, tail = 0.5, sampleRate = 48000, seed = 1, channels = 2, batch, worklets = 'always', maxPolyphony = 128 } = {},
) {
  await init({ sampleRate });
  const tStart = performance.now();
  const items = batch ?? [{ pattern, at: 0, begin, end, cps }];
  const totalSeconds = Math.max(...items.map((it) => it.at + ((it.end ?? end) - (it.begin ?? begin)) / (it.cps ?? cps))) + tail;
  const length = Math.ceil(totalSeconds * sampleRate);

  // query everything first (pure, no audio)
  const events = [];
  for (const it of items) {
    const b = it.begin ?? begin;
    const e = it.end ?? end;
    const c = it.cps ?? cps;
    const haps = it.pattern
      .queryArc(b, e, { _cps: c })
      .filter((h) => h.hasOnset())
      .sort((x, y) => x.whole.begin.valueOf() - y.whole.begin.valueOf());
    for (const hap of haps) {
      hap.ensureObjectValue();
      const value = it.orbit != null ? { ...hap.value, orbit: it.orbit } : hap.value;
      events.push({ value, onset: it.at + (hap.whole.begin.valueOf() - b) / c, dur: hap.duration / c, cps: c, cycle: hap.whole.begin.valueOf() });
    }
  }
  events.sort((x, y) => x.onset - y.onset);
  const useWorklets = worklets === 'always' || (worklets === 'auto' && events.some((ev) => needsWorklets(ev.value)));
  const useKabel = events.some((ev) => ev.value.workletSrc !== undefined || (ev.value.FX ?? []).some((f) => f.workletSrc !== undefined));

  // seed: null leaves the main thread unseeded (native Math.random); the worklet bundle is seeded at build time
  if (seed == null) Math.random = nativeRandom;
  else installSeededRandom(seed);
  const ctx = new OfflineAudioContext(channels, length, sampleRate);
  switchContext(ctx);
  setSuperdoughAudioController(new SuperdoughAudioController(ctx));
  if (useKabel) {
    // initAudio() also loads the worklets and initialises kabelsalat (needed for K(...)).
    await initAudio({ maxPolyphony, multiChannelOrbits: false });
  } else {
    resetSeenKeys(); // wavetables must be re-sent to the new context's worklet scope
    setMaxPolyphony(maxPolyphony);
    if (useWorklets) await loadWorklets();
  }
  const tCtx = performance.now();

  for (const ev of events) {
    await superdough(ev.value, ev.onset, ev.dur, ev.cps, ev.cycle);
  }
  await waitForIRs();
  const tSched = performance.now();

  const buffer = await ctx.startRendering();
  const tRender = performance.now();
  const out = [];
  for (let ch = 0; ch < buffer.numberOfChannels; ch++) {
    const data = new Float32Array(buffer.length);
    buffer.copyFromChannel(data, ch);
    out.push(data);
  }
  resetGlobalEffects();
  return {
    channels: out,
    sampleRate,
    seconds: totalSeconds,
    numHaps: events.length,
    worklets: useWorklets,
    timings: {
      setupMs: tCtx - tStart,
      scheduleMs: tSched - tCtx,
      renderMs: tRender - tSched,
      totalMs: tRender - tStart,
    },
  };
}

// Convenience: evaluate REPL code then render `cycles` cycles from 0.
export async function renderCode(code, opts = {}) {
  const t0 = performance.now();
  const { pattern, cps } = await evaluateCode(code);
  const evalMs = performance.now() - t0;
  const c = opts.cps ?? cps;
  const r = await renderPattern(pattern, { ...opts, cps: c, begin: opts.begin ?? 0, end: opts.end ?? opts.cycles ?? 1 });
  r.timings.evalMs = evalMs;
  return r;
}

// Batch: evaluate N code strings and render them back-to-back into one OfflineAudioContext.
// Each candidate gets a `slot` of seconds; returns r.items[i] = [left, right] slices.
// Use isolateOrbits=true when candidates use orbit effects (room/delay) so they don't share them.
export async function renderCodeBatch(codes, { slot = 1, cycles = 1, cps, isolateOrbits = false, ...opts } = {}) {
  const t0 = performance.now();
  const items = [];
  for (let i = 0; i < codes.length; i++) {
    const { pattern, cps: c } = await evaluateCode(codes[i]);
    items.push({ pattern, at: i * slot, begin: 0, end: cycles, cps: cps ?? c, orbit: isolateOrbits ? 1000 + i : undefined });
  }
  const evalMs = performance.now() - t0;
  const r = await renderPattern(null, { tail: 0, ...opts, batch: items });
  const n = Math.round(slot * r.sampleRate);
  r.items = items.map((_, i) => r.channels.map((ch) => ch.slice(i * n, (i + 1) * n)));
  r.timings.evalMs = evalMs;
  return r;
}

// ---- pipelined render + score (session 3, Step A) ---------------------------------------------
// Schedules a one-cycle pattern into its own OfflineAudioContext and starts rendering; returns the
// rendering promise without awaiting it, so the caller can score the previous candidate on the main
// thread while the audio thread renders this one. Each context gets its own controller, which is
// reset explicitly after its render (the global resetGlobalEffects() would hit the newest one).
async function launchPattern(pattern, { cps = 0.5, begin = 0, end = 1, tail = 0.05, sampleRate = 24000, seed = 1, channels = 2, worklets = 'auto', maxPolyphony = 128 } = {}) {
  await init({ sampleRate });
  const length = Math.ceil(((end - begin) / cps + tail) * sampleRate);
  const haps = pattern.queryArc(begin, end, { _cps: cps }).filter((h) => h.hasOnset()).sort((x, y) => x.whole.begin.valueOf() - y.whole.begin.valueOf());
  const events = haps.map((hap) => {
    hap.ensureObjectValue();
    return { value: hap.value, onset: (hap.whole.begin.valueOf() - begin) / cps, dur: hap.duration / cps, cps, cycle: hap.whole.begin.valueOf() };
  });
  const useWorklets = worklets === 'always' || (worklets === 'auto' && events.some((ev) => needsWorklets(ev.value)));
  if (seed == null) Math.random = nativeRandom;
  else installSeededRandom(seed);
  const ctx = new OfflineAudioContext(channels, length, sampleRate);
  switchContext(ctx);
  const ctl = new SuperdoughAudioController(ctx);
  setSuperdoughAudioController(ctl);
  resetSeenKeys();
  setMaxPolyphony(maxPolyphony);
  if (useWorklets) await loadWorklets();
  for (const ev of events) await superdough(ev.value, ev.onset, ev.dur, ev.cps, ev.cycle);
  await waitForIRs();
  return { p: ctx.startRendering(), ctl, length };
}

function b64f32(f32) {
  const u8 = new Uint8Array(f32.buffer, f32.byteOffset, f32.byteLength);
  let s = '';
  for (let i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000));
  return btoa(s);
}
export function b64ToF32(b64) {
  const bin = atob(b64), u8 = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
  return new Float32Array(u8.buffer);
}
// Score raw audio (base64 float32 at the target's rate) against a cached target, e.g. a 48 kHz
// re-render resampled to 24 kHz, so final checks use the same feature definitions as the search.
export function scoreAudioB64(id, b64, opts = {}) {
  const s = scoreSamples(id, Float64Array.from(b64ToF32(b64)), opts);
  return { loss: s.loss, parts: s.parts, sc: s.sc, logl1: s.logl1 };
}
// Raw feature tracks (same definitions as the loss) for analysis, e.g. building a user's calibration profile.
export function featuresB64(b64, sr = 24000) {
  const x = Float64Array.from(b64ToF32(b64));
  const F = featuresOf(x, x.length, sr);
  const arr = (a) => Array.from(a, (v) => (Number.isNaN(v) ? null : +v.toFixed(5)));
  return { attack: F.attack, loud: arr(F.loud), cent: arr(F.cent), lflat: arr(F.lflat), pw: arr(F.pw), f0c: arr(F.f0c), alpha: arr(F.alpha) };
}
export { dropTarget } from './score.mjs';
export function setTargetB64(id, b64, opts) {
  return setTarget(id, Float64Array.from(b64ToF32(b64)), opts);
}

// Render and score `codes` against cached target `id`. Returns per code {loss, sc, logl1}
// (+ residual: base64 float32, + audio: base64 float32 left channel when requested).
export async function scoreCodes(id, codes, { cps, tail = 0.05, seed = 1, residual = false, audio = false, sampleRate = 24000, pipeline = true, targetRate = 24000 } = {}) {
  if (!hasTarget(id)) throw new Error(`unknown target ${id}`);
  const decimateBy = Math.round(sampleRate / targetRate);
  const t0 = performance.now();
  const tm = { evalMs: 0, launchMs: 0, waitMs: 0 };
  const launch = async (code) => {
    try {
      const a = performance.now();
      const { pattern, cps: c0 } = await evaluateCode(code);
      const b = performance.now();
      const r = await launchPattern(pattern, { cps: cps ?? c0, tail, sampleRate, seed });
      tm.evalMs += b - a; tm.launchMs += performance.now() - b;
      return r;
    } catch (e) {
      return { error: String(e?.message ?? e) };
    }
  };
  const out = [];
  let scoreMs = 0;
  let cur = await launch(codes[0]);
  for (let i = 0; i < codes.length; i++) {
    let buf = null, err = cur.error;
    if (!err) {
      const w = performance.now();
      try { buf = await cur.p; } catch (e) { err = String(e?.message ?? e); }
      tm.waitMs += performance.now() - w;
      try { cur.ctl.reset(); } catch {}
    }
    const nextP = i + 1 < codes.length ? (pipeline ? launch(codes[i + 1]) : null) : null;
    const next = pipeline ? (nextP ? await nextP : null) : null;
    if (buf) {
      const ts = performance.now();
      const x = buf.getChannelData(0);
      // rendered at 2x the target rate (48 kHz playback rate) -> decimate to the target's 24 kHz features
      const xs = decimateBy === 2 ? decimate2(x) : x;
      const s = scoreSamples(id, xs, { residual });
      scoreMs += performance.now() - ts;
      const r = { loss: s.loss, sc: s.sc, logl1: s.logl1, parts: s.parts };
      if (residual) r.residual = b64f32(s.residual);
      if (audio) r.audio = b64f32(x);
      out.push(r);
    } else out.push({ loss: 1e9, error: err });
    cur = pipeline ? next : (i + 1 < codes.length ? await launch(codes[i + 1]) : null);
  }
  return { results: out, ms: performance.now() - t0, scoreMs, ...tm };
}

export { silence };
