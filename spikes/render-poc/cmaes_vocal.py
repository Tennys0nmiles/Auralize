"""Session-2 spike: fit ~10 real vocal sounds with a fixed Strudel template, refined by CMA-ES
against the REAL superdough renderer (headless Chromium, render-server.mjs).

Conditions per target: DSP-init only | DSP-init + CMA-ES | random-init + CMA-ES (same budget).
Loss: level-normalised multi-resolution STFT (linear + log magnitude), as in the previous pilot.
Outputs: results JSON, target/fit WAVs and the fitted Strudel code in /mnt/data/Auralize/renders/cmaes/.
Research use only (AVP CC BY 4.0, vocadito CC BY 4.0, HumTrans: see 02-melody-transcription.md).
"""
import csv, json, os, struct, subprocess, sys, time
import numpy as np, soundfile as sf, librosa
from scipy.signal import lfilter, resample_poly
from scipy.linalg import solve_toeplitz

sys.path.insert(0, '/mnt/data/Auralize/ext/prev-scratchpad/bench')
from pilot2 import CMAES, mss, lg, inv_lg, ln  # reuse the pilot's CMA-ES, loss and parameter maps

SR = 48000
OUT = '/mnt/data/Auralize/renders/cmaes'
DS = '/mnt/data/Auralize/datasets'
BUDGET = int(os.environ.get('BUDGET', 1500))
POP = 16
os.makedirs(OUT, exist_ok=True)


# ---------------------------------------------------------------- renderer client
class Renderer:
    def __init__(self, k=8):
        env = dict(os.environ, PATH='/mnt/data/Auralize/ext/node22/bin:' + os.environ['PATH'],
                   PLAYWRIGHT_BROWSERS_PATH='/mnt/data/Auralize/ext/pw-browsers')
        self.p = subprocess.Popen(['node', 'render-server.mjs', str(k)], cwd='/mnt/data/Auralize/ext/render-poc',
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env)
        self.count = 0

    def _read(self, n):
        b = b''
        while len(b) < n:
            c = self.p.stdout.read(n - len(b))
            if not c: raise RuntimeError('render server died')
            b += c
        return b

    def render(self, codes, cps, tail):
        self.p.stdin.write((json.dumps(dict(codes=codes, cps=cps, tail=tail)) + '\n').encode()); self.p.stdin.flush()
        n = struct.unpack('<I', self._read(4))[0]
        out = []
        for _ in range(n):
            m = struct.unpack('<I', self._read(4))[0]
            out.append(np.frombuffer(self._read(m), dtype=np.float32).astype(np.float64))
        self.count += n
        return out

    def close(self):
        self.p.stdin.close(); self.p.wait()


# ---------------------------------------------------------------- targets
def load(path, start, dur):
    y, sr = sf.read(path, dtype='float32', always_2d=True)
    y = y.mean(1)
    a = max(0, int(start * sr)); y = y[a:a + int(dur * sr)]
    y = resample_poly(y, SR, sr) if sr != SR else y
    return y.astype(np.float64)


def targets():
    T = []
    voc = f'{DS}/vocadito/Audio'
    for name, on, d in [('vocadito_4', 8.864, 1.0), ('vocadito_39', 9.851, 1.0), ('vocadito_2', 3.094, 1.0), ('vocadito_37', 16.515, 1.0)]:
        T.append((f'sung_{name}', load(f'{voc}/{name}.wav', on - 0.03, d + 0.03)))
    hum = sorted(os.listdir(f'{DS}/humtrans/test_subset/wav'))
    for f in hum[:2]:
        y, sr = sf.read(f'{DS}/humtrans/test_subset/wav/{f}', dtype='float32', always_2d=True); y = y.mean(1)
        hop = sr // 100; e = np.array([np.sum(y[i:i + hop] ** 2) for i in range(0, len(y) - hop, hop)])
        best = int(np.argmax(np.convolve(e, np.ones(100), 'valid')))  # loudest 1 s
        T.append((f'hum_{f[:-4]}', load(f'{DS}/humtrans/test_subset/wav/{f}', best / 100 - 0.03, 1.03)))
    avp = f'{DS}/AVP/AVP_Dataset/Personal/Participant_1'
    for kind in ['Kick', 'Snare', 'HHclosed', 'HHopened']:
        on = [float(r[0]) for r in csv.reader(open(f'{avp}/P1_{kind}_Personal.csv')) if r]
        T.append((f'beatbox_{kind}', load(f'{avp}/P1_{kind}_Personal.wav', on[1] - 0.02, 0.45)))
    out = []
    for name, y in T:
        y = y / (np.max(np.abs(y)) + 1e-9) * 0.5
        out.append((name, y))
    return out


# ---------------------------------------------------------------- template (21 params in [0,1])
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
def analyse(x):
    hop = 480
    rms = librosa.feature.rms(y=x, frame_length=1024, hop_length=hop)[0] + 1e-9
    db = 20 * np.log10(rms / rms.max()); act = np.where(db > -30)[0]
    on = act[0] * hop / SR; off = min(len(x) / SR, act[-1] * hop / SR + 1024 / SR)
    pk = int(np.argmax(rms)); att = max(0.002, (pk - act[0]) * hop / SR)
    seg = x[int(on * SR):int(off * SR)]
    f0, vflag, vprob = librosa.pyin(resample_poly(seg, 1, 3), fmin=60, fmax=1000, sr=SR // 3, frame_length=1024)
    voiced = np.nanmedian(f0) if np.any(vflag) else np.nan
    pitched = bool(np.mean(vflag) > 0.4) if len(vflag) else False
    midi = float(69 + 12 * np.log2(voiced / 440)) if pitched else 45.0
    # LPC formants on the central part, at 10 kHz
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


# ---------------------------------------------------------------- evaluation metrics
def logmel_l1(x, y):
    L = min(len(x), len(y)); x, y = x[:L], y[:L]
    f = lambda z: librosa.power_to_db(librosa.feature.melspectrogram(y=z / (np.sqrt(np.mean(z ** 2)) + 1e-9), sr=SR, n_fft=2048, hop_length=480, n_mels=64), top_db=80)
    return float(np.mean(np.abs(f(x) - f(y))))


def f0_cents(x, y):
    g = lambda z: librosa.pyin(resample_poly(z, 1, 3), fmin=60, fmax=1000, sr=SR // 3, frame_length=1024)
    fx, vx, _ = g(x); fy, vy, _ = g(y); n = min(len(fx), len(fy)); m = vx[:n] & vy[:n]
    return float(np.median(np.abs(1200 * np.log2(fx[:n][m] / fy[:n][m])))) if m.sum() > 5 else None


# ---------------------------------------------------------------- search
def fit(R, tgt, info, u0, sigma0, label, seed=0):
    cps = 1.0 / max(0.05, info['off'] - info['on'])
    pre = int(info['on'] * SR)
    tgt_al = tgt[pre:]  # align target onset with the render's t=0
    tail = len(tgt_al) / SR - 1 / cps + 0.01
    es = CMAES(u0, sigma0, popsize=POP, seed=seed)
    hist = []; t0 = time.time()

    def evaluate(U):
        ys = R.render([code(decode(u), info['midi']) for u in U], cps, max(0.05, tail))
        return np.array([mss(y, tgt_al) + 0.1 * np.sum((u - np.clip(u, 0, 1)) ** 2) for u, y in zip(U, ys)]), ys

    f, ys = evaluate(np.array([u0])); best = (f[0], np.array(u0), ys[0]); used = 1; hist.append((1, f[0]))
    while used < BUDGET:
        U = es.ask(); f, ys = evaluate(U); used += len(U); es.tell(U, f)
        i = int(np.argmin(f))
        if f[i] < best[0]: best = (f[i], U[i].copy(), ys[i])
        hist.append((used, best[0]))
    wall = time.time() - t0
    marks = {b: float(min(h[1] for h in hist if h[0] <= b)) for b in (1, 250, 500, 1000, BUDGET)}
    return dict(label=label, loss=float(best[0]), marks=marks, renders=used, wall_s=round(wall, 1), u=best[1].tolist()), best[2], tgt_al


def main():
    R = Renderer(k=int(os.environ.get('K', 8)))
    rng = np.random.default_rng(0)
    results = []
    for name, tgt in targets():
        u0, info = analyse(tgt)
        row = dict(target=name, info=info)
        global BUDGET
        b = BUDGET; BUDGET = 1
        r0, y0, tal = fit(R, tgt, info, u0, 0.15, 'dsp-init only'); BUDGET = b
        r1, y1, tal = fit(R, tgt, info, u0, 0.15, 'dsp-init + cma')
        r2, y2, _ = fit(R, tgt, info, rng.uniform(0, 1, 21), 0.3, 'random-init + cma')
        for r, y in [(r0, y0), (r1, y1), (r2, y2)]:
            r['logmel_l1_db'] = round(logmel_l1(y, tal), 2)
            r['f0_err_cents'] = f0_cents(y, tal) if info['pitched'] else None
        best = min([r1, r2], key=lambda r: r['loss'])
        row.update(runs=[r0, r1, r2], code=code(decode(np.array(best['u'])), info['midi']))
        sf.write(f'{OUT}/{name}_target.wav', tal.astype(np.float32), SR)
        sf.write(f'{OUT}/{name}_fit.wav', (y1 if best is r1 else y2).astype(np.float32), SR)
        open(f'{OUT}/{name}_fit.strudel', 'w').write(row['code'] + '\n')
        results.append(row)
        print(json.dumps(dict(target=name, pitched=info['pitched'], f0=info['f0'],
                              **{r['label']: dict(loss=round(r['loss'], 3), at250=round(r['marks'][250], 3), logmel=r['logmel_l1_db'],
                                                  f0c=r['f0_err_cents'], wall=r['wall_s']) for r in (r0, r1, r2)})), flush=True)
        json.dump(results, open(f'{OUT}/results.json', 'w'), indent=1)
    print('total renders', R.count)
    R.close()


if __name__ == '__main__':
    main()
