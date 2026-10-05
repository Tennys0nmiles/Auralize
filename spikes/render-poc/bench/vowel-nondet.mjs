import { BrowserRenderer } from '../browser-renderer.mjs';
const { chromium } = await import('playwright');
const code = 'note("c3 e3").s("sawtooth").vowel("<a o>")';
const opts = { begin: 0, end: 2, cps: 0.5, tail: 2, seed: 1 };
const cmp = (a, b) => { let m = 0; for (let ch = 0; ch < 2; ch++) for (let i = 0; i < a[ch].length; i++) m = Math.max(m, Math.abs(a[ch][i] - b[ch][i])); return m; };
const b = await chromium.launch({ headless: true });
const r = await new BrowserRenderer({ browser: b }).start();
const runs = []; for (let i = 0; i < 4; i++) runs.push((await r.render(code, opts)).channels);
console.log('default: max diffs vs run0', runs.slice(1).map((x) => cmp(runs[0], x).toExponential(2)).join(' '));
await r.page.evaluate(() => {
  const P = AudioScheduledSourceNode.prototype;
  Object.defineProperty(P, 'onended', { set() {}, get() { return null; }, configurable: true });
  const add = EventTarget.prototype.addEventListener;
  EventTarget.prototype.addEventListener = function (t, ...a) { if (t === 'ended' && this instanceof AudioScheduledSourceNode) return; return add.call(this, t, ...a); };
});
const runs2 = []; for (let i = 0; i < 4; i++) runs2.push((await r.render(code, opts)).channels);
console.log('onended disabled: max diffs vs run0', runs2.slice(1).map((x) => cmp(runs2[0], x).toExponential(2)).join(' '), '| vs default run0', cmp(runs[0], runs2[0]).toExponential(2));
await r.close(); await b.close();
