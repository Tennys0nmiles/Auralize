"""Session 3, Step A: fast Replicate scoring. Self-contained (runs on the laptop and on a pod).

- ScoreServer: client for score-server.mjs (K headless-Chromium pages; render + score in the page).
- CMAES / mss / parameter maps: copied from the session-1 pilot (pilot2.py) for comparability.
- Template + DSP analysis: the session-2 spike template (3 band-passed saws + band-passed noise, 21 params).
"""
import base64, json, os, subprocess, threading, time
import numpy as np
from scipy.signal import lfilter, resample_poly
from scipy.linalg import solve_toeplitz

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.environ.get('AURALIZE_HOME') or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))   # this folder is <AURALIZE_HOME>/ext/render-poc
EXT = os.environ.get('AURALIZE_EXT', os.path.join(HOME, 'ext'))


# ---------------------------------------------------------------- server client
class ScoreServer:
    def __init__(self, k=4, sr=24000, nice=0):
        env = dict(os.environ)
        node_bin = os.path.join(EXT, 'node22/bin')
        if os.path.isdir(node_bin):
            env['PATH'] = node_bin + ':' + env['PATH']
        env.setdefault('PLAYWRIGHT_BROWSERS_PATH', os.path.join(EXT, 'pw-browsers'))
        cmd = ['node', 'score-server.mjs', str(k), str(sr)]
        if nice:
            cmd = ['nice', '-n', str(nice)] + cmd
        self.p = subprocess.Popen(cmd, cwd=HERE, stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env, bufsize=1 << 20)
        self.sr = sr
        self.k = k
        self.count = 0
        self._lock = threading.Lock()   # one request/response pair at a time, so threads can share a server

    def _call(self, obj):
        with self._lock:
            self.p.stdin.write((json.dumps(obj) + '\n').encode())
            self.p.stdin.flush()
            line = self.p.stdout.readline()
        if not line:
            raise RuntimeError('score server died')
        r = json.loads(line)
        if 'error' in r:
            raise RuntimeError(r['error'])
        return r

    def set_target(self, tid, x, opts=None):
        b64 = base64.b64encode(np.asarray(x, np.float32).tobytes()).decode()
        return self._call(dict(op='target', id=tid, pcm=b64, opts=opts or {}))

    def score(self, tid, codes, cps, tail, residual=False, audio=False, pipeline=True):
        r = self._call(dict(op='score', id=tid, codes=list(codes), cps=cps, tail=tail, residual=residual, audio=audio, pipeline=pipeline))
        self.count += len(codes)
        for res in r['results']:
            for key in ('residual', 'audio'):
                if key in res:
                    res[key] = np.frombuffer(base64.b64decode(res[key]), dtype=np.float32)
        return r

    def samples(self, map_or_url, base=None):
        return self._call(dict(op='samples', map=map_or_url, base=base))

    def features(self, x, sr=24000):
        b64 = base64.b64encode(np.asarray(x, np.float32).tobytes()).decode()
        r = self._call(dict(op='features', pcm=b64, sr=sr))
        return {k: (np.array([np.nan if v is None else v for v in r[k]]) if isinstance(r[k], list) else r[k]) for k in r}

    def score_audio(self, tid, x, opts=None):
        b64 = base64.b64encode(np.asarray(x, np.float32).tobytes()).decode()
        return self._call(dict(op='scoreaudio', id=tid, pcm=b64, opts=opts or {}))

    def render(self, codes, cps, tail, cycles=1):
        r = self._call(dict(op='render', codes=list(codes), cps=cps, tail=tail, cycles=cycles))
        return [np.frombuffer(base64.b64decode(a), dtype=np.float32).astype(np.float64) for a in r['audio']]

    def close(self):
        try:
            self.p.stdin.close()
            self.p.wait(timeout=20)
        except Exception:
            self.p.kill()


# ---------------------------------------------------------------- pilot2 pieces (verbatim logic)
def frames(x, n, hop):
    if len(x) < n: x = np.pad(x, (0, n - len(x)))
    m = 1 + (len(x) - n) // hop
    idx = np.arange(n)[None, :] + hop * np.arange(m)[:, None]
    return x[idx]


_WIN = {}
def stft_mag(x, n):
    if n not in _WIN: _WIN[n] = np.hanning(n)
    return np.abs(np.fft.rfft(frames(x, n, n // 4) * _WIN[n], axis=1))


def mss(x, y, ffts=(2048, 1024, 512, 256, 128), eps=1e-4):
    L = min(len(x), len(y)); x = x[:L]; y = y[:L]
    rx = np.sqrt(np.mean(x ** 2)) + 1e-9; ry = np.sqrt(np.mean(y ** 2)) + 1e-9
    x = x / rx * 0.1; y = y / ry * 0.1
    tot = 0.0
    for n in ffts:
        X, Y = stft_mag(x, n), stft_mag(y, n)
        tot += np.linalg.norm(X - Y) / (np.linalg.norm(Y) + 1e-9) + np.mean(np.abs(np.log(X + eps) - np.log(Y + eps)))
    return tot / len(ffts)


class CMAES:  # standard (mu/mu_w, lambda)-CMA-ES after Hansen's tutorial (pilot2.py)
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


# ---------------------------------------------------------------- session-2 template (21 params)
NAMES = ['f1', 'q1', 'g1', 'f2', 'q2', 'g2', 'f3', 'q3', 'g3', 'nf', 'nq', 'ng',
         'att', 'dec', 'sus', 'rel', 'vib', 'vibmod', 'penv', 'pdec', 'detune']


def decode(u):
    u = np.clip(u, 0, 1)
    p = {}
    for k in range(3):
        p[f'f{k+1}'] = lg(u[3 * k], 150, 6000); p[f'q{k+1}'] = lg(u[3 * k + 1], 0.5, 30); p[f'g{k+1}'] = ln(u[3 * k + 2], 0, 1)
    p.update(nf=lg(u[9], 300, 14000), nq=lg(u[10], 0.3, 8), ng=ln(u[11], 0, 1),
             att=lg(u[12], 0.001, 0.3), dec=lg(u[13], 0.01, 1.0), sus=ln(u[14], 0, 1), rel=lg(u[15], 0.01, 0.5),
             vib=ln(u[16], 0.1, 8), vibmod=ln(u[17], 0, 1), penv=ln(u[18], -24, 24), pdec=lg(u[19], 0.005, 0.3),
             detune=ln(u[20], -1, 1))
    return p


def code(p, midi):
    m = midi + p['detune']
    tone = ',\n  '.join(
        f'note({m:.2f}).s("sawtooth").bandf({p[f"f{k}"]:.0f}).bandq({p[f"q{k}"]:.2f}).gain({p[f"g{k}"]:.3f})'
        f'.vib({p["vib"]:.2f}).vibmod({p["vibmod"]:.3f}).penv({p["penv"]:.2f}).pdecay({p["pdec"]:.3f})'
        for k in (1, 2, 3))
    noise = f's("white").bandf({p["nf"]:.0f}).bandq({p["nq"]:.2f}).gain({p["ng"]:.3f})'
    return (f'stack(\n  {tone},\n  {noise}\n).attack({p["att"]:.3f}).decay({p["dec"]:.3f})'
            f'.sustain({p["sus"]:.3f}).release({p["rel"]:.3f})')


# ---------------------------------------------------------------- DSP analysis -> init
def yin_f0(x, sr, fmin=60, fmax=1000, W=512, hop=256, thresh=0.15):
    """Vectorised YIN (cumulative-mean-normalised difference) -> (f0 per frame, voiced flag)."""
    frame = 2 * W
    fr = frames(x, frame, hop)
    nfft = 2 * frame
    A = np.fft.rfft(fr[:, :W], nfft, axis=1)
    X = np.fft.rfft(fr, nfft, axis=1)
    r = np.fft.irfft(np.conj(A) * X, nfft, axis=1)[:, :W]          # r[t] = sum_j x_j x_{j+t}
    c = np.concatenate([np.zeros((fr.shape[0], 1)), np.cumsum(fr ** 2, axis=1)], axis=1)
    t = np.arange(W)
    d = c[:, W:W + 1] + (c[:, t + W] - c[:, t]) - 2 * r
    d[:, 0] = 0
    cm = np.ones_like(d)
    cm[:, 1:] = d[:, 1:] * np.arange(1, W) / (np.cumsum(d[:, 1:], axis=1) + 1e-12)
    tmax = min(W - 2, int(sr / fmin)); tmin = max(2, int(sr / fmax))
    f0 = np.full(cm.shape[0], np.nan); voiced = np.zeros(cm.shape[0], bool)
    for i in range(cm.shape[0]):
        seg = cm[i, tmin:tmax]
        below = np.where(seg < thresh)[0]
        if len(below):
            k = below[0]
            while k + 1 < len(seg) and seg[k + 1] < seg[k]: k += 1
            tt = k + tmin
            a_, b_, c_ = cm[i, tt - 1], cm[i, tt], cm[i, tt + 1]
            tt = tt + 0.5 * (a_ - c_) / (a_ - 2 * b_ + c_ + 1e-12)
            f0[i] = sr / tt; voiced[i] = True
    return f0, voiced


def analyse(x, SR=48000, fast=True, fmax=1000):
    """Session-2 spike analysis. fast=True uses a vectorised YIN at 16 kHz instead of librosa.pyin."""
    import librosa
    hop = 480
    rms = librosa.feature.rms(y=x, frame_length=1024, hop_length=hop)[0] + 1e-9
    db = 20 * np.log10(rms / rms.max()); act = np.where(db > -30)[0]
    on = act[0] * hop / SR; off = min(len(x) / SR, act[-1] * hop / SR + 1024 / SR)
    pk = int(np.argmax(rms)); att = max(0.002, (pk - act[0]) * hop / SR)
    seg = x[int(on * SR):int(off * SR)]
    y16 = resample_poly(seg, 1, 3)
    if fast:
        f0, vflag = yin_f0(y16, SR // 3, fmax=fmax)
    else:
        f0, vflag, _ = librosa.pyin(y16, fmin=60, fmax=fmax, sr=SR // 3, frame_length=1024)
    voiced = np.nanmedian(f0) if np.any(vflag) else np.nan
    pitched = bool(np.mean(vflag) > 0.4) if len(vflag) else False
    midi = float(69 + 12 * np.log2(voiced / 440)) if pitched else 45.0
    c = seg[len(seg) // 4: 3 * len(seg) // 4] if len(seg) > 4000 else seg
    y = resample_poly(c, 5, 24); y = lfilter([1, -0.63], [1], y) * np.hamming(len(y))
    r = np.correlate(y, y, 'full')[len(y) - 1:len(y) + 13]
    try:
        a = solve_toeplitz(r[:12], -r[1:13]); roots = np.roots(np.concatenate([[1], a]))
        roots = roots[np.imag(roots) > 0]; fr = np.angle(roots) * 10000 / (2 * np.pi); bw = -np.log(np.abs(roots)) * 10000 / np.pi
        keep = (fr > 150) & (bw < 500); cand = sorted(zip(fr[keep], bw[keep]))[:3]
    except Exception:
        cand = []
    while len(cand) < 3: cand.append((800. * (len(cand) + 1), 200.))
    S = np.abs(librosa.stft(seg, n_fft=2048)); cent = float(np.mean(librosa.feature.spectral_centroid(S=S, sr=SR)))
    flat = float(np.mean(librosa.feature.spectral_flatness(S=S)))
    u = np.zeros(21)
    for k, (fk, bk) in enumerate(cand):
        u[3 * k] = inv_lg(np.clip(fk, 150, 6000), 150, 6000); u[3 * k + 1] = inv_lg(np.clip(fk / max(bk, 1), .5, 30), .5, 30)
        u[3 * k + 2] = [1., .6, .3][k] if pitched else 0.1
    u[9] = inv_lg(np.clip(cent, 300, 14000), 300, 14000); u[10] = inv_lg(1.0, .3, 8)
    u[11] = 0.05 if pitched else 0.9
    dur = off - on
    u[12] = inv_lg(np.clip(att, .001, .3), .001, .3)
    u[13] = inv_lg(np.clip(dur * 0.5, .01, 1.), .01, 1.); u[14] = 0.9 if pitched else 0.0; u[15] = inv_lg(0.08, .01, .5)
    u[16] = (5.0 - 0.1) / 7.9; u[17] = 0.05; u[18] = 0.5; u[19] = inv_lg(0.05, .005, .3); u[20] = 0.5
    info = dict(on=on, off=off, midi=midi, pitched=pitched, f0=None if np.isnan(voiced) else float(voiced),
                formants=[round(float(f)) for f, _ in cand], centroid=round(cent), flatness=round(flat, 3))
    return u, info
