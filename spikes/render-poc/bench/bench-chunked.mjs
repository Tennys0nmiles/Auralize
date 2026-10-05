// Chunked vs single-context rendering of the dense benchmark pattern: correctness (SNR) and speed.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { renderChunked, startRenderers } from '../render-chunked.mjs';
import { densePattern } from './candidates.mjs';
const here = path.dirname(fileURLToPath(import.meta.url));
const { chromium } = await import('playwright');
const kit = { map: JSON.parse(fs.readFileSync(path.join(here, '../samples/uzu-drumkit/strudel.json'), 'utf8')), base: 'http://localhost:7357/samples/uzu-drumkit/' };
const cps = 0.5, tail = 2;
const snr = (ref, x) => { let s = 0, e = 0; for (let ch = 0; ch < 2; ch++) { const n = Math.min(ref[ch].length, x[ch].length); for (let i = 0; i < n; i++) { s += ref[ch][i] ** 2; e += (ref[ch][i] - x[ch][i]) ** 2; } } return 10 * Math.log10(s / Math.max(e, 1e-30)); };
const b = await chromium.launch({ headless: true });
const rs = await startRenderers(8, b, kit);
// 1) correctness on 4 cycles (8 s)
const full = await rs[0].render(densePattern, { begin: 0, end: 4, cps, tail, seed: 1 });
for (const chunk of [1, 2]) {
  const c = await renderChunked(rs.slice(0, 1), densePattern, { cycles: 4, cps, chunk, tail, seed: 1 });
  console.log(JSON.stringify({ test: 'snr-vs-full', cycles: 4, chunk, fullMs: Math.round(full.timings.totalMs), chunkedMs: Math.round(c.ms), snrDb: +snr(full.channels, c.channels).toFixed(1) }));
}
// 2) speed on 30 cycles (61 s of audio)
for (const [K, chunk] of [[1, 1], [4, 1], [8, 1], [8, 2]]) {
  const c = await renderChunked(rs.slice(0, K), densePattern, { cycles: 30, cps, chunk, tail, seed: 1 });
  console.log(JSON.stringify({ test: 'speed', cycles: 30, audioSeconds: +c.seconds.toFixed(1), K, chunk, ms: Math.round(c.ms), realtimeFactor: +(c.seconds / (c.ms / 1000)).toFixed(1) }));
}
await Promise.all(rs.map((r) => r.close()));
await b.close();
