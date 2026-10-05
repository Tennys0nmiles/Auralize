// Seeded replacement for Math.random (mulberry32).
// superdough uses Math.random for: noise buffers (white/pink/brown/crackle), the generated
// reverb impulse response, supersaw start phases (worklet), wavetable phaserand (worklet),
// zzfx `zrand`, and an internal chain id. Seeding it makes renders bit-reproducible.
export function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function installSeededRandom(seed = 1) {
  Math.random = mulberry32(seed);
}

// Source text injected at the top of the AudioWorklet bundle so that random numbers used
// inside AudioWorkletProcessors (supersaw phases, wavetable phase randomisation, kabelsalat
// noise ugens) are also reproducible. Each AudioContext gets a fresh worklet global scope,
// so the sequence restarts for every render.
export const workletSeedBanner = `(()=>{let a=0x2545f491>>>0;Math.random=function(){a=(a+0x6d2b79f5)>>>0;let t=a;t=Math.imul(t^(t>>>15),t|1);t^=t+Math.imul(t^(t>>>7),t|61);return((t^(t>>>14))>>>0)/4294967296;};})();`;
