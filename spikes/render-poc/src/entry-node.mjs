import './install-globals-node.mjs';
import { core } from './render-core.mjs';
export * from './render-core.mjs';
export { encodeWav } from './wav.mjs';

// Runs after every Strudel module has been evaluated (see install-globals-node.mjs).
// superdough/reverbGen.mjs does `window.filterNode = filter` whenever a reverb IR is generated.
if (typeof globalThis.window === 'undefined') {
  globalThis.window = { addEventListener() {}, removeEventListener() {}, postMessage() {} };
}
// Visualisation methods (@strudel/draw) need requestAnimationFrame/canvas: make them no-ops.
for (const m of ['draw', 'pianoroll', '_pianoroll', 'punchcard', '_punchcard', 'scope', '_scope', 'tscope', 'fscope', 'spectrum', '_spectrum', 'spiral', '_spiral', 'pitchwheel', '_pitchwheel', 'markcss']) {
  core.Pattern.prototype[m] = function () {
    return this;
  };
}
