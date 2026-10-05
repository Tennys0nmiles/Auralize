#!/usr/bin/env node
// Render Strudel code to a WAV file in Node 22 using node-web-audio-api (no browser).
// Usage:
//   node render-node.mjs --code 'note("c3 e3 g3 c4").s("sawtooth").lpf(800).lpenv(4).decay(.2)' \
//        --cycles 1 --cps 0.5 --sr 48000 --tail 0.5 --seed 1 --out out.wav [--samples ./samples/strudel.json]
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const args = Object.fromEntries(
  process.argv
    .slice(2)
    .reduce((acc, a, i, arr) => (a.startsWith('--') ? [...acc, [a.slice(2), arr[i + 1]?.startsWith('--') ? true : (arr[i + 1] ?? true)]] : acc), []),
);
const t0 = performance.now();
const S = await import('./dist/strudel-node.mjs');
const tImport = performance.now();
const sampleRate = Number(args.sr ?? 48000);
await S.init({ sampleRate, log: !!args.verbose });
if (args.samples) {
  // local strudel.json: base = file:// URL of its folder
  const p = path.resolve(args.samples);
  const map = JSON.parse(fs.readFileSync(p, 'utf8'));
  await S.samples(map, pathToFileURL(path.dirname(p)).href + '/');
}
const tInit = performance.now();
const code = args.code ?? fs.readFileSync(args.file, 'utf8');
const res = await S.renderCode(code, {
  cycles: Number(args.cycles ?? 1),
  cps: args.cps ? Number(args.cps) : undefined,
  sampleRate,
  tail: Number(args.tail ?? 0.5),
  seed: Number(args.seed ?? 1),
});
const tRender = performance.now();
const out = args.out ?? 'out.wav';
fs.writeFileSync(out, S.encodeWav(res.channels, sampleRate, args.pcm16 ? 'pcm16' : 'f32'));
let peak = 0;
for (const ch of res.channels) for (const s of ch) peak = Math.max(peak, Math.abs(s));
console.log(
  JSON.stringify({
    out,
    seconds: +res.seconds.toFixed(3),
    haps: res.numHaps,
    peak: +peak.toFixed(4),
    importMs: +(tImport - t0).toFixed(1),
    initMs: +(tInit - tImport).toFixed(1),
    renderCallMs: +(tRender - tInit).toFixed(1),
    ...Object.fromEntries(Object.entries(res.timings).map(([k, v]) => [k, +v.toFixed(1)])),
  }),
);
process.exit(0);
