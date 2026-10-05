// Memory growth of one render page over many candidate renders (renderer-process RSS).
import { execSync } from 'node:child_process';
import { BrowserRenderer } from '../browser-renderer.mjs';
import { sawCandidate } from './candidates.mjs';
const { chromium } = await import('playwright');
const b = await chromium.launch({ headless: true });
const rss = () => execSync("ps -eo rss,args | grep '[t]ype=renderer' | grep headless | awk '{s+=$1} END {print s}'").toString().trim() / 1024;
let r = await new BrowserRenderer({ browser: b }).start();
const code4 = (i) => `stack(${[0, 1, 2].map((k) => sawCandidate(i + k)).join(',')}, s("white").bandf(3000).gain(.1))`;
const row = { 0: Math.round(rss()) };
for (let i = 1; i <= 450; i++) { await r.render(code4(i), { begin: 0, end: 1, cps: 1, tail: 0.05 }); if (i % 150 === 0) row[i] = Math.round(rss()); }
await r.close(); r = await new BrowserRenderer({ browser: b }).start();
row.afterRecycle = Math.round(rss());
console.log(JSON.stringify({ test: 'leak', renderer_rss_mb_after_n_renders: row }));
await r.close(); await b.close();
