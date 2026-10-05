// Benchmarks for the headless-Chromium (Playwright) route.
//   node bench/bench-browser.mjs startup
//   node bench/bench-browser.mjs candidates <saw|supersaw|sample> [N=100] [always|auto]
//   node bench/bench-browser.mjs batch <saw|supersaw|sample> [N=100]
//   node bench/bench-browser.mjs parallel <saw|supersaw|sample> <K1,K2,...> [N=100]
//   node bench/bench-browser.mjs throughput [cycles=30]
//   node bench/bench-browser.mjs long <code> <cycles...>   (render-time scaling with length)
import os from 'node:os';
import path from 'node:path';
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import { BrowserRenderer } from '../browser-renderer.mjs';
import * as C from './candidates.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const { chromium } = await import('playwright');
const [cmd, ...rest] = process.argv.slice(2);
const gens = { saw: C.sawCandidate, supersaw: C.supersawCandidate, sample: C.sampleCandidate };
const stats = (xs) => {
  const s = [...xs].sort((a, b) => a - b);
  const q = (p) => s[Math.min(s.length - 1, Math.floor(p * s.length))];
  return { n: s.length, min: +s[0].toFixed(1), median: +q(0.5).toFixed(1), p90: +q(0.9).toFixed(1), max: +s.at(-1).toFixed(1), mean: +(s.reduce((a, b) => a + b, 0) / s.length).toFixed(1) };
};
const load = () => os.loadavg().map((x) => +x.toFixed(1));
const kitMap = JSON.parse(fs.readFileSync(path.join(here, '../samples/uzu-drumkit/strudel.json'), 'utf8'));
async function newRenderer(browser) {
  const r = await new BrowserRenderer({ browser }).start();
  await r.samples(kitMap, 'http://localhost:7357/samples/uzu-drumkit/');
  return r;
}

if (cmd === 'startup') {
  const launch = [], page = [];
  for (let i = 0; i < 3; i++) {
    const t0 = performance.now();
    const b = await chromium.launch({ headless: true });
    const t1 = performance.now();
    const r = await new BrowserRenderer({ browser: b }).start();
    const t2 = performance.now();
    launch.push(t1 - t0);
    page.push(t2 - t1);
    await r.close();
    await b.close();
  }
  console.log(JSON.stringify({ cmd, loadavg: load(), browserLaunchMs: stats(launch), contextPageBundleInitMs: stats(page) }));
} else if (cmd === 'candidates') {
  const [kind = 'saw', N = '100', worklets = 'always'] = rest;
  const b = await chromium.launch({ headless: true });
  const r = await newRenderer(b);
  const per = [], inner = [];
  const t0 = performance.now();
  for (let i = 0; i < Number(N); i++) {
    const a = performance.now();
    const res = await r.render(gens[kind](i), { cycles: 1, cps: 1, tail: 0, worklets });
    per.push(performance.now() - a);
    inner.push(res.timings.totalMs + res.timings.evalMs);
  }
  console.log(JSON.stringify({ cmd, kind, worklets, loadavg: load(), N: +N, wallMs: +(performance.now() - t0).toFixed(0), perRenderRoundTripMs: stats(per), perRenderInPageMs: stats(inner) }));
  await r.close();
  await b.close();
} else if (cmd === 'batch') {
  const [kind = 'saw', N = '100', worklets = 'always'] = rest;
  const b = await chromium.launch({ headless: true });
  const r = await newRenderer(b);
  const codes = Array.from({ length: Number(N) }, (_, i) => gens[kind](i));
  const t0 = performance.now();
  const res = await r.page.evaluate(async ([codes, worklets]) => {
    const x = await window.auralize.renderCodeBatch(codes, { slot: 1, cycles: 1, cps: 1, worklets });
    return x.timings;
  }, [codes, worklets]);
  const wall = performance.now() - t0;
  console.log(JSON.stringify({ cmd, kind, worklets, loadavg: load(), N: +N, wallMs: +wall.toFixed(0), perCandidateMs: +(wall / Number(N)).toFixed(2), inPage: Object.fromEntries(Object.entries(res).map(([k, v]) => [k, +v.toFixed(1)])) }));
  await r.close();
  await b.close();
} else if (cmd === 'parallel') {
  const [kind = 'saw', Ks = '1,2,4,8', N = '100', worklets = 'always'] = rest;
  for (const K of Ks.split(',').map(Number)) {
    const b = await chromium.launch({ headless: true });
    const rs = await Promise.all(Array.from({ length: K }, () => newRenderer(b)));
    const per = Math.ceil(Number(N) / K);
    const times = [];
    const t0 = performance.now();
    await Promise.all(
      rs.map(async (r, k) => {
        for (let i = k * per; i < Math.min(Number(N), (k + 1) * per); i++) {
          const a = performance.now();
          await r.render(gens[kind](i), { cycles: 1, cps: 1, tail: 0, worklets });
          times.push(performance.now() - a);
        }
      }),
    );
    const wall = performance.now() - t0;
    console.log(JSON.stringify({ cmd, kind, worklets, K, N: +N, loadavg: load(), wallMs: +wall.toFixed(0), rendersPerSec: +((Number(N) / wall) * 1000).toFixed(1), perRenderMs: stats(times) }));
    await Promise.all(rs.map((r) => r.close()));
    await b.close();
  }
} else if (cmd === 'throughput' || cmd === 'long') {
  const code = cmd === 'throughput' ? C.densePattern : rest[0];
  const cyclesList = cmd === 'throughput' ? [Number(rest[0] ?? 30)] : rest.slice(1).map(Number);
  const b = await chromium.launch({ headless: true });
  const r = await newRenderer(b);
  for (const cycles of cyclesList) {
    const runs = [];
    for (let i = 0; i < (cmd === 'throughput' ? 3 : 1); i++) {
      const res = await r.render(code, { cycles, cps: cmd === 'throughput' ? 0.5 : 1, tail: cmd === 'throughput' ? 1 : 0 });
      runs.push({ ...res.timings, seconds: res.seconds, haps: res.numHaps });
    }
    const best = runs.reduce((a, x) => (a.totalMs < x.totalMs ? a : x));
    console.log(JSON.stringify({ cmd, cycles, loadavg: load(), audioSeconds: best.seconds, haps: best.haps, runs: runs.map((x) => ({ totalMs: +x.totalMs.toFixed(0), renderMs: +x.renderMs.toFixed(0), scheduleMs: +x.scheduleMs.toFixed(0) })), bestRealtimeFactor: +(best.seconds / (best.totalMs / 1000)).toFixed(1), msPerAudioSecond: +(best.totalMs / best.seconds).toFixed(2) }));
  }
  await r.close();
  await b.close();
}
