#!/usr/bin/env node
// Render Strudel code to WAV with headless Chromium (Playwright). Same CLI as render-node.mjs.
//   node render-browser.mjs --code 's("bd sd hh hh")' --samples samples/uzu-drumkit/strudel.json --out out.wav
import fs from 'node:fs';
import path from 'node:path';
import { BrowserRenderer } from './browser-renderer.mjs';
import { encodeWav } from './src/wav.mjs';

const args = Object.fromEntries(
  process.argv
    .slice(2)
    .reduce((acc, a, i, arr) => (a.startsWith('--') ? [...acc, [a.slice(2), arr[i + 1]?.startsWith('--') ? true : (arr[i + 1] ?? true)]] : acc), []),
);
const sampleRate = Number(args.sr ?? 48000);
const t0 = performance.now();
const r = await new BrowserRenderer({ sampleRate, log: !!args.verbose }).start();
if (args.samples) {
  const rel = path.relative(r.root, path.resolve(args.samples));
  const map = JSON.parse(fs.readFileSync(args.samples, 'utf8'));
  await r.samples(map, `http://localhost:7357/${path.dirname(rel)}/`);
}
const tStart = performance.now();
const code = args.code ?? fs.readFileSync(args.file, 'utf8');
const res = await r.render(code, {
  cycles: Number(args.cycles ?? 1),
  cps: args.cps ? Number(args.cps) : undefined,
  tail: Number(args.tail ?? 0.5),
  seed: Number(args.seed ?? 1),
});
const tRender = performance.now();
const out = args.out ?? 'out.wav';
fs.writeFileSync(out, encodeWav(res.channels, sampleRate, args.pcm16 ? 'pcm16' : 'f32'));
let peak = 0;
for (const ch of res.channels) for (const s of ch) peak = Math.max(peak, Math.abs(s));
console.log(
  JSON.stringify({
    out,
    seconds: +res.seconds.toFixed(3),
    haps: res.numHaps,
    peak: +peak.toFixed(4),
    browserStartupMs: +r.startupMs.toFixed(1),
    renderCallMs: +(tRender - tStart).toFixed(1),
    ...Object.fromEntries(Object.entries(res.timings).map(([k, v]) => [k, +v.toFixed(1)])),
    wallMs: +(tRender - t0).toFixed(1),
  }),
);
await r.close();
