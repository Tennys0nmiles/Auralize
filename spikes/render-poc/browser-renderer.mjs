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
const MIME = { '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.wav': 'audio/wav', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg', '.flac': 'audio/flac', '.html': 'text/html' };

export class BrowserRenderer {
  constructor({ root = here, browser, sampleRate = 48000, log = false, deterministic = true, recycleEvery = 100 } = {}) {
    this.deterministic = deterministic;
    // Each render leaves ~2 MB behind in the page (OfflineAudioContexts + worklet scopes are not
    // reclaimed): 600 renders grow a page from 127 MB to 1.4 GB. Recycle the page every N renders.
    this.recycleEvery = recycleEvery;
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
    this.renders = 0;
    await this.start();
    for (const [m, b] of calls) await this.samples(m, b);
    for (const [id, [b64, o]] of this.targets) await this.page.evaluate(([i, d, oo]) => window.auralize.setTargetB64(i, d, oo), [id, b64, o]);
  }
  // Cache a target (float32 PCM as base64) in the page for in-page scoring.
  async setTarget(id, b64, opts = {}) {
    this.targets.set(id, [b64, opts]);
    return this.page.evaluate(([i, d, oo]) => window.auralize.setTargetB64(i, d, oo), [id, b64, opts]);
  }
  // Render + score a batch in the page (pipelined). Counts towards page recycling.
  async scoreBatch(id, codes, opts = {}) {
    if (this.recycleEvery && this.renders + codes.length > this.recycleEvery) await this.recycle();
    this.renders += codes.length;
    return this.page.evaluate(([i, c, o]) => window.auralize.scoreCodes(i, c, o), [id, codes, { sampleRate: this.sampleRate, ...opts }]);
  }
  async render(code, opts = {}) {
    if (this.recycleEvery && ++this.renders > this.recycleEvery) await this.recycle();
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
    return res;
  }
  async close() {
    await this.context?.close();
    if (!this.sharedBrowser) await this.browser?.close();
  }
}
