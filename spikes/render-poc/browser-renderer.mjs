// Headless-Chromium renderer: keeps one browser + page per worker alive and renders Strudel code
// with the browser's native OfflineAudioContext + AudioWorklet (the same engine strudel.cc uses).
// Local files are served to the page via request interception (http://localhost:7357/<path>),
// so sample packs on disk can be loaded with samples('http://localhost:7357/...').
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
// must be set before playwright is imported (it resolves the browser registry at import time)
process.env.PLAYWRIGHT_BROWSERS_PATH ??= path.join(here, '../pw-browsers');
const { chromium } = await import('playwright');
// AudioWorklet is only exposed in secure contexts; http://localhost counts as one (requests are
// intercepted by page.route, no server is listening).
const ORIGIN = 'http://localhost:7357';
const MAX_TARGETS = 6;
// reverb / echo renders allocate large convolution and delay buffers: collect right after them
// renders that load AudioWorklets (render-core WORKLET_KEYS / WORKLET_SOUNDS): their contexts leak ~1.6 MB each until
// the page reloads, so a page reloads after WL_RECYCLE of them (measured 2026-10-06)
const WL_RE = /\.(coarse|crush|shape|distort|djf|phaserrate|tremolo|tremolosync|lfo|env|stretch|transient|pwrate|pwsweep|lprate|lpsync|lpdepth|lpdepthfrequency|lpshape|lpdc|lpskew)\(|"(supersaw|pulse|bytebeat)|ftype/;
const usesWorklets = (code) => WL_RE.test(code);
const WL_RECYCLE = 48;
const heavy = (code) => /\.(room|size|delay|roomsize)\(/.test(code) || usesWorklets(code);
const MIME = { '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.wav': 'audio/wav', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg', '.flac': 'audio/flac', '.html': 'text/html' };

export class BrowserRenderer {
  constructor({ root = here, browser, sampleRate = 48000, log = false, deterministic = true, recycleEvery = 1000, gcEvery = 40 } = {}) {
    this.deterministic = deterministic;
    // Each render leaves ~2 MB behind in the page (OfflineAudioContexts + worklet scopes are not
    // reclaimed): 600 renders grow a page from 127 MB to 1.4 GB. Recycle the page every N renders.
    this.recycleEvery = recycleEvery;   // a safety net now: the growth was lazy GC, handled by gcEvery (2026-10-06)
    this.gcEvery = gcEvery; this.sinceGc = 0; this.wlRenders = 0;   // forced GC every N renders (needs --js-flags=--expose-gc): page memory stays flat
    this.renders = 0;
    this.sampleCalls = [];
    this.targets = new Map(); // id -> [b64, opts], re-sent after page recycling
    this.root = root; // folder served at ORIGIN (http://localhost:7357/)
    this.sharedBrowser = browser;
    this.sampleRate = sampleRate;
    this.log = log;
  }
  async start() {
    const t0 = performance.now();
    this.browser = this.browser ?? this.sharedBrowser ?? (await chromium.launch({ headless: true }));
    this.context = await this.browser.newContext();
    this.page = await this.context.newPage();
    if (this.log) this.page.on('console', (m) => console.log('[page]', m.text()));
    this.page.on('pageerror', (e) => console.error('[pageerror]', e.message));
    await this.page.route(`${ORIGIN}/**`, async (route) => {
      const url = new URL(route.request().url());
      if (url.pathname === '/' || url.pathname === '/index.html') {
        return route.fulfill({ contentType: 'text/html', body: '<!doctype html><meta charset="utf-8"><title>auralize render</title>' });
      }
      const file = path.join(this.root, decodeURIComponent(url.pathname));
      if (!file.startsWith(this.root) || !fs.existsSync(file)) return route.fulfill({ status: 404, body: 'not found' });
      return route.fulfill({ contentType: MIME[path.extname(file)] ?? 'application/octet-stream', body: fs.readFileSync(file) });
    });
    await this.page.goto(`${ORIGIN}/index.html`);
    if (this.deterministic) {
      // superdough frees voices from 'ended' callbacks. During an OfflineAudioContext render Chromium
      // dispatches those events on the main thread at times that vary between runs, so filters that
      // ring after their source ends (e.g. vowel's Q 40-140 band-passes) get cut at random points.
      // Ignoring 'ended' on source nodes makes renders reproducible (keeps the full ringing tails).
      await this.page.evaluate(() => {
        const P = AudioScheduledSourceNode.prototype;
        Object.defineProperty(P, 'onended', { set() {}, get() { return null; }, configurable: true });
        const add = EventTarget.prototype.addEventListener;
        EventTarget.prototype.addEventListener = function (t, ...a) {
          if (t === 'ended' && this instanceof AudioScheduledSourceNode) return;
          return add.call(this, t, ...a);
        };
      });
    }
    await this.page.addScriptTag({ url: `${ORIGIN}/dist/strudel-browser.js`, type: 'module' });
    await this.page.waitForFunction(() => !!window.auralize);
    await this.page.evaluate(({ sampleRate, log }) => window.auralize.init({ sampleRate, log }), { sampleRate: this.sampleRate, log: this.log });
    this.startupMs = performance.now() - t0;
    return this;
  }
  // samples(): sampleMap object or URL, baseUrl relative to ORIGIN
  async samples(mapOrUrl, base) {
    this.sampleCalls.push([mapOrUrl, base]);
    return this.page.evaluate(([m, b]) => window.auralize.samples(m, b), [mapOrUrl, base]);
  }
  // returns { channels: Float32Array[], sampleRate, timings, numHaps, seconds }
  async recycle() {
    await this.context?.close();
    const calls = this.sampleCalls;
    this.sampleCalls = [];
    this.renders = 0; this.wlRenders = 0;
    await this.start();
    for (const [m, b] of calls) await this.samples(m, b);
    this.loaded = new Set();   // targets are restored lazily, when next used (a reload no longer re-sends all of them)
  }
  async ensureTarget(id) {
    if (this.loaded?.has(id) || !this.targets.has(id)) return;
    const [b64, o] = this.targets.get(id);
    await this.page.evaluate(([i, d, oo]) => window.auralize.setTargetB64(i, d, oo), [id, b64, o]);
    this.loaded.add(id);
  }
  // Cache a target (float32 PCM as base64) in the page for in-page scoring.
  async setTarget(id, b64, opts = {}) {
    this.targets.delete(id); this.targets.set(id, [b64, opts]);
    // keep only the most recent targets (every fit sets new ones; without a cap a long session grows the pages'
    // memory and every recycle re-sends all of them). A fit uses at most 3 at a time.
    while (this.targets.size > MAX_TARGETS) {
      const old = this.targets.keys().next().value; this.targets.delete(old); this.loaded?.delete(old);
      await this.page.evaluate((i) => window.auralize.dropTarget?.(i), old);
    }
    const r = await this.page.evaluate(([i, d, oo]) => window.auralize.setTargetB64(i, d, oo), [id, b64, opts]);
    (this.loaded ??= new Set()).add(id);
    return r;
  }
  // Render + score a batch in the page (pipelined). Counts towards page recycling.
  async scoreBatch(id, codes, opts = {}) {
    const run = async (c) => {
      const wl = c.filter(heavy).length;   // worklet and reverb/echo renders: their contexts are only freed by a reload
      if ((this.recycleEvery && this.renders + c.length > this.recycleEvery) || (this.wlRenders > 0 && this.wlRenders + wl > WL_RECYCLE)) await this.recycle();
      this.renders += c.length; this.wlRenders += wl;
      await this.ensureTarget(id);
      return this.page.evaluate(([i, cc, o]) => window.auralize.scoreCodes(i, cc, o), [id, c, { sampleRate: this.sampleRate, ...opts }]);
    };
    // worklet / reverb / echo candidates: collected right after the batch; their contexts are only freed by a reload,
    // which `run` does every WL_RECYCLE such renders (scoring them in small chunks instead cost ~30% of fit time)
    const r = await run(codes);
    await this.maybeGc(codes.length, codes.some(heavy));
    return r;
  }
  // Rendering garbage (audio buffers, contexts) is collected lazily, so a page grew ~0.6 MB per render until it was
  // recycled (~0.2 s each). A forced GC (~15 ms) keeps it flat; results don't depend on it.
  async maybeGc(n, now = false) {
    this.sinceGc += n;
    if (!this.gcEvery || (this.sinceGc < this.gcEvery && !now)) return;
    this.sinceGc = 0;
    await this.page.evaluate(() => globalThis.gc?.());
  }
  async render(code, opts = {}) {
    // playback renders load AudioWorklets (worklets 'always', like strudel.cc), whose contexts are freed only on a reload
    if ((this.recycleEvery && this.renders + 1 > this.recycleEvery) || this.wlRenders + 1 > WL_RECYCLE) await this.recycle();
    this.renders++; this.wlRenders++;
    const res = await this.page.evaluate(
      async ([code, opts]) => {
        const r = await window.auralize.renderCode(code, opts);
        // transfer as base64 of the raw float32 data (fast over CDP)
        const enc = (f32) => {
          const u8 = new Uint8Array(f32.buffer);
          let s = '';
          for (let i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000));
          return btoa(s);
        };
        return { ...r, channels: r.channels.map(enc) };
      },
      [code, { sampleRate: this.sampleRate, ...opts }],
    );
    res.channels = res.channels.map((b64) => {
      const buf = Buffer.from(b64, 'base64');
      return new Float32Array(buf.buffer, buf.byteOffset, buf.byteLength / 4);
    });
    await this.maybeGc(1, heavy(code));
    return res;
  }
  async close() {
    await this.context?.close();
    if (!this.sharedBrowser) await this.browser?.close();
  }
}
