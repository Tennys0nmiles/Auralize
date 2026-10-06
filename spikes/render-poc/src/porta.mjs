// True portamento for Strudel/superdough (Auralize extension; owner 2026-10-06: "we need true portamento as an option").
//
// superdough starts a new voice for every note, so glides between notes were impossible (pitch envelopes only shape a
// single note). Here:
//   pat.portamento(glide, bars=1)  [with an optional per-note .glide("...") pattern: seconds, 0 = re-attack]
//                          joins touching notes (each starts where the previous one stops sounding) into ONE event per
//                          legato phrase, carrying the notes' pitch path; a phrase plays on one continuous voice that
//                          glides to each new pitch over `glide` seconds without re-attacking (like a mono synth).
//   sine / triangle / square / sawtooth (also as porta_*): re-registered with the stock superdough synth code, unchanged
//                          for ordinary notes (renders are sample-identical), so .portamento() may come before or after
//                          .s(). A phrase event uses the same code path (getOscillator, ADSR, filters, FX, vibrato)
//                          plus exponential frequency ramps along the phrase's path on the carrier and its FM
//                          modulators, with the FM depth scaled along (FM ratios and index, i.e. timbre, stay the same
//                          while gliding). The phrase's first note keeps its pitch envelope; later notes don't retrigger.
// Notes separated by a rest (or played shorter with clip < 1) re-attack as usual. Sounds other than the four basic
// waves are left unchanged. pat.portamento(glide, bars): phrases cross bar lines inside fixed blocks of `bars` cycles
// (Auralize writes one bar per cycle and passes the take's length; a note held over a bar line uses .clip()).
import { Pattern, Hap, TimeSpan, noteToMidi, registerControl } from '@strudel/core';
import { registerSound } from 'superdough';
import { getOscillator } from 'superdough/synth.mjs';
import { getADSRValues, getParamADSR, gainNode, releaseAudioNode } from 'superdough/helpers.mjs';

const WAVES = ['sine', 'triangle', 'square', 'sawtooth'];
registerControl('glide');   // per-note glide time in seconds for .portamento() (0 = re-attack); not an upstream control

const midiOf = (v) => {
  const n = v?.note ?? v?.n;
  if (typeof n === 'string') return noteToMidi(n);
  return typeof n === 'number' ? n : null;
};

Pattern.prototype.portamento = function (glide = 0.08, bars = 1) {
  // bars: phrases may continue across bar lines inside blocks of this many cycles (Auralize: the take's length, so a
  // legato line glides over its bar lines but a loop restarts with a fresh note). Blocks are fixed (cycle 0, n, 2n, ...),
  // so every query of a block, however the scheduler slices time, finds the same phrases.
  const pat = this;
  const n = Math.max(1, Math.round(Number(bars) || 1));
  const EPS = 1 / 64;   // cycles; clip values are written with 4 digits
  return new Pattern((state) => {
    const b = state.span.begin.sam();
    const e = state.span.end.equals(state.span.end.sam()) ? state.span.end : state.span.end.nextSam();
    const lo = b.sub(((b.valueOf() % n) + n) % n);
    const hi = lo.add(Math.ceil(e.sub(lo).valueOf() / n) * n);
    const haps = pat.query(state.setSpan(new TimeSpan(lo, hi)));
    const onsets = haps.filter((h) => h.hasOnset()).sort((x, y) => x.whole.begin.sub(y.whole.begin).valueOf());
    const groups = [];
    for (const h of onsets) {
      const g = groups[groups.length - 1];
      const wave = h.value?.s;   // may still be unset here if .s() comes later in the chain
      const ok = (wave === undefined || WAVES.includes(wave) || WAVES.includes(String(wave).replace('porta_', ''))) && midiOf(h.value) != null;
      // a note with glide 0 (per-note .glide pattern) re-attacks instead of gliding in
      const glides = h.value?.glide === undefined || h.value.glide > 0;
      let touches = false;
      if (g) {   // starts after the previous note's onset, no later than where it stops sounding (its clip included)
        const prev = g.haps[g.haps.length - 1];
        const t = h.whole.begin.valueOf(), p0 = prev.whole.begin.valueOf();
        touches = t > p0 && t <= p0 + prev.duration.valueOf() + EPS && Math.floor(t / n) === Math.floor(p0 / n);   // never across a block boundary
      }
      if (g && ok && g.ok && glides && g.wave === wave && touches) g.haps.push(h);
      else groups.push({ haps: [h], ok, wave });
    }
    const out = [];
    for (const g of groups) {
      let hap = g.haps[0];
      if (g.haps.length > 1) {
        const first = g.haps[0], last = g.haps[g.haps.length - 1];
        const whole = new TimeSpan(first.whole.begin, last.whole.end);
        const len = whole.end.sub(whole.begin).valueOf();
        const ext = last.duration.valueOf() - last.whole.end.sub(last.whole.begin).valueOf(); // a held last note (clip)
        const total = len + Math.max(0, ext);
        const m0 = midiOf(first.value);
        // [time fraction, semitones from the first note, glide seconds into this note]
        const path = g.haps.map((h) => [h.whole.begin.sub(first.whole.begin).valueOf() / total, midiOf(h.value) - m0, h.value?.glide ?? glide]);
        const value = { ...first.value, glidepath: path, glide, clip: total / len };
        if (last.value?.release !== undefined) value.release = last.value.release;   // the phrase ends as its last note does
        hap = new Hap(whole, whole, value, first.context);
      }
      if (hap.whole.begin.gte(state.span.begin) && hap.whole.begin.lt(state.span.end)) {
        const part = hap.whole.intersection(state.span) ?? hap.whole;
        out.push(new Hap(hap.whole, part, hap.value, hap.context));
      }
    }
    return out;
  });
};

function glideAlong(targets, value, t) {
  // targets: [[AudioParam, kind]]; 'pitch' params (carrier and FM modulator frequencies) glide exponentially, 'depth'
  // params (FM amount) scale with them, so the FM index (timbre) stays the same while the pitch moves
  const path = value.glidepath;
  if (!path || path.length < 2) return;
  const dur = value.duration, g = Math.max(0.005, value.glide ?? 0.08);
  for (const [p, kind] of targets) {
    if (!p) continue;
    const base = p.value;
    if (!base || !isFinite(base)) continue;
    const at = (st) => base * Math.pow(2, st / 12);
    p.setValueAtTime(base, t);
    for (let k = 1; k < path.length; k++) {
      const tk = t + path[k][0] * dur, room = (k + 1 < path.length ? path[k + 1][0] * dur + t : t + dur) - tk;
      const gk = Math.max(0.005, path[k][2] ?? g), end = tk + Math.min(gk, Math.max(0.005, room * 0.9));
      p.setValueAtTime(at(path[k - 1][1]), tk);
      if (kind === 'pitch' && base > 0) p.exponentialRampToValueAtTime(at(path[k][1]), end);
      else p.linearRampToValueAtTime(at(path[k][1]), end);
    }
  }
}

function makeTrigger(w) {
  // exactly superdough's built-in synth sound (synth.mjs registerSynthSounds) when the hap has no glide path; with one
  // (a .portamento() phrase) the frequencies follow the path. The pitch envelope and vibrato (both on detune) are kept,
  // so a phrase starts like a normal note and later notes don't re-trigger it (a mono synth in legato mode).
  return (t, value, onended) => {
    const [attack, decay, sustain, release] = getADSRValues([value.attack, value.decay, value.sustain, value.release], 'linear', [0.001, 0.05, 0.6, 0.01]);
    const g = gainNode(0.3);
    const sound = getOscillator(w, t, value, () => { releaseAudioNode(g); onended(); });
    const { node: o, nodes, stop, triggerRelease } = sound;
    if (value.glidepath) {
      const targets = [...(nodes.source || []).map((x) => [x.frequency, 'pitch'])];
      for (const [k, xs] of Object.entries(nodes)) {
        if (/^fm_\d+$/.test(k)) for (const x of xs) targets.push([x.frequency, 'pitch']);
        if (/^fm_\d+_gain$/.test(k)) for (const x of xs) targets.push([x.gain, 'depth']);
      }
      glideAlong(targets, value, t);
    }
    const { duration } = value;
    const envGain = gainNode(1);
    const node = o.connect(g).connect(envGain);
    const holdEnd = t + duration;
    getParamADSR(node.gain, attack, decay, sustain, release, 0, 1, t, holdEnd, 'linear');
    const envEnd = holdEnd + release + 0.01;
    triggerRelease?.(envEnd);
    stop(envEnd);
    return { node, nodes, stop: (endTime) => { stop(endTime); } };
  };
}

export function registerPortamento() {
  for (const w of WAVES) {
    const trig = makeTrigger(w);
    registerSound(w, trig, { type: 'synth', prebake: true });              // the stock names, so method order doesn't matter
    registerSound('porta_' + w, trig, { type: 'synth', prebake: true });
  }
}
