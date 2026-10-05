# render-poc: offline, headless rendering of Strudel code to WAV

Proof of concept for Auralize. It renders Strudel REPL code with **superdough** (Strudel's default
audio engine), built from the Strudel repo at `/mnt/data/Auralize/ext/strudel` (Codeberg `uzu/strudel`,
commit `0a6d61e1`, 2026-10-04). There are two routes, and both work:

| route | engine | entry |
|---|---|---|
| **browser** (recommended) | headless Chromium (Playwright): native Web Audio + AudioWorklet, the same engine strudel.cc uses | `render-browser.mjs`, `browser-renderer.mjs` |
| **node** | Node 22 + `node-web-audio-api` 2.2.0 (a Rust Web Audio implementation) | `render-node.mjs` |

Both routes run the same bundle source: `src/render-core.mjs`, which is engine-agnostic. It follows
the logic of `renderPatternAudio()` in `packages/webaudio/webaudio.mjs`.

## Setup (already done on this machine)

```sh
export PATH=/mnt/data/Auralize/ext/node22/bin:$PATH          # Node v22.23.3 tarball (node-web-audio-api needs Node >= 22)
export npm_config_cache=/mnt/data/Auralize/ext/.npm-cache
export PLAYWRIGHT_BROWSERS_PATH=/mnt/data/Auralize/ext/pw-browsers
cd /mnt/data/Auralize/ext/render-poc
npm install                                                    # node-web-audio-api, esbuild, playwright (+ npm strudel pkgs, unused)
npx playwright install chromium-headless-shell
# Strudel workspace deps (needed by the bundler):
cd ../strudel && npx -y pnpm@9 install --store-dir /mnt/data/Auralize/ext/.pnpm-store \
  --filter "superdough..." --filter "@strudel/webaudio..." --filter "@strudel/transpiler..." --filter "@strudel/soundfonts..." --filter "@strudel/monorepo"
cd ../render-poc && node build.mjs        # -> dist/strudel-node.mjs, dist/strudel-browser.js, dist/worklets/*.js
```

`build.mjs` bundles the repo **sources**, not the npm releases (npm 1.3.0 / 1.2.6 date from Jan 2026
and differ from HEAD). It does this with esbuild and a small plugin that replaces Vite's
`?audioworklet` imports: it builds an IIFE worklet file and, by default, prepends a seeded
`Math.random` to it (`--no-seed` turns this off).

## Render

```sh
# synth (sawtooth through an enveloped low-pass)
node render-browser.mjs --code 'note("c3 e3 g3 c4").s("sawtooth").lpf(800).lpenv(4).decay(.2)' --cycles 1 --out out/saw-browser.wav
node render-node.mjs    --code 'note("c3 e3 g3 c4").s("sawtooth").lpf(800).lpenv(4).decay(.2)' --cycles 1 --out out/saw-node.wav
# samples from a local folder (strudel.json with relative paths; here the vendored uzu-drumkit)
node render-browser.mjs --code 's("bd sd hh hh")' --samples samples/uzu-drumkit/strudel.json --out out/drums-browser.wav
node render-node.mjs    --code 's("bd sd hh hh").room(.5)' --samples samples/uzu-drumkit/strudel.json --tail 2 --out out/drums-room-node.wav
# options: --cps <n> (default: from code / 0.5)  --sr 48000  --tail <s>  --seed <int>  --pcm16  --file code.strudel  --verbose
python3 analyze.py out/saw-node.wav out/saw-browser.wav    # onsets/pitch + sample-exact comparison
```

## Benchmarks

```sh
node bench/bench-node.mjs startup | candidates <saw|supersaw|sample> <always|auto> [N] | batch <kind> [N] [auto] | parallel <kind> 1,2,4,8 [N] | throughput [cycles]
node bench/bench-browser.mjs startup | candidates <kind> [N] [always|auto] | batch <kind> [N] | parallel <kind> 1,2,4,8 [N] | throughput [cycles] | long '<code>' 1 4 16
```

The candidates are in `bench/candidates.mjs`: one-second, one-note renders with parameters that
vary per candidate.

## Notes and gotchas found while doing this (details are in the audit, 05-strudel-audit.md)

- **Render one candidate per small OfflineAudioContext. Don't batch them into one long context.**
  superdough frees voice nodes from `onended` callbacks, and those can't run during an offline
  render. Every voice's nodes therefore stay in the graph for the whole render, and the cost grows
  quadratically. This happens in both engines.
- node-web-audio-api: native nodes (oscillator, biquad, gain) are very fast, but **AudioWorklet
  nodes are very slow** (about 0.1–0.4 s per node per second of audio). Use the browser route for
  supersaw, pulse, ladder, crush, distort, LFOs and other worklet-based features.
- AudioWorklet needs a secure context: the browser page is served from intercepted
  `http://localhost:7357`.
- In Node, `window` must stay undefined while the modules load (otherwise DOM code paths run). A
  stub is installed afterwards, because `reverbGen.mjs` writes `window.filterNode`.
- superdough generates the reverb impulse response asynchronously in a nested
  OfflineAudioContext. `render-core.mjs` waits for it before calling `startRendering()`.
- `Math.random` is seeded per render, in the main thread and in the worklet bundle. Noise buffers
  are pre-generated once with a fixed seed.

## Session 2 additions (2026-10-05)

- **Deterministic by default:** `BrowserRenderer` ignores `ended` events on source nodes inside the page. superdough frees voices from those callbacks, and during an offline render Chromium fires them at run-dependent times, which made `vowel` renders non-deterministic. Option `deterministic: false` restores the old behaviour. Test: `node bench/determinism.mjs`.
- **Page recycling:** each render leaks ~2 MB in the page (`node bench/leak.mjs`); `BrowserRenderer` restarts its page every `recycleEvery` (default 100) renders and re-registers sample maps.
- **Unseeded renders:** `render(code, {seed: null})` leaves the main thread's `Math.random` native (the worklet bundle stays seeded unless built with `--no-seed`).
- **Chunked long renders:** `render-chunked.mjs` renders windows of N cycles plus a tail in separate contexts across K pages and overlap-adds (`node bench/bench-chunked.mjs`): 61 s of dense music in 4.4 s instead of 56 s.
- **Batch render server for search loops:** `node render-server.mjs 8` reads `{codes, cps, tail}` JSON lines and returns float32 buffers; used by `cmaes_vocal.py` (run with `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`, or BLAS threads starve Chromium).
- Results of all session-2 benchmarks: `bench/results-session2.jsonl`.
