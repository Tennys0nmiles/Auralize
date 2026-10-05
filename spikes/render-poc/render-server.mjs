// Persistent batch renderer for search loops.
// stdin: one JSON job per line {codes: [...], cps, tail, seed?}
// stdout: for each job, uint32 count, then per code: uint32 byteLength + float32 mono (left channel).
// Renders a job's codes across K headless-Chromium pages in parallel (one OfflineAudioContext each).
import readline from 'node:readline';
import { BrowserRenderer } from './browser-renderer.mjs';
const K = Number(process.argv[2] ?? 8);
const { chromium } = await import('playwright');
const browser = await chromium.launch({ headless: true });
const rs = await Promise.all(Array.from({ length: K }, () => new BrowserRenderer({ browser }).start()));
process.stderr.write(`render-server ready with ${K} pages\n`);
const rl = readline.createInterface({ input: process.stdin });
const queue = [];
let busy = false;
rl.on('line', (line) => { queue.push(JSON.parse(line)); pump(); });
rl.on('close', async () => { while (busy || queue.length) await new Promise((r) => setTimeout(r, 50)); await browser.close(); process.exit(0); });
async function pump() {
  if (busy) return;
  busy = true;
  while (queue.length) {
    const job = queue.shift();
    const out = new Array(job.codes.length);
    let next = 0;
    await Promise.all(rs.map(async (r) => {
      while (next < job.codes.length) {
        const i = next++;
        try {
          const res = await r.render(job.codes[i], { begin: 0, end: 1, cps: job.cps, tail: job.tail, seed: job.seed ?? 1 });
          out[i] = res.channels[0];
        } catch (e) {
          process.stderr.write(`render error: ${e.message}\n`);
          out[i] = new Float32Array(0);
        }
      }
    }));
    const parts = [u32(out.length)];
    for (const a of out) parts.push(u32(a.byteLength), Buffer.from(a.buffer, a.byteOffset, a.byteLength));
    process.stdout.write(Buffer.concat(parts));
  }
  busy = false;
}
function u32(n) { const b = Buffer.alloc(4); b.writeUInt32LE(n); return b; }
