// Studio front end against simulated endpoints (no server needed): Other instrument picker, mouse editing, the mic
// test button, Audio mode, greyed-out words. 27 checks.
//   PLAYWRIGHT_BROWSERS_PATH=data/ext/pw-browsers data/ext/node22/bin/node apps/lab/tests/ui_mock.mjs \
//     apps/lab/studio.html apps/lab/tests/fakemic/line.wav apps/lab/tests/fakemic/line.wav /tmp/shot
import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const H = process.env.AURALIZE_HOME || path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../data');   // home.py
const { chromium } = await import(pathToFileURL(path.join(H, 'ext/render-poc/node_modules/playwright/index.mjs')).href);
import fs from 'node:fs';
const [html, wav, mic, shot] = [fs.readFileSync(process.argv[2]), fs.readFileSync(process.argv[3]), process.argv[4], process.argv[5]];
const b = await chromium.launch({ args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', `--use-file-for-fake-audio-capture=${mic}`, '--autoplay-policy=no-user-gesture-required'] });
const p = await b.newPage({ viewport: { width: 1280, height: 1000 } }); const errs = [], calls = [];
p.on('pageerror', (e) => errs.push(String(e))); p.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
const WORDS = [['bright', 'Brightness', 'darker', 'brighter'], ['air', 'Air', 'less breath', 'more breath'], ['space', 'Space', 'drier', 'more reverb']].map(([key, label, less, more]) => ({ key, label, less, more, hint: '' }));
const INST = [['gm_acoustic_bass', 'Acoustic bass', 'Bass'], ['gm_flute', 'Flute', 'Woodwind'], ['gm_oboe', 'Oboe', 'Woodwind'], ['gm_viola', 'Viola', 'Strings']].map(([name, label, category]) => ({ name, label, category, n: 1 }));
const TAKES = {
  T0: { mode: 'rhythm', hits: [{ step: 0, cls: 'kick', vel: 1 }] },
  T1: { mode: 'instrument', notes: [{ midi: 50, s0: 0, s1: 4 }, { midi: 52, s0: 8, s1: 12 }], options: [{ name: 'gm_acoustic_bass', label: 'Acoustic bass', how: 'your calibration', code: 'note("d3")' }, { name: 'gm_viola', label: 'Viola', how: 'sound match', code: 'x' }, { name: 'gm_oboe', label: 'Oboe', how: 'sound match', code: 'x' }] },
  T2: { mode: 'audio', env: Array.from({ length: 240 }, (_, i) => Math.abs(Math.sin(i / 9)) * 0.3), code: 's("rec_x").slow(2)', silent: false },
};
let layers = [{ id: 'T1:opt1', take: 'T1', which: 'opt1', mode: 'instrument', kind: 'line', name: 'Instrument · Acoustic bass', code: 'note("d3")', bars: 2, gain: 1 },
  { id: 'L0', take: 'T0', which: 'kit', mode: 'rhythm', kind: 'beat', name: 'Drums · kit', code: 's("bd")', bars: 2, gain: 1 }];
const J = (route, o) => route.fulfill({ contentType: 'application/json', body: JSON.stringify(o) });
await p.route('http://localhost:8799/**', async (route) => {
  const u = new URL(route.request().url()), m = route.request().method(), body = route.request().postData(); calls.push(m + ' ' + u.pathname + u.search + (body && body.length < 300 ? ' ' + body : ''));
  if (u.pathname === '/studio') return route.fulfill({ contentType: 'text/html', body: html });
  if (u.pathname.startsWith('/files/')) return route.fulfill({ contentType: 'audio/wav', body: wav });
  if (u.pathname === '/api/config') return J(route, { latency_ms: 300 });
  if (u.pathname === '/api/profile') return J(route, { name: 'me', onboarded: true, headphones: true });
  if (u.pathname === '/api/projects') return J(route, { current: 'p1', order: ['p1'], projects: { p1: { name: 'Song 1' } } });
  if (u.pathname === '/api/song') return J(route, { current: 'A', order: ['A'], loops: { A: { name: 'Loop A', bars: 2, layers: layers.length } }, song: [], cycles: 0, bpm: 90 });
  if (u.pathname === '/api/favorites') return J(route, { favorites: [] });
  if (u.pathname === '/api/adjectives') return J(route, { words: WORDS, ...(u.searchParams.get('layer') ? { can: { bright: [true, true], air: [false, false], space: [false, true] } } : {}) });
  if (u.pathname === '/api/instruments') return J(route, { categories: ['Bass', 'Strings', 'Woodwind'], presets: INST });
  if (u.pathname === '/api/take') return J(route, TAKES[u.searchParams.get('id')] || {});
  if (u.pathname === '/api/track' && m === 'GET') return J(route, { bpm: 90, layers, code: 'x' });
  if (u.pathname === '/api/track') { layers = JSON.parse(body).layers; return J(route, { bpm: 90, layers, code: 'x' }); }
  if (u.pathname === '/api/track_render') return J(route, { file: 'x.wav', loop_cycles: 2, bpm: 90 });
  if (u.pathname === '/api/layer_instrument') { const r = JSON.parse(body); layers = layers.map((l) => l.id === r.id ? { ...l, which: 'gm:' + r.name, others: [r.name, ...(l.others || [])].filter((x, i, a) => a.indexOf(x) === i), code: `note("d3").s("${r.name}")` } : l); return J(route, { bpm: 90, layers, code: 'x' }); }
  if (u.pathname === '/api/analyze') return J(route, { id: 'T2', ...TAKES.T2 });
  if (u.pathname === '/api/track_add') { layers = layers.concat([{ id: 'T2:audio', take: 'T2', which: 'audio', mode: 'audio', kind: 'audio', name: 'Audio · recording', code: 's("rec_x").slow(2)', bars: 2 }]); return J(route, { bpm: 90, layers, layer: 'T2:audio' }); }
  if (u.pathname === '/api/layer_edit') { const r = JSON.parse(body); layers = layers.map((l) => l.id === r.id ? { ...l, ...r } : l); return J(route, { bpm: 90, layers, code: 'x' }); }
  return J(route, {});
});
await p.goto('http://localhost:8799/studio'); await p.waitForTimeout(1500);
let fails = 0; const check = (n, c, info = '') => { if (!c) fails++; console.log((c ? 'PASS ' : 'FAIL ') + n, info); };
const sndOpts = () => p.$eval('.layer[data-i="0"] .snd', (s) => [...s.options].map((o) => (o.selected ? '*' : '') + o.textContent));
console.log('line sound list:', await sndOpts());
check('suggestion from this user\'s examples says (learned)', (await sndOpts())[0].includes('(learned)'));
check('Other instrument… is the last entry', (await sndOpts()).at(-1).endsWith('Other instrument…'));
// 1. Other: O opens the picker, search, Enter picks
await p.keyboard.press('o'); await p.waitForTimeout(200);
check('O opens the picker with every instrument', !(await p.$eval('#pickpop', (x) => x.hidden)) && (await p.$$('#pickpop .ib')).length === 4);
await p.fill('#pksearch', 'flu'); await p.waitForTimeout(100);
const vis = await p.$$eval('#pickpop .ib', (bs) => bs.filter((x) => !x.hidden).map((x) => x.textContent));
check('search narrows the list', vis.length === 1 && vis[0] === 'Flute', vis);
await p.keyboard.press('Enter'); await p.waitForTimeout(600);
check('Enter plays the layer on it (POST layer_instrument)', calls.some((c) => c.includes('/api/layer_instrument') && c.includes('gm_flute')));
check('the browsed instrument is selected in the sound list', (await sndOpts()).some((o) => o === '*4. Flute (other)'), await sndOpts());
check('picker stays open to try others; marks the current one', !(await p.$eval('#pickpop', (x) => x.hidden)) && (await p.$eval('#pickpop .ib.on', (x) => x.textContent)) === 'Flute');
await p.keyboard.press('Escape'); check('Esc closes it', await p.$eval('#pickpop', (x) => x.hidden));
await p.selectOption('.layer[data-i="0"] .snd', { label: `${(await sndOpts()).length}. Other instrument…` }); await p.waitForTimeout(200);
check('choosing "Other instrument…" in the list opens the picker; the list keeps the current sound', !(await p.$eval('#pickpop', (x) => x.hidden)) && (await sndOpts()).some((o) => o.startsWith('*') && o.includes('Flute')), await sndOpts());
await p.click('#pkclose');
// 2. mouse editing in the piano roll
await p.click('.layer[data-i="0"] .edit'); await p.waitForTimeout(300);
const box = await (await p.$('#editor canvas')).boundingBox();
const at = (st, m) => p.evaluate(([st, m]) => { const G = edGeom(document.querySelector('#editor canvas')); return [G.X(st), G.Y(m)]; }, [st, m]);
const drag = async (a, z) => { await p.mouse.move(box.x + a[0], box.y + a[1]); await p.mouse.down(); for (let k = 1; k <= 6; k++) await p.mouse.move(box.x + a[0] + (z[0] - a[0]) * k / 6, box.y + a[1] + (z[1] - a[1]) * k / 6); await p.mouse.up(); await p.waitForTimeout(80); };
const notes = () => p.evaluate(() => ed.notes.map((n) => `${n.s0}-${n.s1}:${n.midi}`).join(' '));
console.log('notes before:', await notes());
let [x0, y0] = await at(2, 50), [x1, y1] = await at(4, 51); await drag([x0, y0], [x1, y1]);
check('drag a note: 2 steps later, 1 up', (await notes()) === '2-6:51 8-12:52', await notes());
[x0, y0] = await at(5.85, 51); [x1] = await at(8, 51); await drag([x0, y0], [x1, y0]);
check('drag its right end: longer', (await notes()) === '2-8:51 8-12:52', await notes());
[x0, y0] = await at(20.5, 55); [x1] = await at(24.5, 55); await drag([x0, y0], [x1, y0]);
check('drag on empty space: draws a note', (await notes()).includes('20-25:55'), await notes());
[x0, y0] = await at(14.5, 45); await p.mouse.click(box.x + x0, box.y + y0); await p.waitForTimeout(80);
check('a click on empty space: nothing new, nothing selected', (await notes()).split(' ').length === 3 && (await p.evaluate(() => ed.sel)) === null);
await p.keyboard.press('Escape');
// 3. beat grid: drag to paint, drag to erase
await p.click('.layer[data-i="1"] .edit'); await p.waitForTimeout(300);
const bb = await (await p.$('#editor canvas')).boundingBox();
const cell = (st, row) => p.evaluate(([st, row]) => { const G = edGeom(document.querySelector('#editor canvas')); return [G.X(st + 0.5), 4 + G.rowH * (row + 0.5)]; }, [st, row]);
const hits = () => p.evaluate(() => ed.hits.filter((h) => h.cls === 'snare').map((h) => h.step).sort((a, z) => a - z).join(','));
let [a0, b0] = await cell(4, 1), [a1] = await cell(7, 1);
await p.mouse.move(bb.x + a0, bb.y + b0); await p.mouse.down(); for (let k = 1; k <= 6; k++) await p.mouse.move(bb.x + a0 + (a1 - a0) * k / 6, bb.y + b0); await p.mouse.up();
check('beat grid: drag paints hits', (await hits()) === '4,5,6,7', await hits());
[a0, b0] = await cell(5, 1); [a1] = await cell(6, 1);
await p.mouse.move(bb.x + a0, bb.y + b0); await p.mouse.down(); await p.mouse.move(bb.x + a1, bb.y + b0, { steps: 4 }); await p.mouse.up();
check('beat grid: drag from a hit erases', (await hits()) === '4,7', await hits());
await p.keyboard.press('Escape');
// 4. the mic test button: on shows the level, off releases the mic, on again works (the capture worklet loads once)
check('mic starts off', (await p.textContent('#mic')).includes('mic off') && (await p.textContent('#lvl')) === '');
const meter = async (ms) => { let w = 0, lv = '', seen = new Set(); for (let i = 0; i < ms / 50; i++) { await p.waitForTimeout(50); w = Math.max(w, parseFloat(await p.$eval('#meter>div', (x) => x.style.width) || 0)); lv = await p.textContent('#lvl'); seen.add(lv); } return [w, lv, [...seen]]; };
await p.click('#mic'); let [w, lv, seen] = await meter(4500);   // the fake mic: 3 s of room noise (-41 dB), then singing (peaks -14 dB)
check('click: mic on, the bar moves, the level is shown in words and dB', (await p.textContent('#mic')).includes('mic on') && w > 0 && seen.every((x) => /^(silent|quiet|good|too loud) -?\d+ dB$/.test(x)), `bar ${w.toFixed(0)}%, status "${await p.textContent('#status')}"`);
check('room noise reads quiet (about -41 dB), the singing good (about -14 dB)', seen.some((x) => /^quiet -4[0-6] dB$/.test(x)) && seen.some((x) => /^good -1[3-6] dB$/.test(x)), seen.join(' | '));
await p.click('#mic'); await p.waitForTimeout(200);
check('click again: mic off, the mic is released, meter cleared', (await p.textContent('#mic')).includes('mic off') && await p.evaluate(() => stream === null && micNodes.length === 0) && (await p.textContent('#lvl')) === '' && (await p.$eval('#meter>div', (x) => x.style.width)) === '0px');
await p.click('#mic'); [w, lv] = await meter(1200);
check('and on again', (await p.textContent('#mic')).includes('mic on') && w > 0 && lv !== '', `bar ${w.toFixed(0)}%, "${lv}"`);
await p.click('#mic'); await p.waitForTimeout(200);
check('the button keeps no focus (Space still plays) and its tooltip keeps the latency', await p.evaluate(() => document.activeElement === document.body) && (await p.getAttribute('#mic', 'title')).includes('latency 300 ms'));
// 5. Audio mode (records with the mic turned off just before: it turns on again by itself)
await p.keyboard.press('a'); check('A selects Audio', await p.$eval('#intent button[data-i="audio"]', (x) => x.classList.contains('on')));
await p.keyboard.press('r');
for (let i = 0; i < 200 && !/your recording is a layer|error/.test(await p.textContent('#status')); i++) await p.waitForTimeout(100);
console.log('status:', await p.textContent('#status'));
check('the take is analysed as audio', calls.some((c) => c.includes('/api/analyze') && c.includes('mode=audio')));
check('an Audio layer: no instrument controls, no editor', await p.$eval('.layer[data-i="2"]', (d) => d.querySelector('.k').textContent.startsWith('audio') && !d.querySelector('.edit') && !d.querySelector('.oct') && !d.querySelector('.star') && d.querySelector('.snd').options.length === 1));
check('named Audio', (await p.$eval('.layer[data-i="2"] .lname input', (x) => x.value)) === 'Audio');
await p.click('.layer[data-i="2"] .adj'); await p.waitForTimeout(400);
check('Adjust: words the sound can\'t do are greyed out', await p.$eval('#adjpop', (P) => P.querySelector('input[data-k="air"][data-d="1"]').disabled && P.querySelector('input[data-k="space"][data-d="-1"]').disabled && !P.querySelector('input[data-k="space"][data-d="1"]').disabled));
await p.screenshot({ path: shot });
console.log('errors:', errs.length ? errs : 'none'); console.log(fails ? `${fails} FAILED` : 'ALL PASS'); await b.close();
