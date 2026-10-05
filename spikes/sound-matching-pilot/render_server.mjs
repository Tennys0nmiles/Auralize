// Persistent offline renderer: JSON line in -> length-prefixed float32 mono out. Uses supradough read-only.
import { Dough } from '/mnt/data/Auralize/ext/strudel/packages/supradough/dough.mjs';
import readline from 'node:readline';
const SR = 48000;
function mulberry32(a) { return function () { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const rl = readline.createInterface({ input: process.stdin });
rl.on('line', (line) => {
  const job = JSON.parse(line);
  Math.random = mulberry32(job.seed ?? 1234); // deterministic noise per render
  const d = new Dough(SR, 0);
  for (const v of job.voices) d.scheduleSpawn({ ...v });
  const n = Math.floor(job.len * SR);
  const out = new Float32Array(n);
  for (let i = 0; i < n; i++) { d.update(); out[i] = d.out[0]; }
  const buf = Buffer.from(out.buffer);
  const header = Buffer.alloc(4); header.writeUInt32LE(buf.length);
  process.stdout.write(Buffer.concat([header, buf]));
});
