// In-page scoring for analysis-by-synthesis (Step A, session 3).
// The target's spectrograms are computed once (setTarget) and cached; each candidate render is
// scored here, so only a few numbers leave the page instead of the rendered audio.
//
// Loss = the session-2 spike loss (level-normalised multi-resolution STFT: spectral convergence
// + mean |log magnitude difference|), at configurable FFT sizes (default 1024/256/64 at 24 kHz,
// i.e. the 2048/512/128 window lengths of the 48 kHz spike, in milliseconds). Hann window
// (symmetric, = numpy.hanning), hop n/4, no padding: identical framing to pilot2.mss().

// ---- fast natural log (float32 exponent + degree-5 minimax-style polynomial on the mantissa) -----
// max abs error ~3e-5 over the range we use; only used for the candidate side of the log-L1 term.
const _f = new Float32Array(1), _i = new Int32Array(_f.buffer);
function fastLog(x) {
  _f[0] = x;
  const i = _i[0];
  const e = ((i >> 23) & 255) - 127;
  _i[0] = (i & 0x007fffff) | 0x3f800000;
  const m = _f[0] - 1; // [0,1)
  // log2(1+m) polynomial (fitted), then * ln 2
  const p = m * (1.4425449 + m * (-0.7181452 + m * (0.4575485 + m * (-0.2779042 + m * (0.121797 + m * -0.0258411)))));
  return (e + p) * 0.6931471805599453;
}
export { fastLog };
let useFastLog = true;
export function setFastLog(v) { useFastLog = !!v; }

// ---- real FFT (radix-2, n/2-point complex FFT + split) -----------------------------------
const fftCache = new Map();
function makeFFT(n) {
  if (fftCache.has(n)) return fftCache.get(n);
  const h = n >> 1; // complex size
  const rev = new Uint32Array(h);
  const bits = Math.log2(h);
  for (let i = 0; i < h; i++) {
    let r = 0;
    for (let b = 0; b < bits; b++) r |= ((i >> b) & 1) << (bits - 1 - b);
    rev[i] = r;
  }
  const cosT = new Float64Array(h / 2 || 1), sinT = new Float64Array(h / 2 || 1);
  for (let i = 0; i < h / 2; i++) {
    cosT[i] = Math.cos((2 * Math.PI * i) / h);
    sinT[i] = -Math.sin((2 * Math.PI * i) / h);
  }
  const wr = new Float64Array(h + 1), wi = new Float64Array(h + 1); // e^{-2 pi i k / n}
  for (let k = 0; k <= h; k++) {
    wr[k] = Math.cos((2 * Math.PI * k) / n);
    wi[k] = -Math.sin((2 * Math.PI * k) / n);
  }
  const win = new Float64Array(n); // numpy.hanning(n): symmetric
  for (let i = 0; i < n; i++) win[i] = 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / (n - 1));
  const re = new Float64Array(h), im = new Float64Array(h);
  // mag(frame from x at offset, out[0..h]) : |rfft(x[off:off+n] * win)|
  function mag(x, off, out) {
    for (let i = 0; i < h; i++) {
      const j = rev[i];
      re[j] = x[off + 2 * i] * win[2 * i];
      im[j] = x[off + 2 * i + 1] * win[2 * i + 1];
    }
    for (let size = 2; size <= h; size <<= 1) {
      const half = size >> 1, step = h / size;
      for (let s = 0; s < h; s += size) {
        for (let k = 0; k < half; k++) {
          const c = cosT[k * step], sn = sinT[k * step];
          const a = s + k, b = a + half;
          const tr = re[b] * c - im[b] * sn, ti = re[b] * sn + im[b] * c;
          re[b] = re[a] - tr; im[b] = im[a] - ti;
          re[a] += tr; im[a] += ti;
        }
      }
    }
    for (let k = 0; k <= h; k++) {
      const k1 = k % h, k2 = (h - k) % h;
      const ar = re[k1], ai = im[k1], br = re[k2], bi = -im[k2]; // b = conj(Z[h-k])
      const er = 0.5 * (ar + br), ei = 0.5 * (ai + bi);
      // o = (a - b) / (2i) = -i (a - b) / 2
      const or = 0.5 * (ai - bi), oi = -0.5 * (ar - br);
      const xr = er + wr[k] * or - wi[k] * oi, xi = ei + wr[k] * oi + wi[k] * or;
      out[k] = Math.sqrt(xr * xr + xi * xi);
    }
  }
  const f = { n, h, mag };
  fftCache.set(n, f);
  return f;
}

// |STFT| as a flat Float64Array [frames * (n/2+1)], hop n/4, frames = 1 + floor((L - n)/hop)
export function stftMag(x, n, L = x.length) {
  const fft = makeFFT(n);
  let src = x;
  if (L < n) {
    src = new Float64Array(n);
    src.set(x.subarray(0, L));
    L = n;
  }
  const hop = n >> 2, bins = (n >> 1) + 1;
  const frames = 1 + Math.floor((L - n) / hop);
  const out = new Float64Array(frames * bins);
  const tmp = new Float64Array(bins);
  for (let f = 0; f < frames; f++) {
    fft.mag(src, f * hop, tmp);
    out.set(tmp, f * bins);
  }
  return { mag: out, frames, bins };
}

function rmsNormalize(x, L) {
  let s = 0;
  for (let i = 0; i < L; i++) s += x[i] * x[i];
  const g = 0.1 / (Math.sqrt(s / L) + 1e-9);
  const y = new Float64Array(L);
  for (let i = 0; i < L; i++) y[i] = x[i] * g;
  return y;
}

// ---- band pooling for least-squares residuals (LM polish) ---------------------------------
// Triangular-free rectangular bands on a mel-like scale, pooled in power, returned as log10.
function bandEdges(bins, sr, n, nb) {
  const mel = (f) => 2595 * Math.log10(1 + f / 700), imel = (m) => 700 * (10 ** (m / 2595) - 1);
  const top = mel(sr / 2), edges = [];
  for (let b = 0; b <= nb; b++) edges.push(Math.min(bins, Math.max(1, Math.round((imel((top * b) / nb) * n) / sr))));
  const out = [];
  let lo = 0;
  for (let b = 1; b <= nb; b++) {
    const hi = Math.max(edges[b], lo + 1);
    if (hi > bins) break;
    out.push([lo, hi]);
    lo = hi;
  }
  if (lo < bins) out.push([lo, bins]);
  return out;
}

// ---- targets ------------------------------------------------------------------------------
const targets = new Map();
const DEF = { ffts: [1024, 256, 64], eps: 1e-4, bands: { 1024: 48, 256: 32, 64: 16 }, sr: 24000 };

export function setTarget(id, samples, opts = {}) {
  const o = { ...DEF, ...opts };
  const L = samples.length;
  const y = rmsNormalize(samples, L);
  const per = o.ffts.map((n) => {
    const { mag, frames, bins } = stftMag(y, n);
    let norm = 0;
    const logm = new Float64Array(mag.length);
    for (let i = 0; i < mag.length; i++) {
      norm += mag[i] * mag[i];
      logm[i] = Math.log(mag[i] + o.eps);
    }
    const edges = bandEdges(bins, o.sr, n, o.bands[n] ?? 24);
    const blog = pool(mag, frames, bins, edges);
    return { n, frames, bins, mag, logm, norm: Math.sqrt(norm), edges, blog };
  });
  const feat = featuresOf(samples, L, o.sr, o.fmax || 1000);
  const featW = { ...FEAT_W, ...(o.featW ?? {}) };
  // Optional per-user profile (L16): the take's noisiness is read on the user's own mmm..hhh scale and mapped
  // to a synth scale (tonal -8 .. noisy -1 log flatness); absolute brightness is compared against a synth
  // target computed from the user's ooh..eee scale (alphaTarget, dB). No profile = default behaviour.
  // Without a profile a default voice scale is used (voices are always much noisier than synth tones, so raw
  // flatness comparisons made the search add noise beds: owner, 'too much white noise/static').
  const pr = o.profile ?? (o.mode === 'feat' ? { flat: { mmm: -6.5, hhh: -3.0 } } : null);
  if (pr && pr.flat && pr.flat.hhh > pr.flat.mmm) {
    for (let i = 0; i < feat.lflat.length; i++) {
      const q = Math.min(1, Math.max(0, (feat.lflat[i] - pr.flat.mmm) / (pr.flat.hhh - pr.flat.mmm)));
      feat.lflat[i] = -8 + 7 * q;
    }
  }
  targets.set(id, { L, per, o, feat, featW, alphaTarget: o.profile ? o.profile.alphaTarget : undefined, flatMapped: !!(pr && pr.flat) });
  const voiced = feat.f0c.filter((v) => !Number.isNaN(v));
  return { L, sizes: per.map((p) => [p.n, p.frames, p.bins, p.edges.length]), mode: o.mode ?? 'mss',
           feat: { attack: feat.attack, voicedFrac: voiced.length / Math.max(1, feat.f0c.length), f0frames: feat.f0c.length,
                   medianF0: voiced.length ? 440 * 2 ** ([...voiced].sort((a, b) => a - b)[voiced.length >> 1] / 1200) : null } };
}

function pool(mag, frames, bins, edges) {
  const nb = edges.length, out = new Float64Array(frames * nb);
  for (let f = 0; f < frames; f++) {
    const base = f * bins;
    for (let b = 0; b < nb; b++) {
      let p = 0;
      const [lo, hi] = edges[b];
      for (let k = lo; k < hi; k++) p += mag[base + k] * mag[base + k];
      out[f * nb + b] = Math.log10(p + 1e-8);
    }
  }
  return out;
}

// Score one candidate (Float32Array mono at the target's rate).
// returns { loss, sc[], logl1[] } and, if residual, a Float32Array least-squares residual whose
// squared norm approximates the loss's structure: per resolution, (X-Y)/||Y|| (linear part) on
// pooled bands and the pooled log-power difference.
export function scoreSamples(id, x, { residual = false, mode } = {}) {
  const T = targets.get(id);
  if (!T) throw new Error(`unknown target ${id}`);
  const L = T.L;
  let xx = x;
  if (x.length < L) {
    xx = new Float64Array(L);
    xx.set(x);
  }
  if ((mode ?? T.o.mode) === 'feat') {
    const C = featuresOf(xx, L, T.o.sr, T.o.fmax || 1000);
    const r = featLoss(T.feat, C, T.featW, residual);
    return { loss: r.loss, parts: r.parts, residual: r.residual };
  }
  const c = rmsNormalize(xx, L);
  let tot = 0;
  const sc = [], logl1 = [];
  const resParts = [];
  for (const P of T.per) {
    const { mag } = stftMag(c, P.n, L);
    let d2 = 0, l1 = 0;
    for (let i = 0; i < mag.length; i++) {
      const d = mag[i] - P.mag[i];
      d2 += d * d;
      l1 += Math.abs((useFastLog ? fastLog(mag[i] + T.o.eps) : Math.log(mag[i] + T.o.eps)) - P.logm[i]);
    }
    const s = Math.sqrt(d2) / (P.norm + 1e-9), l = l1 / mag.length;
    sc.push(s);
    logl1.push(l);
    tot += s + l;
    if (residual) {
      const blog = pool(mag, P.frames, P.bins, P.edges);
      const r = new Float32Array(blog.length);
      const w = 1 / Math.sqrt(blog.length * T.per.length);
      for (let i = 0; i < blog.length; i++) r[i] = (blog[i] - P.blog[i]) * w;
      resParts.push(r);
    }
  }
  const out = { loss: tot / T.per.length, sc, logl1 };
  if (residual) {
    const n = resParts.reduce((a, r) => a + r.length, 0);
    const r = new Float32Array(n);
    let o = 0;
    for (const p of resParts) {
      r.set(p, o);
      o += p.length;
    }
    out.residual = r;
  }
  return out;
}

export function hasTarget(id) {
  return targets.has(id);
}
// forget a target (the renderer keeps only the most recent few; every fit makes new ones)
export function dropTarget(id) {
  return targets.delete(id);
}
export function targetLength(id) {
  return targets.get(id)?.L;
}

// ======================================================================================
// Imitation-feature loss (session 3, Step B; DECISIONS L8): compare what vocal imitations carry
// (pitch contour, loudness shape, relative brightness trajectory, noisiness, attack), not spectra.
// ======================================================================================
const FIR = (() => { // 31-tap windowed-sinc low-pass at 3.4 kHz for 24 kHz -> 8 kHz decimation
  const n = 31, fc = 3400 / 24000, h = new Float64Array(n);
  let s = 0;
  for (let i = 0; i < n; i++) {
    const m = i - (n - 1) / 2;
    const sinc = m === 0 ? 2 * fc : Math.sin(2 * Math.PI * fc * m) / (Math.PI * m);
    h[i] = sinc * (0.54 - 0.46 * Math.cos((2 * Math.PI * i) / (n - 1)));
    s += h[i];
  }
  for (let i = 0; i < n; i++) h[i] /= s;
  return h;
})();

function decimate3(x, L) {
  const m = Math.floor(L / 3), y = new Float64Array(m), n = FIR.length, c = (n - 1) >> 1;
  for (let j = 0; j < m; j++) {
    let s = 0;
    const i0 = 3 * j - c;
    for (let k = 0; k < n; k++) {
      const i = i0 + k;
      if (i >= 0 && i < L) s += FIR[k] * x[i];
    }
    y[j] = s;
  }
  return y;
}

// YIN on 8 kHz audio: frame 2W (W=200, 25 ms), hop 120 (15 ms), f0 50-1000 Hz (fmax 2000 Hz for targets set with
// opts.fmax, e.g. whistles, which go above 1 kHz), threshold 0.15.
// Octave errors (YIN locking onto the 2nd harmonic, or a subharmonic) show up as short runs of frames
// that jump by ~1200 cents from their neighbours. Split the voiced track at jumps > 600 cents between
// adjacent frames; a run shorter than 8 frames (120 ms) that sits 1200 +- 350 cents from its neighbours
// is shifted back. Continuous glides (e.g. a "pew" falling 3 octaves in 200 ms = ~280 cents/frame) are
// untouched because they never jump > 600 cents between frames.
function octaveFix(c) {
  const out = Float64Array.from(c), n = c.length;
  for (let pass = 0; pass < 3; pass++) {
    const runs = [];
    let i = 0;
    while (i < n) {
      if (Number.isNaN(out[i])) { i++; continue; }
      let j = i;
      while (j + 1 < n && !Number.isNaN(out[j + 1]) && Math.abs(out[j + 1] - out[j]) <= 600) j++;
      runs.push([i, j]);
      i = j + 1;
    }
    let changed = false;
    for (let r = 0; r < runs.length; r++) {
      const [a, b] = runs[r];
      if (b - a + 1 >= 8) continue;
      const refs = [];
      if (r > 0 && a - runs[r - 1][1] <= 3) refs.push(out[a] - out[runs[r - 1][1]]);
      if (r + 1 < runs.length && runs[r + 1][0] - b <= 3) refs.push(out[b] - out[runs[r + 1][0]]);
      if (!refs.length) continue;
      const lens = [r > 0 ? runs[r - 1][1] - runs[r - 1][0] : -1, r + 1 < runs.length ? runs[r + 1][1] - runs[r + 1][0] : -1];
      if (Math.max(...lens) < b - a) continue; // only fold a run into a longer neighbour
      const d = refs.reduce((x, y) => x + y, 0) / refs.length;
      const k = Math.round(d / 1200);
      if (k !== 0 && Math.abs(d - 1200 * k) <= 350) {
        for (let t = a; t <= b; t++) out[t] -= 1200 * k;
        changed = true;
      }
    }
    if (!changed) break;
  }
  return out;
}

function median3(c) {
  const out = Float64Array.from(c), n = c.length;
  for (let i = 1; i < n - 1; i++) {
    const a = c[i - 1], b = c[i], d = c[i + 1];
    if (Number.isNaN(a) || Number.isNaN(b) || Number.isNaN(d)) continue;
    out[i] = Math.max(Math.min(a, b), Math.min(Math.max(a, b), d));
  }
  return out;
}

// 2:1 decimation (48 -> 24 kHz) with a 63-tap windowed-sinc low-pass at 10.8 kHz, used when a candidate
// is rendered at 48 kHz (what playback uses) but scored with the 24 kHz features.
const FIR2 = (() => {
  const n = 63, fc = 10800 / 48000, h = new Float64Array(n);
  let s = 0;
  for (let i = 0; i < n; i++) {
    const m = i - (n - 1) / 2;
    const sinc = m === 0 ? 2 * fc : Math.sin(2 * Math.PI * fc * m) / (Math.PI * m);
    h[i] = sinc * (0.42 - 0.5 * Math.cos((2 * Math.PI * i) / (n - 1)) + 0.08 * Math.cos((4 * Math.PI * i) / (n - 1)));
    s += h[i];
  }
  for (let i = 0; i < n; i++) h[i] /= s;
  return h;
})();
export function decimate2(x) {
  const L = x.length, m = Math.floor(L / 2), y = new Float64Array(m), n = FIR2.length, c = (n - 1) >> 1;
  for (let j = 0; j < m; j++) {
    let s = 0;
    const i0 = 2 * j - c;
    for (let k = 0; k < n; k++) {
      const i = i0 + k;
      if (i >= 0 && i < L) s += FIR2[k] * x[i];
    }
    y[j] = s;
  }
  return y;
}

function yin8k(y, energetic, fmax = 1000) {
  const W = 200, hop = 120, tmin = Math.max(3, Math.round(8000 / fmax)), tmax = 160, thr = 0.15;
  const frames = Math.max(0, 1 + Math.floor((y.length - 2 * W) / hop));
  const f0 = new Float64Array(frames).fill(NaN);
  const d = new Float64Array(tmax + 2), cm = new Float64Array(tmax + 2);
  for (let f = 0; f < frames; f++) {
    if (energetic && !energetic(f)) continue;
    const o = f * hop;
    let run = 0;
    cm[0] = 1;
    for (let t = 1; t <= tmax + 1; t++) {
      let s = 0;
      for (let j = 0; j < W; j++) {
        const v = y[o + j] - y[o + j + t];
        s += v * v;
      }
      d[t] = s;
      run += s;
      cm[t] = run > 0 ? (s * t) / run : 1;
    }
    let t = tmin;
    while (t <= tmax && cm[t] >= thr) t++;
    if (t > tmax) continue;
    while (t + 1 <= tmax && cm[t + 1] < cm[t]) t++;
    const a = cm[t - 1], b = cm[t], c = cm[t + 1];
    const tt = t + (0.5 * (a - c)) / (a - 2 * b + c + 1e-12);
    f0[f] = 8000 / tt;
  }
  return f0;
}

export function featuresOf(x, L, sr = 24000, fmax = 1000) {
  // loudness envelope: 20 ms frames, 5 ms hop, dB re peak
  const fl = Math.round(0.02 * sr), lh = Math.round(0.005 * sr);
  const nl = Math.max(1, 1 + Math.floor((L - fl) / lh));
  const loud = new Float64Array(nl);
  let peak = -Infinity;
  for (let f = 0; f < nl; f++) {
    let s = 0;
    for (let i = f * lh; i < f * lh + fl && i < L; i++) s += x[i] * x[i];
    loud[f] = 10 * Math.log10(s / fl + 1e-12);
    if (loud[f] > peak) peak = loud[f];
  }
  for (let f = 0; f < nl; f++) loud[f] = Math.max(-60, loud[f] - peak);
  // attack: median over note onsets (a rise above -30 dB after a dip) of the time to within 3 dB of the
  // local peak (next 200 ms). For a single sound this is the -30 -> -3 dB rise; for lines it's per note.
  const atks = [];
  let armed = true;
  for (let f = 1; f < nl; f++) {
    if (loud[f] < -35) armed = true;
    let dip = loud[f]; for (let k = Math.max(0, f - 16); k < f; k++) dip = Math.min(dip, loud[k]);
    if ((armed && loud[f] > -30) || (loud[f] > -25 && loud[f] - dip > 12 && armed !== 'off')) {
      const end = Math.min(nl, f + Math.round(0.2 * sr / lh));
      let pk = -60, pi = f;
      for (let k = f; k < end; k++) if (loud[k] > pk) { pk = loud[k]; pi = k; }
      let k3 = f; while (k3 < pi && loud[k3] < pk - 3) k3++;
      atks.push(Math.max(0, (k3 - f) * lh) / sr);
      armed = false;
      f = pi; // skip to the peak of this note
      continue;
    }
  }
  atks.sort((a, b) => a - b);
  const attack = atks.length ? atks[atks.length >> 1] : 0;
  // spectral centroid (log2 Hz) and log flatness from a 1024-point STFT, hop 256
  const { mag, frames, bins } = stftMag(x, 1024, L);
  const cent = new Float64Array(frames), lflat = new Float64Array(frames), pw = new Float64Array(frames), alpha = new Float64Array(frames);
  const kLo = Math.max(1, Math.round((90 * 1024) / sr)), kHi = Math.min(bins - 1, Math.round((10000 * 1024) / sr));
  const kA0 = Math.round((1500 * 1024) / sr), kA1 = Math.min(bins - 1, Math.round((6000 * 1024) / sr));
  let pmax = 0;
  for (let f = 0; f < frames; f++) {
    let p = 0, pc = 0, lg = 0, pa = 0;
    for (let k = kLo; k <= kHi; k++) {
      const v = mag[f * bins + k] * mag[f * bins + k] + 1e-12;
      p += v; pc += v * k; lg += Math.log(v);
      if (k >= kA0 && k <= kA1) pa += v;
    }
    // upper-band energy ratio (1.5-6 kHz vs 90 Hz-10 kHz), a voice-brightness measure that orders
    // ooh < ahh < eee correctly (the power centroid does not: "ee" has a strong low F1); floor -45 dB
    alpha[f] = Math.max(-45, 10 * Math.log10(pa / p));
    const nk = kHi - kLo + 1;
    cent[f] = Math.log2(((pc / p) * sr) / 1024);
    lflat[f] = lg / nk - Math.log(p / nk);
    pw[f] = p;
    if (p > pmax) pmax = p;
  }
  for (let f = 0; f < frames; f++) pw[f] = 10 * Math.log10(pw[f] / (pmax + 1e-20) + 1e-12);
  // f0 contour (cents re 440 Hz) at 15 ms hop, only where loud > -35 dB
  const y8 = decimate3(x, L);
  const f0 = yin8k(y8, (f) => {
    const t = (f * 120 * 3 + 600) / lh; // centre of the f0 frame in loudness frames
    const i = Math.min(nl - 1, Math.round(t));
    return loud[i] > -35;
  }, fmax);
  // ignore pitch in the last 30 ms (clip edges / cut-offs), fold octave errors, then a 3-frame median
  // inside voiced runs so frame-to-frame jitter is not something to match (vibrato at 4-8 Hz survives)
  const lastOk = Math.floor((L / 3 - 0.03 * 8000 - 2 * 200) / 120);
  const raw = f0.map((v, i) => (Number.isNaN(v) || i > lastOk ? NaN : 1200 * Math.log2(v / 440)));
  const f0c = median3(octaveFix(raw));
  return { loud, attack, cent, lflat, pw, f0c, alpha };
}

export const FEAT_W = { loud: 1, f0: 1.5, voicing: 0.5, cent: 1, centAbs: 0.8, flat: 0.7, att: 0.5 };

// Feature loss + optional least-squares residual. T, C: featuresOf() results on the same length L
// (so frame counts match). All masks come from the target only, so the residual has a fixed layout
// across candidates (needed for finite-difference Jacobians).
export function featLoss(T, C, w = FEAT_W, residual = false) {
  const res = residual ? [] : null;
  // loudness envelope (dB/10); averaged over frames where the target or the candidate is above -50 dB
  const nl = T.loud.length;
  let s = 0, n = 0, nT = 0;
  for (let i = 0; i < nl; i++) if (T.loud[i] > -50) nT++;
  const lw = Math.sqrt(w.loud / Math.max(1, nT));
  for (let i = 0; i < nl; i++) {
    const a = T.loud[i], b = i < C.loud.length ? C.loud[i] : -60, d = (b - a) / 10;
    if (a > -50 || b > -50) { s += Math.abs(d); n++; }
    if (res) res.push(d * lw);
  }
  const loud = n ? s / n : 0;
  // centroid (relative: target-power-weighted means removed) and flatness, target-energetic frames
  const nf = T.cent.length;
  const mask = new Uint8Array(nf);
  // frame weights follow perceived loudness (power^0.3), not power: a loud plosive burst must not outweigh
  // the long "mm" of a "bumm" (round 2: the kick fit came out piercing instead of a thud)
  let wt = 0, mt = 0, mc = 0, nm = 0;
  for (let i = 0; i < nf; i++) if (T.pw[i] > -40) { mask[i] = 1; nm++; const q = 10 ** (0.03 * T.pw[i]); wt += q; mt += q * T.cent[i]; mc += q * C.cent[i]; }
  if (wt > 0) { mt /= wt; mc /= wt; }
  // absolute brightness: on frames where both are pitched, brightness relative to the note (octaves of
  // centroid above f0, i.e. how strong the overtones are); elsewhere the centroid itself
  let wa = 0, at = 0, ac = 0;
  for (let i = 0; i < nf; i++) {
    if (!mask[i]) continue;
    const tc = (i * 256 + 512) / 24000, j = Math.round((tc * 8000 - 200) / 120);
    const ft = j >= 0 && j < T.f0c.length ? T.f0c[j] : NaN, fc = j >= 0 && j < C.f0c.length ? C.f0c[j] : NaN;
    const q = 10 ** (0.03 * T.pw[i]);
    let bt = T.cent[i], bc = C.pw[i] > -60 ? C.cent[i] : mc + 3;
    if (!Number.isNaN(ft) && !Number.isNaN(fc)) { bt -= Math.log2(440) + ft / 1200; bc -= Math.log2(440) + fc / 1200; }
    wa += q; at += q * bt; ac += q * bc;
  }
  if (wa > 0) { at /= wa; ac /= wa; }
  let sc = 0, sf = 0;
  const cw = Math.sqrt(w.cent / Math.max(1, nm)), fw = Math.sqrt(w.flat / Math.max(1, nm));
  for (let i = 0; i < nf; i++) {
    let dc = 0, df = 0;
    if (mask[i]) {
      // a silent candidate frame gets the worst plausible values instead of garbage
      const cc = C.pw[i] > -60 ? C.cent[i] : mc + 3, cf = C.pw[i] > -60 ? C.lflat[i] : 0;
      dc = cc - mc - (T.cent[i] - mt);
      const dfl = cf - T.lflat[i];
      // mapped targets: tonal end (-8) is one-sided (a cleaner, more tonal synth is never penalised)
      if (T.flatMapped) df = (T.lflat[i] <= -7.5 && dfl < 0 ? 0 : Math.sign(dfl) * Math.max(0, Math.abs(dfl) - 1.5)) / 3;
      else df = dfl / 3;
      sc += Math.abs(dc); sf += Math.abs(df);
    }
    if (res) { res.push(dc * cw); res.push(df * fw); }
  }
  const cent = nm ? sc / nm : 0, flat = nm ? sf / nm : 0;
  let centAbs = Math.max(0, Math.abs(ac - at) - 0.3); // dead zone +-0.3 octave (was 0.5; round 1: bright 'ee' fit too dark)
  if (T.alphaTarget !== undefined && C.alpha) { // profile: candidate brightness vs the user-mapped synth target (dB)
    let wa2 = 0, am = 0;
    for (let i = 0; i < nf; i++) if (mask[i] && C.pw[i] > -60) { const q = 10 ** (0.03 * T.pw[i]); wa2 += q; am += q * C.alpha[i]; }
    am = wa2 > 0 ? am / wa2 : -45;
    centAbs = Math.max(0, Math.abs(am - T.alphaTarget) - 3) / 10;
  }
  if (res) res.push(centAbs * Math.sqrt(w.centAbs));
  // f0 contour: per frame, semitone error / 2 (clipped at an octave) where both are voiced;
  // 0.5 per frame where exactly one of them is voiced (voicing term)
  const n0 = T.f0c.length;
  let nTv = 0;
  for (let i = 0; i < n0; i++) if (!Number.isNaN(T.f0c[i])) nTv++;
  const f0w = Math.sqrt(w.f0 / Math.max(1, nTv)), vw = Math.sqrt(w.voicing / Math.max(1, n0));
  let sf0 = 0, nv = 0, mis = 0, nt = 0;
  for (let i = 0; i < n0; i++) {
    const a = T.f0c[i], b = i < C.f0c.length ? C.f0c[i] : NaN;
    const va = !Number.isNaN(a), vb = !Number.isNaN(b);
    let d = 0, m = 0;
    if (va || vb) nt++;
    if (va && vb) { d = Math.max(-12, Math.min(12, (b - a) / 100)) / 2; sf0 += Math.abs(d); nv++; }
    else if (va !== vb) { m = 0.5; mis++; }
    if (res) { res.push(d * f0w); res.push(m * vw); }
  }
  const f0 = nv ? sf0 / nv : (nTv ? 6 : 0), voicing = n0 ? mis / n0 : 0;
  const att = Math.abs(Math.log(Math.max(C.attack, 0.005) / Math.max(T.attack, 0.005))) / Math.log(4);
  if (res) res.push(att * Math.sqrt(w.att));
  const parts = { loud, f0, voicing, cent, centAbs, flat, att };
  let loss = 0;
  for (const k in parts) loss += (w[k] ?? 0) * parts[k];
  const out = { loss, parts };
  if (res) out.residual = Float32Array.from(res);
  return out;
}
