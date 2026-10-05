// Determinism of the browser route: same page, new page, new browser, chunked vs full, and unseeded.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { BrowserRenderer } from '../browser-renderer.mjs';
import { renderChunked } from '../render-chunked.mjs';
const here = path.dirname(fileURLToPath(import.meta.url));
const { chromium } = await import('playwright');
const kit = { map: JSON.parse(fs.readFileSync(path.join(here, '../samples/uzu-drumkit/strudel.json'), 'utf8')), base: 'http://localhost:7357/samples/uzu-drumkit/' };
const P = {
  saw: 'note("c3 e3 g3 c4").s("sawtooth").lpf(800).lpenv(4).decay(.2)',
  supersaw: 'note("c3 g3").s("supersaw").lpf(2000)',
  noise: 's("white*4").decay(.1).sustain(0)',
  room: 'note("c3 e3").s("triangle").room(.6)',
  drums: 's("bd sd hh hh")',
  vowel: 'note("c3 e3").s("sawtooth").vowel("<a o>")',
};
const opts = { begin: 0, end: 2, cps: 0.5, tail: 2 };
const cmp = (a, b) => { let s = 0, e = 0, m = 0; for (let ch = 0; ch < 2; ch++) { const n = Math.min(a[ch].length, b[ch].length); for (let i = 0; i < n; i++) { const d = a[ch][i] - b[ch][i]; s += a[ch][i] ** 2; e += d * d; if (Math.abs(d) > m) m = Math.abs(d); } } return { maxAbsDiff: +m.toExponential(2), snrDb: e === 0 ? 'inf' : +(10 * Math.log10(s / e)).toFixed(1) }; };
const start = async (b) => { const r = await new BrowserRenderer({ browser: b }).start(); await r.samples(kit.map, kit.base); return r; };
const b1 = await chromium.launch({ headless: true });
const r1 = await start(b1), r2 = await start(b1);
const b2 = await chromium.launch({ headless: true });
const r3 = await start(b2);
for (const [name, code] of Object.entries(P)) {
  const a = await r1.render(code, { ...opts, seed: 1 });
  const same = await r1.render(code, { ...opts, seed: 1 });
  const page = await r2.render(code, { ...opts, seed: 1 });
  const brow = await r3.render(code, { ...opts, seed: 1 });
  const chunk = await renderChunked([r1], code, { cycles: 2, cps: 0.5, chunk: 1, tail: 2, seed: 1 });
  const u1 = await r1.render(code, { ...opts, seed: null });
  const u2 = await r1.render(code, { ...opts, seed: null });
  console.log(JSON.stringify({ name, samePage: cmp(a.channels, same.channels), newPage: cmp(a.channels, page.channels), newBrowser: cmp(a.channels, brow.channels), chunkedVsFull: cmp(a.channels, chunk.channels), unseededRepeat: cmp(u1.channels, u2.channels) }));
}
await Promise.all([r1, r2, r3].map((r) => r.close()));
await b1.close(); await b2.close();
