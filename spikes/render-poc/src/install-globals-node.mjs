// Must be evaluated BEFORE any superdough module: superdough's vowel.mjs, feedbackdelay.mjs and
// reverb.mjs check `typeof GainNode/DelayNode/AudioContext !== 'undefined'` at import time and
// subclass / patch the global Web Audio classes.
import * as webaudio from 'node-web-audio-api';
import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';

for (const [k, v] of Object.entries(webaudio)) {
  if (k !== 'default' && k !== 'mediaDevices' && globalThis[k] === undefined) globalThis[k] = v;
}

// NOTE: `window` must stay undefined while the Strudel modules are evaluated (several modules
// switch to DOM code paths at import time when `window` exists). entry-node.mjs installs a
// small stub afterwards, because superdough's reverbGen.mjs writes `window.filterNode` at runtime.

// node-web-audio-api's AudioWorklet.addModule() accepts file paths, http(s) and blob: URLs but
// not data: URLs. Convert data: URLs (as produced by Strudel's vite build) to blob: URLs.
const origAddModule = webaudio.AudioWorklet?.prototype?.addModule;
if (origAddModule) {
  webaudio.AudioWorklet.prototype.addModule = function (url, ...rest) {
    if (typeof url === 'string' && url.startsWith('data:')) {
      const comma = url.indexOf(',');
      const meta = url.slice(5, comma);
      const payload = url.slice(comma + 1);
      const text = meta.endsWith(';base64') ? Buffer.from(payload, 'base64').toString('utf8') : decodeURIComponent(payload);
      url = URL.createObjectURL(new Blob([text], { type: 'text/javascript' }));
    }
    return origAddModule.call(this, url, ...rest);
  };
}

// Node's fetch() has no file:// support; superdough loads samples with fetch(url).
// Allow file:// URLs so local sample packs work without an HTTP server.
const origFetch = globalThis.fetch;
globalThis.fetch = async (input, init) => {
  const url = typeof input === 'string' ? input : input?.url;
  if (url && url.startsWith('file://')) {
    const data = await readFile(fileURLToPath(url.replace('%23', '#')));
    return new Response(data, { status: 200 });
  }
  return origFetch(input, init);
};
