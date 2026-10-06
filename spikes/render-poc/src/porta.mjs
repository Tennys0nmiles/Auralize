// True portamento for Strudel/superdough (Auralize extension; owner 2026-10-06: "we need true portamento as an option").
//
// superdough starts a new voice for every note, so glides between notes were impossible (pitch envelopes only shape a
// single note). Here:
//   pat.portamento(glide)  joins touching notes (each starts exactly where the previous one ends) into ONE event per
//                          legato phrase, carrying the notes' pitch path; a phrase plays on one continuous voice that
//                          glides to each new pitch over `glide` seconds without re-attacking (like a mono synth).
//   porta_sine / porta_triangle / porta_square / porta_sawtooth
//                          the stock superdough synths (same code path: getOscillator, ADSR, filters, FX, vibrato)
//                          plus detune ramps along the phrase's path on the carrier and its FM modulators (so FM
//                          ratios stay harmonic while gliding).
// Notes separated by a rest re-attack as usual. Sounds other than the four basic waves are left unchanged.
// Phrases never span cycles (Auralize writes one bar per cycle; a note held over the bar line uses .clip()).
import { Pattern, Hap, TimeSpan, noteToMidi } from '@strudel/core';
import { registerSound } from 'superdough';
import { getOscillator } from 'superdough/synth.mjs';
import { getADSRValues, getParamADSR, gainNode, releaseAudioNode } from 'superdough/helpers.mjs';

const WAVES = ['sine', 'triangle', 'square', 'sawtooth'];

const midiOf = (v) => {
  const n = v?.note ?? v?.n;
  if (typeof n === 'string') return noteToMidi(n);
  return typeof n === 'number' ? n : null;
};

Pattern.prototype.portamento = function (glide = 0.08) {
  const pat = this;
  return new Pattern((state) => {
    const b = state.span.begin.sam();
    const e = state.span.end.equals(state.span.end.sam()) ? state.span.end : state.span.end.nextSam();
    // query whole cycles, so a phrase is found even when the scheduler asks for a small slice of it
    const haps = pat.query(state.setSpan(new TimeSpan(b, e)));
    const onsets = haps.filter((h) => h.hasOnset()).sort((x, y) => x.whole.begin.sub(y.whole.begin).valueOf());
    const groups = [];
    for (const h of onsets) {
      const g = groups[groups.length - 1];
      const wave = h.value?.s ?? 'triangle';
      const ok = WAVES.includes(wave) && midiOf(h.value) != null;
      if (g && ok && g.ok && g.wave === wave && h.whole.begin.equals(g.haps[g.haps.length - 1].whole.end)) g.haps.push(h);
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
        const path = g.haps.map((h) => [h.whole.begin.sub(first.whole.begin).valueOf() / total, midiOf(h.value) - m0]);
        const value = { ...first.value, s: 'porta_' + g.wave, glidepath: path, glide, clip: total / len };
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

function glideAlong(params, value, t) {
  const path = value.glidepath;
  if (!path || path.length < 2) return;
  const dur = value.duration, g = Math.max(0.005, value.glide ?? 0.08);
  for (const p of params) {
    if (!p) continue;
    p.setValueAtTime(0, t);
    for (let k = 1; k < path.length; k++) {
      const tk = t + path[k][0] * dur, room = (k + 1 < path.length ? path[k + 1][0] * dur + t : t + dur) - tk;
      p.setValueAtTime(path[k - 1][1] * 100, tk);
      p.linearRampToValueAtTime(path[k][1] * 100, tk + Math.min(g, Math.max(0.005, room * 0.9)));
    }
  }
}

export function registerPortamento() {
  for (const w of WAVES) {
    registerSound(
      'porta_' + w,
      (t, value, onended) => {
        // same as superdough's built-in synth sounds (synth.mjs registerSynthSounds), plus glideAlong()
        const [attack, decay, sustain, release] = getADSRValues([value.attack, value.decay, value.sustain, value.release], 'linear', [0.001, 0.05, 0.6, 0.01]);
        const g = gainNode(0.3);
        const v = { ...value };
        delete v.penv; delete v.pattack; delete v.pdecay; delete v.psustain; delete v.prelease; delete v.panchor;   // the glide owns detune
        const sound = getOscillator(w, t, v, () => { releaseAudioNode(g); onended(); });
        const { node: o, nodes, stop, triggerRelease } = sound;
        const oscs = [...(nodes.source || []), ...Object.entries(nodes).filter(([k]) => /^fm_\d+$/.test(k)).flatMap(([, x]) => x)];
        glideAlong(oscs.map((x) => x.detune), value, t);
        const envGain = gainNode(1);
        const node = o.connect(g).connect(envGain);
        const holdEnd = t + value.duration;
        getParamADSR(node.gain, attack, decay, sustain, release, 0, 1, t, holdEnd, 'linear');
        const envEnd = holdEnd + release + 0.01;
        triggerRelease?.(envEnd);
        stop(envEnd);
        return { node, nodes, stop: (endTime) => stop(endTime) };
      },
      { type: 'synth', prebake: true },
    );
  }
}
