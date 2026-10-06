// Persistent render+score server for search loops (session 3, Step A).
// Usage: node score-server.mjs [K pages=4] [sampleRate=24000]
// stdin/stdout: one JSON object per line.
//   {op:'target', id, pcm: <base64 float32 mono at sampleRate>, opts?}       -> {ok, sizes}
//   {op:'score', id, codes:[...], cps, tail, residual?, audio?, pipeline?}  -> {results:[{loss,sc,logl1,residual?,audio?}], ms, pageMs:[...]}
//   {op:'render', codes:[...], cps, tail}                                     -> {audio:[base64 float32 left channel]}
// Codes are split into contiguous chunks, one per page; each page renders and scores its chunk
// with render i+1 overlapping the scoring of render i.
import readline from 'node:readline';
import { BrowserRenderer } from './browser-renderer.mjs';
const K = Number(process.argv[2] ?? 4);
const SR = Number(process.argv[3] ?? 24000);
const { chromium } = await import('playwright');
const browser = await chromium.launch({ headless: true, args: ['--js-flags=--expose-gc'] });   // pages run a periodic GC (browser-renderer maybeGc)
const pages = await Promise.all(Array.from({ length: K }, () => new BrowserRenderer({ browser, sampleRate: SR }).start()));
// stagger page recycling: work is split evenly, so without this every page reloads in the same call and the memory of
// all K pages briefly doubles (measured: +1.3 GB with 4 pages); rendered results don't depend on it
pages.forEach((p, k) => { p.renders = -Math.round((k * (p.recycleEvery || 0)) / K); });
process.stderr.write(`score-server ready: ${K} pages at ${SR} Hz\n`);

const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
const queue = [];
let busy = false;
rl.on('line', (line) => { if (line.trim()) { queue.push(JSON.parse(line)); pump(); } });
rl.on('close', async () => { while (busy || queue.length) await new Promise((r) => setTimeout(r, 20)); await browser.close(); process.exit(0); });

async function handle(job) {
  if (job.op === 'target') {
    const sizes = await Promise.all(pages.map((p) => p.setTarget(job.id, job.pcm, { sr: SR, ...(job.opts ?? {}) })));
    return { ok: true, ...sizes[0] };
  }
  if (job.op === 'score') {
    const t0 = performance.now();
    const n = job.codes.length, per = Math.ceil(n / K);
    const opts = { cps: job.cps, tail: job.tail, residual: !!job.residual, audio: !!job.audio, pipeline: job.pipeline ?? true, seed: job.seed ?? 1 };
    const chunks = await Promise.all(pages.map(async (p, k) => {
      const c = job.codes.slice(k * per, (k + 1) * per);
      if (!c.length) return { results: [], ms: 0, scoreMs: 0 };
      return p.scoreBatch(job.id, c, opts);
    }));
    return { results: chunks.flatMap((c) => c.results), ms: performance.now() - t0, pageMs: chunks.map((c) => Math.round(c.ms)), scoreMs: chunks.map((c) => Math.round(c.scoreMs)), evalMs: chunks.map((c) => Math.round(c.evalMs ?? 0)), launchMs: chunks.map((c) => Math.round(c.launchMs ?? 0)), waitMs: chunks.map((c) => Math.round(c.waitMs ?? 0)) };
  }
  if (job.op === 'samples') {
    await Promise.all(pages.map((p) => p.samples(job.map, job.base)));
    return { ok: true };
  }
  if (job.op === 'features') {
    return pages[0].page.evaluate(([d, sr]) => window.auralize.featuresB64(d, sr), [job.pcm, job.sr ?? 24000]);
  }
  if (job.op === 'scoreaudio') {
    await pages[0].ensureTarget(job.id);   // the page may have reloaded since the target was set
    return pages[0].page.evaluate(([i, d, o]) => window.auralize.scoreAudioB64(i, d, o), [job.id, job.pcm, job.opts ?? {}]);
  }
  if (job.op === 'render') {
    const out = new Array(job.codes.length);
    let next = 0;
    await Promise.all(pages.map(async (p) => {
      while (next < job.codes.length) {
        const i = next++;
        try {
          const r = await p.render(job.codes[i], { begin: 0, end: job.cycles ?? 1, cps: job.cps, tail: job.tail, seed: job.seed ?? 1 });
          out[i] = Buffer.from(r.channels[0].buffer, r.channels[0].byteOffset, r.channels[0].byteLength).toString('base64');
        } catch (e) {
          process.stderr.write(`render error (code ${i}): ${String(e?.message ?? e).slice(0, 120)}\n`);
          out[i] = ''; // e.g. a soundfont without a zone at this pitch
        }
      }
    }));
    return { audio: out };
  }
  throw new Error(`unknown op ${job.op}`);
}

async function pump() {
  if (busy) return;
  busy = true;
  while (queue.length) {
    const job = queue.shift();
    let res;
    try { res = await handle(job); } catch (e) { res = { error: String(e?.message ?? e) }; }
    process.stdout.write(JSON.stringify(res) + '\n');
  }
  busy = false;
}
