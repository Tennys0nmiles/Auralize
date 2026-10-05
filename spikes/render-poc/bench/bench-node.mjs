// Benchmarks for the Node (node-web-audio-api) route.
//   node bench/bench-node.mjs startup
//   node bench/bench-node.mjs candidates <saw|supersaw|sample> <always|auto> [N=100]
//   node bench/bench-node.mjs batch <saw|supersaw|sample> [N=100]
//   node bench/bench-node.mjs parallel <saw|supersaw|sample> <K1,K2,...> [N=100] [always|auto]
//   node bench/bench-node.mjs throughput [cycles=30]
import { fork } from 'node:child_process';
import path from 'node:path';
import fs from 'node:fs';
import os from 'node:os';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { densePattern } from './candidates.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const worker = path.join(here, 'bench-node-worker.mjs');
const [cmd, ...rest] = process.argv.slice(2);
const stats = (xs) => {
  const s = [...xs].sort((a, b) => a - b);
  const q = (p) => s[Math.min(s.length - 1, Math.floor(p * s.length))];
  return { n: s.length, min: +s[0].toFixed(1), median: +q(0.5).toFixed(1), p90: +q(0.9).toFixed(1), max: +s.at(-1).toFixed(1), mean: +(s.reduce((a, b) => a + b, 0) / s.length).toFixed(1) };
};
const run = (args) =>
  new Promise((resolve, reject) => {
    const t0 = performance.now();
    const p = fork(worker, args, { stdio: ['ignore', 'ignore', 'inherit', 'ipc'] });
    let msg;
    p.on('message', (m) => (msg = m));
    p.on('exit', (code) => (msg ? resolve({ ...msg, processWallMs: performance.now() - t0 }) : reject(new Error('worker exit ' + code))));
  });
const load = () => os.loadavg().map((x) => +x.toFixed(1));

if (cmd === 'startup') {
  const r = [];
  for (let i = 0; i < 3; i++) r.push(await run(['saw', '0', '0']));
  console.log(JSON.stringify({ cmd, loadavg: load(), importInitMs: stats(r.map((x) => x.startupMs)), processSpawnToReadyMs: stats(r.map((x) => x.processWallMs - x.wallMs)) }));
} else if (cmd === 'candidates') {
  const [kind = 'saw', worklets = 'always', N = '100'] = rest;
  const r = await run([kind, '0', N, worklets, 'single']);
  console.log(JSON.stringify({ cmd, kind, worklets, loadavg: load(), N: +N, wallMs: +r.wallMs.toFixed(0), perRenderMs: stats(r.per), cpuMs: +r.cpuMs.toFixed(0) }));
} else if (cmd === 'batch') {
  const [kind = 'saw', N = '100', worklets = 'always'] = rest;
  const r = await run([kind, '0', N, worklets, 'batch']);
  console.log(JSON.stringify({ cmd, kind, worklets, loadavg: load(), N: +N, wallMs: +r.wallMs.toFixed(0), perCandidateMs: +(r.wallMs / N).toFixed(2), cpuMs: +r.cpuMs.toFixed(0) }));
} else if (cmd === 'parallel') {
  const [kind = 'saw', Ks = '1,2,4,8', N = '100', worklets = 'always'] = rest;
  for (const K of Ks.split(',').map(Number)) {
    const per = Math.ceil(Number(N) / K);
    const t0 = performance.now();
    const rs = await Promise.all(Array.from({ length: K }, (_, k) => run([kind, String(k * per), String(Math.min(per, Number(N) - k * per)), worklets, 'single'])));
    const wall = performance.now() - t0;
    const renderWall = Math.max(...rs.map((r) => r.wallMs));
    console.log(JSON.stringify({ cmd, kind, worklets, K, N: +N, loadavg: load(), wallIncludingStartupMs: +wall.toFixed(0), renderPhaseWallMs: +renderWall.toFixed(0), rendersPerSec: +((Number(N) / renderWall) * 1000).toFixed(1), perRenderMs: stats(rs.flatMap((r) => r.per)) }));
  }
} else if (cmd === 'throughput') {
  const cycles = Number(rest[0] ?? 30);
  const S = await import('../dist/strudel-node.mjs');
  await S.init({ sampleRate: 48000 });
  const kit = path.join(here, '../samples/uzu-drumkit/strudel.json');
  await S.samples(JSON.parse(fs.readFileSync(kit, 'utf8')), pathToFileURL(path.dirname(kit)).href + '/');
  const res = [];
  for (let i = 0; i < 3; i++) {
    const cpu0 = process.cpuUsage();
    const r = await S.renderCode(densePattern, { cycles, cps: 0.5, tail: 1 });
    const cpu = process.cpuUsage(cpu0);
    res.push({ ...r.timings, cpuMs: (cpu.user + cpu.system) / 1000, seconds: r.seconds, haps: r.numHaps });
  }
  const best = res.reduce((a, b) => (a.totalMs < b.totalMs ? a : b));
  console.log(JSON.stringify({ cmd, loadavg: load(), audioSeconds: best.seconds, haps: best.haps, runs: res.map((r) => ({ totalMs: +r.totalMs.toFixed(0), renderMs: +r.renderMs.toFixed(0), scheduleMs: +r.scheduleMs.toFixed(0), cpuMs: +r.cpuMs.toFixed(0) })), bestRealtimeFactor: +(best.seconds / (best.totalMs / 1000)).toFixed(1), msPerAudioSecond: +(best.totalMs / best.seconds).toFixed(2) }));
  process.exit(0);
}
