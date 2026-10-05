// Candidate generators for the benchmarks: "one-second one-note" renders as an
// analysis-by-synthesis loop would produce them (parameters vary per candidate).
const notes = ['c3', 'd3', 'e3', 'f3', 'g3', 'a3', 'b3', 'c4', 'd4', 'e4', 'f4', 'g4'];

// A: native Web Audio nodes only (OscillatorNode, BiquadFilterNode, GainNode automation)
export const sawCandidate = (i) =>
  `note("${notes[i % 12]}").s("sawtooth").lpf(${400 + ((i * 37) % 3000)}).lpenv(${(i % 5) + 1}).decay(${(0.1 + (i % 7) * 0.05).toFixed(2)}).sustain(.3).release(.1).clip(.8)`;

// B: AudioWorklet-based oscillator (supersaw) + ladder filter (also a worklet)
export const supersawCandidate = (i) =>
  `note("${notes[i % 12]}").s("supersaw").detune(${(0.1 + (i % 5) * 0.05).toFixed(2)}).lpf(${600 + ((i * 53) % 2500)}).ftype("ladder").decay(.3).sustain(.4).release(.1).clip(.8)`;

// C: sample playback (local uzu-drumkit) with a vowel formant filter
export const sampleCandidate = (i) => `s("${['bd', 'sd', 'hh', 'cp'][i % 4]}").speed(${(0.8 + (i % 5) * 0.1).toFixed(2)}).vowel("${'aeiou'[i % 5]}")`;

// A dense ~16-voice pattern for throughput tests (per cycle: 8 saw notes, 4 supersaw chord tones,
// 16 hats, 4 kicks, 2 snares)
export const densePattern = `stack(
  note("c3 e3 g3 b3 c4 b3 g3 e3").s("sawtooth").lpf(1200).lpenv(3).decay(.2).sustain(.2),
  note("<[c2,g2,eb3,bb3] [ab1,eb2,c3,g3]>").s("supersaw").lpf(600).release(.3),
  s("hh*16").gain(.5), s("bd*4"), s("~ sd ~ sd")
).room(.3)`;
