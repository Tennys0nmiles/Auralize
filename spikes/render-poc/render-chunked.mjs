// Chunked offline rendering: render each window of `chunk` cycles (+ `tail` seconds for releases,
// delay and reverb) in its own OfflineAudioContext, spread over K pages, then overlap-add.
// Works around superdough keeping every voice alive for the whole offline render (onended never
// fires mid-render), which makes one long render cost O(voices x duration).
// Exact for linear, time-invariant global effects (room, delay) as long as `tail` covers their
// decay; per-render seeding keeps noise and reverb IRs identical across chunks.
import { BrowserRenderer } from './browser-renderer.mjs';

export async function renderChunked(renderers, code, { cycles, cps, chunk = 1, tail = 2, sampleRate = 48000, seed = 1, samples } = {}) {
  const n = Math.ceil(cycles / chunk);
  const chunkSec = chunk / cps;
  const total = Math.ceil((cycles / cps + tail) * sampleRate);
  const out = [new Float32Array(total), new Float32Array(total)];
  let next = 0;
  const t0 = performance.now();
  await Promise.all(
    renderers.map(async (r) => {
      while (next < n) {
        const i = next++;
        const begin = i * chunk;
        const end = Math.min(cycles, begin + chunk);
        const res = await r.render(code, { begin, end, cps, tail, seed, worklets: 'always' });
        const off = Math.round(i * chunkSec * sampleRate);
        for (let ch = 0; ch < 2; ch++) {
          const src = res.channels[ch];
          const dst = out[ch];
          const m = Math.min(src.length, total - off);
          for (let k = 0; k < m; k++) dst[off + k] += src[k];
        }
      }
    }),
  );
  return { channels: out, seconds: total / sampleRate, ms: performance.now() - t0, chunks: n };
}

export async function startRenderers(K, browser, kit) {
  return Promise.all(
    Array.from({ length: K }, async () => {
      const r = await new BrowserRenderer({ browser }).start();
      if (kit) await r.samples(kit.map, kit.base);
      return r;
    }),
  );
}
