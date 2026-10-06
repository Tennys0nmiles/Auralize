// Films showcase.html frame by frame (window.setT) into ffmpeg, with the soundtrack: exact sync, no screen recorder.
//   node capture.mjs <showcase.html> <soundtrack.wav> <out.mp4> <seconds> [fps=30]
import { chromium } from '/mnt/data/Auralize/ext/render-poc/node_modules/playwright/index.mjs';
import { spawn } from 'node:child_process';
const [html, wav, out, secs, fpsArg] = process.argv.slice(2);
const fps = Number(fpsArg || 30), frames = Math.ceil(Number(secs) * fps);
if (process.env.STILLS) {   // a few PNG frames to check the layout: STILLS=t1,t2,... (seconds); out = a folder
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1280, height: 720 } }); const errs = [];
  p.on('pageerror', (e) => errs.push(String(e))); await p.goto('file://' + html); await p.waitForFunction(() => window.ready);
  for (const t of process.env.STILLS.split(',').map(Number)) { await p.evaluate((t) => window.setT(t), t); await p.screenshot({ path: `${out}/still-${t.toFixed(1)}.png` }); }
  await b.close(); console.log('stills written', errs.length ? errs : ''); process.exit(errs.length ? 1 : 0);
}
const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-', '-i', wav,
  '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out],
  { stdio: ['pipe', 'inherit', 'inherit'] });
const done = new Promise((res, rej) => ff.on('close', (c) => (c === 0 ? res() : rej(new Error('ffmpeg exited ' + c)))));
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1.5 });   // 1920x1080 frames
const errs = []; p.on('pageerror', (e) => errs.push(String(e)));
await p.goto('file://' + html); await p.waitForFunction(() => window.ready);
const t0 = Date.now();
for (let f = 0; f < frames; f++) {
  await p.evaluate((t) => window.setT(t), f / fps);
  const img = await p.screenshot({ type: 'jpeg', quality: 92 });
  if (!ff.stdin.write(img)) await new Promise((r) => ff.stdin.once('drain', r));
  if (f % (fps * 10) === 0) process.stdout.write(`  frame ${f}/${frames} (${Math.round((Date.now() - t0) / 1000)} s)\n`);
}
ff.stdin.end(); await b.close(); await done;
if (errs.length) { console.error('page errors:', errs); process.exit(1); }
