"""Pilot: DSP-initialised vs random-initialised CMA-ES sound matching on supradough (pure-JS superdough reimpl).
Targets: (1) in-domain render with hidden params, (2) synthetic 'voice' (glottal-ish source + Klatt-style formant cascade
+ aspiration noise + jitter/vibrato), static vowel and gliding vowel. Loss: multi-resolution STFT (lin + log mag), RMS-normalised."""
import json, subprocess, threading, time, sys
import numpy as np
from scipy.signal import lfilter
SR = 48000
NODE = 'node'
SERVER = '/tmp/claude-1000/-home-xesun/d2758244-e0ff-456e-ba41-7a66612c89cc/scratchpad/bench/render_server.mjs'

class Renderer:
    def __init__(self, k=8):
        self.procs = [subprocess.Popen([NODE, SERVER], stdin=subprocess.PIPE, stdout=subprocess.PIPE) for _ in range(k)]
        self.locks = [threading.Lock() for _ in range(k)]
        self.count = 0
    def _one(self, i, job):
        p = self.procs[i]
        p.stdin.write((json.dumps(job) + '\n').encode()); p.stdin.flush()
        n = int.from_bytes(p.stdout.read(4), 'little')
        return np.frombuffer(p.stdout.read(n), dtype=np.float32).astype(np.float64)
    def render_many(self, jobs, post=None):
        out = [None] * len(jobs)
        def work(w):
            for j in range(w, len(jobs), len(self.procs)):
                y = self._one(w, jobs[j])
                out[j] = post(y) if post else y
        ts = [threading.Thread(target=work, args=(w,)) for w in range(min(len(self.procs), len(jobs)))]
        [t.start() for t in ts]; [t.join() for t in ts]
        self.count += len(jobs)
        return out
    def close(self):
        for p in self.procs: p.stdin.close(); p.wait()

def frames(x, n, hop):
    if len(x) < n: x = np.pad(x, (0, n - len(x)))
    m = 1 + (len(x) - n) // hop
    idx = np.arange(n)[None, :] + hop * np.arange(m)[:, None]
    return x[idx]
WIN = {}
def stft_mag(x, n):
    if n not in WIN: WIN[n] = np.hanning(n)
    return np.abs(np.fft.rfft(frames(x, n, n // 4) * WIN[n], axis=1))
def mss(x, y, ffts=(2048, 1024, 512, 256, 128), eps=1e-4):
    L = min(len(x), len(y)); x = x[:L]; y = y[:L]
    rx = np.sqrt(np.mean(x ** 2)) + 1e-9; ry = np.sqrt(np.mean(y ** 2)) + 1e-9
    x = x / rx * 0.1; y = y / ry * 0.1   # level-invariant (gain set analytically afterwards)
    tot = 0.0
    for n in ffts:
        X, Y = stft_mag(x, n), stft_mag(y, n)
        tot += np.linalg.norm(X - Y) / (np.linalg.norm(Y) + 1e-9) + np.mean(np.abs(np.log(X + eps) - np.log(Y + eps)))
    return tot / len(ffts)

class CMAES:  # standard (mu/mu_w, lambda)-CMA-ES after Hansen's tutorial
    def __init__(self, x0, sigma0, popsize=None, seed=0):
        n = self.n = len(x0); self.rng = np.random.default_rng(seed)
        self.lam = popsize or 4 + int(3 * np.log(n)); self.mu = self.lam // 2
        w = np.log(self.mu + 0.5) - np.log(np.arange(1, self.mu + 1)); self.w = w / w.sum(); self.mueff = 1 / np.sum(self.w ** 2)
        self.cc = (4 + self.mueff / n) / (n + 4 + 2 * self.mueff / n); self.cs = (self.mueff + 2) / (n + self.mueff + 5)
        self.c1 = 2 / ((n + 1.3) ** 2 + self.mueff)
        self.cmu = min(1 - self.c1, 2 * (self.mueff - 2 + 1 / self.mueff) / ((n + 2) ** 2 + self.mueff))
        self.damps = 1 + 2 * max(0, np.sqrt((self.mueff - 1) / (n + 1)) - 1) + self.cs
        self.chiN = np.sqrt(n) * (1 - 1 / (4 * n) + 1 / (21 * n ** 2))
        self.mean = np.array(x0, float); self.sigma = sigma0
        self.pc = np.zeros(n); self.ps = np.zeros(n); self.C = np.eye(n); self.B = np.eye(n); self.D = np.ones(n)
        self.invsqrtC = np.eye(n); self.eigeneval = 0; self.counteval = 0
    def ask(self):
        z = self.rng.standard_normal((self.lam, self.n))
        return self.mean + self.sigma * (z * self.D) @ self.B.T
    def tell(self, x, f):
        idx = np.argsort(f); xs = x[idx[:self.mu]]; old = self.mean.copy()
        self.mean = self.w @ xs; self.counteval += len(f); y = (self.mean - old) / self.sigma
        self.ps = (1 - self.cs) * self.ps + np.sqrt(self.cs * (2 - self.cs) * self.mueff) * (self.invsqrtC @ y)
        hsig = (np.linalg.norm(self.ps) / np.sqrt(1 - (1 - self.cs) ** (2 * self.counteval / self.lam)) / self.chiN) < 1.4 + 2 / (self.n + 1)
        self.pc = (1 - self.cc) * self.pc + hsig * np.sqrt(self.cc * (2 - self.cc) * self.mueff) * y
        art = (xs - old) / self.sigma
        self.C = ((1 - self.c1 - self.cmu) * self.C + self.c1 * (np.outer(self.pc, self.pc) + (1 - hsig) * self.cc * (2 - self.cc) * self.C)
                  + self.cmu * (art.T * self.w) @ art)
        self.sigma *= np.exp((self.cs / self.damps) * (np.linalg.norm(self.ps) / self.chiN - 1))
        if self.counteval - self.eigeneval > self.lam / (self.c1 + self.cmu) / self.n / 10:
            self.eigeneval = self.counteval; self.C = np.triu(self.C) + np.triu(self.C, 1).T
            d2, self.B = np.linalg.eigh(self.C); self.D = np.sqrt(np.maximum(d2, 1e-20))
            self.invsqrtC = self.B @ np.diag(1 / self.D) @ self.B.T

def lg(u, lo, hi): return float(np.exp(np.log(lo) + np.clip(u, 0, 1) * (np.log(hi) - np.log(lo))))
def inv_lg(v, lo, hi): return float(np.clip((np.log(v) - np.log(lo)) / (np.log(hi) - np.log(lo)), 0, 1))
def ln(u, lo, hi): return float(lo + np.clip(u, 0, 1) * (hi - lo))

# Template: 3 band-passed sawtooth layers (formants) + band-passed white-noise layer (breath); shared ADSR + vibrato.
NAMES = ['f1', 'q1', 'g1', 'f2', 'q2', 'g2', 'f3', 'q3', 'g3', 'att', 'dec', 'sus', 'rel', 'vib', 'vibmod', 'nf', 'nq', 'ng']
def decode(u, ctx):
    env = dict(attack=lg(u[9], .002, .3), decay=lg(u[10], .01, 1.), sustain=ln(u[11], 0, 1), release=lg(u[12], .01, .5))
    vib = dict(vib=ln(u[13], 0.01, 8), vibmod=ln(u[14], 0, 1))
    voices = []
    for k in range(3):
        voices.append(dict(s='sawtooth', note=ctx['midi'], bandf=lg(u[3 * k], 150, 5000), bandq=lg(u[3 * k + 1], .5, 30),
                           gain=ln(u[3 * k + 2], 0, 1), _begin=ctx['on'], _duration=ctx['dur'], **env, **vib))
    voices.append(dict(s='white', bandf=lg(u[15], 500, 12000), bandq=lg(u[16], .3, 5), gain=ln(u[17], 0, .7),
                       _begin=ctx['on'], _duration=ctx['dur'], **env))
    return voices

NAMES_G = NAMES + ['e1', 'e2', 'e3', 'bpdec']
def decode_glide(u, ctx):
    v = decode(u[:18], ctx)
    for k in range(3):
        v[k].update(bpenv=ln(u[18 + k], -6, 1), bpattack=0.001, bpdecay=lg(u[21], .05, 2.), bpsustain=0.0, bprelease=0.05)
    return v

# ---------- synthetic 'voice' target (not representable exactly by the template) ----------
def resonator(x, f, bw):
    r = np.exp(-np.pi * bw / SR); th = 2 * np.pi * f / SR
    return lfilter([1 - r], [1, -2 * r * np.cos(th), r * r], x)
def synth_voice(f0=140., F=((700, 80), (1150, 90), (2600, 120), (3500, 150)), F_end=None, dur=0.8, seed=0):
    rng = np.random.default_rng(seed); n = int(dur * SR); t = np.arange(n) / SR
    f = f0 * 2 ** ((0.2 * np.sin(2 * np.pi * 5.5 * t) + 0.3 * t) / 12) * (1 + 0.004 * rng.standard_normal(n).cumsum() / np.sqrt(n))
    ph = np.cumsum(f / SR) % 1.0
    src = np.zeros(n); src[1:][np.diff(ph) < 0] = 1.0              # impulse train at glottal closures
    src = lfilter([1], [1, -0.97], lfilter([1], [1, -0.97], src))   # ~ -12 dB/oct glottal tilt
    src = src - np.mean(src)
    asp = rng.standard_normal(n) * (0.5 + 0.5 * (ph < 0.4)) * 0.04 * np.std(src)
    x = src + asp
    nseg = 8
    out = np.zeros(n)
    for s in range(nseg):  # piecewise-static formants (allows glides)
        a, b = s * n // nseg, (s + 1) * n // nseg
        Fs = F if F_end is None else [(f1 + (f2 - f1) * s / (nseg - 1), b1) for (f1, b1), (f2, _) in zip(F, F_end)]
        y = x.copy()
        for fr, bw in Fs: y = resonator(y, fr, bw)
        w = np.zeros(n); w[a:b] = 1; out += y * w
    env = np.minimum(1, t / 0.06) * np.minimum(1, np.maximum(0, (dur - 0.05 - t) / 0.12))
    out = out * env
    out = np.concatenate([np.zeros(int(0.05 * SR)), out, np.zeros(int(0.15 * SR))])
    out += 1e-4 * rng.standard_normal(len(out))
    return out / np.max(np.abs(out)) * 0.5

# ---------- DSP analysis -> initial template params ----------
def analyse(x):
    hop = 480; rms = np.sqrt(np.mean(frames(x, 1024, hop) ** 2, axis=1)) + 1e-9
    db = 20 * np.log10(rms / rms.max()); act = np.where(db > -30)[0]
    on = act[0] * hop / SR; off = act[-1] * hop / SR + 1024 / SR
    pk = int(np.argmax(rms)); att = max(0.003, (pk - act[0]) * hop / SR)
    seg = x[int(on * SR):int(off * SR)]
    # f0 by autocorrelation on the central part
    c = seg[len(seg) // 4: 3 * len(seg) // 4]; ac = np.correlate(c, c, 'full')[len(c) - 1:]
    lo, hi = int(SR / 600), int(SR / 60); lag = lo + int(np.argmax(ac[lo:hi])); f0 = SR / lag
    midi = 69 + 12 * np.log2(f0 / 440)
    # LPC formants at 10 kHz (decimated by 4.8 via simple resample)
    from scipy.signal import resample_poly
    y = resample_poly(c, 5, 24); y = lfilter([1, -0.63], [1], y) * np.hamming(len(y))
    p = 12; r = np.correlate(y, y, 'full')[len(y) - 1:len(y) + p]
    from scipy.linalg import solve_toeplitz
    a = solve_toeplitz(r[:p], -r[1:p + 1]); roots = np.roots(np.concatenate([[1], a]))
    roots = roots[np.imag(roots) > 0]; fr = np.angle(roots) * 10000 / (2 * np.pi); bw = -np.log(np.abs(roots)) * 10000 / np.pi
    keep = (fr > 150) & (bw < 500); cand = sorted(zip(fr[keep], bw[keep]))[:3]
    while len(cand) < 3: cand.append((2500. + 500 * len(cand), 200.))
    u = np.zeros(18)
    for k, (fk, bk) in enumerate(cand):
        u[3 * k] = inv_lg(fk, 150, 5000); u[3 * k + 1] = inv_lg(np.clip(fk / bk, .5, 30), .5, 30); u[3 * k + 2] = [1., .6, .3][k]
    u[9] = inv_lg(np.clip(att, .002, .3), .002, .3); u[10] = inv_lg(0.2, .01, 1.); u[11] = 0.9; u[12] = inv_lg(0.1, .01, .5)
    u[13] = (5.0 - 0.01) / 7.99; u[14] = 0.1; u[15] = inv_lg(3000, 500, 12000); u[16] = inv_lg(1., .3, 5); u[17] = 0.05
    ctx = dict(midi=float(midi), on=float(on), dur=float(off - on), len=len(x) / SR)
    return u, ctx

def run(target, u0, ctx, R, budget, sigma0, seed, label, dec=None):
    dec = dec or decode
    es = CMAES(u0, sigma0, popsize=16, seed=seed); best = (np.inf, None); hist = []; t0 = time.time()
    def evaluate(U):
        jobs = [dict(voices=dec(np.clip(u, 0, 1), ctx), len=ctx['len'], seed=7) for u in U]
        ls = R.render_many(jobs, post=lambda y: mss(y, target))
        return np.array([l + 0.1 * np.sum((u - np.clip(u, 0, 1)) ** 2) for u, l in zip(U, ls)])
    f0 = evaluate(np.array([u0]))[0]; hist.append((1, f0)); best = (f0, u0)
    used = 1
    while used < budget:
        U = es.ask(); f = evaluate(U); used += len(U); es.tell(U, f)
        i = int(np.argmin(f))
        if f[i] < best[0]: best = (f[i], U[i].copy())
        hist.append((used, best[0]))
    el = time.time() - t0
    marks = {b: min([h[1] for h in hist if h[0] <= b], default=np.nan) for b in (1, 250, 1000, 2000, 3000)}
    print(f"{label:38s} start={f0:.3f} best@250={marks[250]:.3f} @1000={marks[1000]:.3f} @2000={marks[2000]:.3f}  "
          f"renders={used} wall={el:.1f}s", flush=True)
    return best

def perm_err(u_hat, u_true):
    """parameter error with best permutation of the 3 formant layers (symmetry-aware)"""
    import itertools
    best = 9
    for p in itertools.permutations(range(3)):
        uh = u_hat.copy()
        for k, pk in enumerate(p): uh[3*k:3*k+3] = u_hat[3*pk:3*pk+3]
        best = min(best, float(np.mean(np.abs(np.clip(uh, 0, 1) - u_true))))
    return best, float(np.mean(np.abs(np.clip(u_hat, 0, 1) - u_true)))

if __name__ == '__main__':
    R = Renderer(k=8)
    es = CMAES(np.full(10, 0.8), 0.3, seed=1)
    for _ in range(200):
        X = es.ask(); es.tell(X, np.sum((X - 0.3) ** 2, axis=1))
    print('sphere check, max |mean-0.3|:', float(np.max(np.abs(es.mean - 0.3))), flush=True)
    rng = np.random.default_rng(0)
    B = 2000
    # (1) in-domain recoverability
    u_true = rng.uniform(0.15, 0.85, 18)
    ctx = dict(midi=50.3, on=0.05, dur=0.6, len=0.9)
    tgt = R.render_many([dict(voices=decode(u_true, ctx), len=ctx['len'], seed=99)])[0]
    loss, ub = run(tgt, rng.uniform(0, 1, 18), ctx, R, B, 0.3, 0, 'in-domain random-init + CMA-ES')
    pe, raw = perm_err(ub, u_true)
    print(f"   in-domain param MAE (normalised): best-permutation {pe:.3f}  as-ordered {raw:.3f}", flush=True)
    # (2) synthetic voice targets
    for name, kw in [('static /a/', {}), ('glide /a/->/o/', dict(F_end=((450, 80), (800, 90), (2600, 120), (3500, 150))))]:
        tgt = synth_voice(**kw)
        u0, ctx = analyse(tgt)
        print(f"{name}: analysis midi={ctx['midi']:.2f} (true 140Hz=49.65) on={ctx['on']:.3f}s dur={ctx['dur']:.3f}s "
              f"LPC formants(Hz)={[round(lg(u0[3*k],150,5000)) for k in range(3)]}", flush=True)
        run(tgt, u0, ctx, R, 1, 0.2, 0, f'{name} DSP-init only')
        run(tgt, rng.uniform(0, 1, 18), ctx, R, B, 0.3, 0, f'{name} random-init + CMA-ES')
        run(tgt, u0, ctx, R, B, 0.15, 0, f'{name} DSP-init + CMA-ES')
        if 'glide' in name:
            ug = np.concatenate([u0, [0.05] * 3, [inv_lg(0.6, .05, 2.)]])  # bpenv=-5.65 -> ~no glide
            run(tgt, ug, ctx, R, B, 0.15, 0, f'{name} DSP-init + CMA-ES, glide template', dec=decode_glide)
            # two segments: analyse+fit each half separately
            n = len(tgt); half = n // 2
            tot = 0
            for si, seg in enumerate([np.concatenate([tgt[:half], np.zeros(n - half)]), np.concatenate([np.zeros(half), tgt[half:]])]):
                us, cs = analyse(seg)
                l, _ = run(seg, us, cs, R, B // 2, 0.15, 0, f'{name} segment {si+1}/2 DSP-init + CMA-ES')
    print('total renders', R.count, flush=True)
    R.close()
