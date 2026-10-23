// The real Studio on a scratch Lab (:8779, profile "me") with a fake microphone: a Line, the Other picker, an Audio
// layer; prints what happened and any page errors, saves screenshots.
//   PLAYWRIGHT_BROWSERS_PATH=data/ext/pw-browsers data/ext/node22/bin/node apps/lab/tests/ui_fakemic.mjs \
//     apps/lab/tests/fakemic/line.wav /tmp/shot
import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const H = process.env.AURALIZE_HOME || path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../data');   // home.py
const { chromium } = await import(pathToFileURL(path.join(H, 'ext/render-poc/node_modules/playwright/index.mjs')).href);
const [file, out] = [process.argv[2], process.argv[3]];
const b = await chromium.launch({ args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', `--use-file-for-fake-audio-capture=${file}`, '--autoplay-policy=no-user-gesture-required'] });
const p = await b.newPage({ viewport: { width: 1280, height: 1000 } });
const errs = []; p.on('pageerror', (e) => errs.push(String(e))); p.on('console', (m) => { if (m.type() === 'error' && !/play\(\) request/.test(m.text())) errs.push(m.text()); });
await p.goto('http://127.0.0.1:8779/studio'); await p.waitForTimeout(1200);
await p.evaluate(() => { localStorage.setItem('auralize-profile', 'me'); }); 
const st = () => p.textContent('#status');
const waitFor = async (re, ms = 120000) => { const t0 = Date.now(); while (Date.now() - t0 < ms) { const s = await st(); if (re.test(s)) return s; await p.waitForTimeout(300); } return 'TIMEOUT: ' + await st(); };
const code = async () => (await p.textContent('#code')).split('\n').filter((x) => /note\(|s\("/.test(x)).map((x) => x.trim().slice(0, 120));
await p.keyboard.press('l'); await p.keyboard.press('r'); console.log('line ->', await waitFor(/notes on|error|Was it/));
console.log('sound list:', await p.$eval('.layer .snd', (s) => [...s.options].map((o) => o.textContent).join(' | ')));
await p.keyboard.press('o'); await p.waitForTimeout(300);
console.log('picker buttons:', (await p.$$('#pickpop .ib')).length, 'categories:', (await p.$$('#pickpop .pkcat')).length);
console.log('search box empty:', (await p.inputValue('#pksearch')) === ''); await p.screenshot({ path: out + '_picker.png' });
await p.click('#pickpop .ib[data-n="gm_viola"]'); console.log('viola ->', await waitFor(/→ Viola[^…]*$|error/));
await p.click('#pickpop .ib[data-n="gm_flute"]'); console.log('flute ->', await waitFor(/→ Flute[^…]*$|error/));
console.log('code:', JSON.stringify(await code()));
await p.keyboard.press('Escape');
console.log('sound list now:', await p.$eval('.layer .snd', (s) => [...s.options].map((o) => (o.selected ? '*' : '') + o.textContent).join(' | ')));
await p.keyboard.press('a'); await p.keyboard.press('r'); console.log('audio ->', await waitFor(/your recording is a layer|error|nothing heard/));
console.log('code:', JSON.stringify(await code()));
console.log('layers:', await p.$$eval('.layer', (ls) => ls.map((l) => l.querySelector('.lname input').value + ' / ' + l.querySelector('.k').textContent)));
await p.waitForTimeout(1500); await p.screenshot({ path: out + '_audio.png' });
console.log('playing:', await p.evaluate(() => playing && !!loop));
console.log('errors:', errs.length ? errs : 'none'); await b.close();
