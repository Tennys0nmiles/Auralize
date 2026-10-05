import * as render from './render-core.mjs';
import { encodeWav } from './wav.mjs';
window.auralize = { ...render, encodeWav };
