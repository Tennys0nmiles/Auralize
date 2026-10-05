// Child process for bench-node.mjs: renders a range of candidates and reports per-render timings.
// argv: kind start count worklets(always|auto) mode(single|batch)
import path from 'node:path';
import fs from 'node:fs';
import { pathToFileURL, fileURLToPath } from 'node:url';
import * as C from './candidates.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const [kind, start, count, worklets = 'always', mode = 'single'] = process.argv.slice(2);
const gen = { saw: C.sawCandidate, supersaw: C.supersawCandidate, sample: C.sampleCandidate }[kind];
const t0 = performance.now();
const S = await import('../dist/strudel-node.mjs');
await S.init({ sampleRate: 48000 });
const kit = path.join(here, '../samples/uzu-drumkit/strudel.json');
await S.samples(JSON.parse(fs.readFileSync(kit, 'utf8')), pathToFileURL(path.dirname(kit)).href + '/');
const ready = performance.now();
const cpu0 = process.cpuUsage();
const per = [];
const codes = Array.from({ length: Number(count) }, (_, k) => gen(Number(start) + k));
if (mode === 'batch') {
  const r = await S.renderCodeBatch(codes, { slot: 1, cycles: 1, cps: 1, worklets });
  per.push(performance.now() - ready);
} else {
  for (const code of codes) {
    const a = performance.now();
    await S.renderCode(code, { cycles: 1, cps: 1, tail: 0, worklets });
    per.push(performance.now() - a);
  }
}
const done = performance.now();
const cpu = process.cpuUsage(cpu0);
process.send?.({ startupMs: ready - t0, wallMs: done - ready, per, cpuMs: (cpu.user + cpu.system) / 1000 });
process.exit(0);
