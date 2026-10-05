"""Quick local f0 benchmark on vocadito (CC BY 4.0) + timing + synthetic whistle test.
Our own measurement (Fork A, 2026-10-05). Not a substitute for a proper benchmark.

usage: python bench.py accuracy <estimator> [<estimator> ...]   -> results/acc_<est>.json
       python bench.py timing <estimator> ...                    -> results/time_<est>_<threads>.json
       python bench.py whistle <estimator> ...                   -> results/whistle_<est>.json
"""
import os, sys, glob, json, time
import numpy as np
import soundfile as sf
import soxr

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
DATA = "/mnt/data/Auralize/datasets/vocadito"
OUT = os.path.join(HERE, "results")
os.makedirs(OUT, exist_ok=True)
SR = 16000


def set_threads(n):
    os.environ["BENCH_THREADS"] = str(n)
    try:
        import torch
        torch.set_num_threads(n)
    except Exception:
        pass


def load_tracks():
    tracks = []
    for wav in sorted(glob.glob(f"{DATA}/Audio/*.wav"), key=lambda p: int(p.split("_")[-1][:-4])):
        tid = os.path.basename(wav)[:-4]
        x, sr = sf.read(wav, dtype="float32", always_2d=True)
        x = x.mean(axis=1)
        x16 = soxr.resample(x, sr, SR).astype(np.float32)
        ref = np.loadtxt(f"{DATA}/Annotations/F0/{tid}_f0.csv", delimiter=",")
        tracks.append((tid, x16, ref[:, 0], ref[:, 1]))
    return tracks


def pink_noise(n, rng):
    # Voss-McCartney-ish via FFT shaping
    X = np.fft.rfft(rng.standard_normal(n))
    f = np.arange(len(X)); f[0] = 1
    X = X / np.sqrt(f)
    y = np.fft.irfft(X, n)
    return (y / (np.std(y) + 1e-12)).astype(np.float32)


def synth_reverb(x, rng, rt60=0.5):
    n = int(rt60 * SR)
    t = np.arange(n) / SR
    ir = rng.standard_normal(n) * np.exp(-6.9 * t / rt60)
    ir[0] = 1.0 / 0.35  # direct path dominant-ish (D/R about 0 dB)
    ir = ir / np.sqrt(np.sum(ir ** 2))
    y = np.convolve(x, ir)[: len(x)]
    return y.astype(np.float32)


def degrade(x, cond, seed):
    rng = np.random.default_rng(seed)
    if cond == "clean":
        y = x
    elif cond == "pink10":
        nz = pink_noise(len(x), rng)
        ps = np.mean(x ** 2)
        y = x + nz * np.sqrt(ps / 10 ** (10 / 10))
    elif cond == "pink0":
        nz = pink_noise(len(x), rng)
        ps = np.mean(x ** 2)
        y = x + nz * np.sqrt(ps / 10 ** (0 / 10))
    elif cond == "reverb_pink20":
        y = synth_reverb(x, rng)
        nz = pink_noise(len(x), rng)
        ps = np.mean(y ** 2)
        y = y + nz * np.sqrt(ps / 10 ** (20 / 10))
    elif cond == "humproxy":
        # crude closed-mouth hum proxy: 4th-order low-pass at 700 Hz + pink noise at 20 dB SNR
        from scipy.signal import butter, sosfilt
        sos = butter(4, 700, btype="low", fs=SR, output="sos")
        y = sosfilt(sos, x).astype(np.float32)
        nz = pink_noise(len(x), rng)
        y = y + nz * np.sqrt(np.mean(y ** 2) / 10 ** (20 / 10))
    else:
        raise ValueError(cond)
    peak = np.max(np.abs(y)) + 1e-9
    return (y / peak * 0.9).astype(np.float32)


def evaluate(ref_t, ref_f, est_t, est_f, voiced):
    import mir_eval
    est_signed = np.where(voiced, est_f, -np.abs(est_f))
    est_signed = np.where(est_f > 0, est_signed, 0.0)
    s = mir_eval.melody.evaluate(ref_t, ref_f, est_t, est_signed)
    # octave errors among reference-voiced frames (nearest-frame alignment)
    idx = np.clip(np.searchsorted(est_t, ref_t), 0, len(est_t) - 1)
    ef = est_f[idx]
    m = (ref_f > 0) & (ef > 0)
    c = 1200 * np.log2(ef[m] / ref_f[m])
    octave = np.mean(np.abs(np.abs(c) - 1200) < 100) if m.any() else np.nan
    gross = np.mean(np.abs(c) > 50) if m.any() else np.nan
    return {"VR": s["Voicing Recall"], "VFA": s["Voicing False Alarm"], "RPA": s["Raw Pitch Accuracy"],
            "RCA": s["Raw Chroma Accuracy"], "OA": s["Overall Accuracy"], "octave_err": float(octave),
            "gross_err": float(gross)}


def best_threshold_oa(ref_t, ref_f, est_t, est_f, conf):
    """Oracle threshold sweep (optimistic upper bound) - returns dict thr->mean OA computed later."""
    return {round(th, 3): evaluate(ref_t, ref_f, est_t, est_f, conf >= th)["OA"]
            for th in np.linspace(0.02, 0.9, 23)}


def run_accuracy(names, conds=("clean", "pink10", "pink0", "reverb_pink20")):
    import estimators as E
    set_threads(int(os.environ.get("ACC_THREADS", "4")))
    tracks = load_tracks()
    for name in names:
        fn = E.REGISTRY[name]
        res = {}
        for cond in conds:
            per_track, sweeps = [], []
            for k, (tid, x, rt, rf) in enumerate(tracks):
                y = degrade(x, cond, seed=1000 + k)
                try:
                    t, f0, conf, v = fn(y)
                except Exception as e:
                    print(name, cond, tid, "FAILED", repr(e)[:200], flush=True)
                    continue
                t = np.asarray(t, float); f0 = np.asarray(f0, float); conf = np.asarray(conf, float)
                n = min(len(t), len(f0), len(conf), len(v))
                t, f0, conf, v = t[:n], f0[:n], conf[:n], np.asarray(v[:n], bool)
                ev = evaluate(rt, rf, t, f0, v); ev["track"] = tid
                per_track.append(ev)
                if len(np.unique(conf)) > 2:
                    sweeps.append(best_threshold_oa(rt, rf, t, f0, conf))
            agg = {k2: float(np.nanmean([p[k2] for p in per_track])) for k2 in per_track[0] if k2 != "track"}
            agg["per_track"] = [{k3: (float(v3) if k3 != "track" else v3) for k3, v3 in p.items()} for p in per_track]
            agg["n_tracks"] = len(per_track)
            if sweeps:
                ths = sweeps[0].keys()
                mean_oa = {th: float(np.mean([s[th] for s in sweeps])) for th in ths}
                bt = max(mean_oa, key=mean_oa.get)
                agg["oracle_thr"] = bt; agg["oracle_OA"] = mean_oa[bt]
            res[cond] = agg
            print(name, cond, json.dumps({k: round(v, 3) if isinstance(v, float) else v for k, v in agg.items() if k != "per_track"}), flush=True)
        json.dump(res, open(f"{OUT}/acc_{name}{os.environ.get('OUTTAG', '')}.json", "w"), indent=1)


def timing_clip():
    tracks = load_tracks()
    xs, tot = [], 0
    for tid, x, _, _ in tracks:
        xs.append(x); tot += len(x) / SR
        if tot >= 30:
            break
    x = np.concatenate(xs)[: 30 * SR]
    return x


def run_timing(names, threads):
    import estimators as E
    set_threads(threads)
    os.environ["OMP_NUM_THREADS"] = str(threads)
    x = timing_clip()
    dur = len(x) / SR
    for name in names:
        fn = E.REGISTRY[name]
        try:
            fn(x[: 2 * SR])  # warm-up / model load
            ts, cs = [], []
            for _ in range(3):
                t0 = time.perf_counter(); c0 = time.process_time()
                fn(x)
                ts.append(time.perf_counter() - t0); cs.append(time.process_time() - c0)
            med = float(np.median(ts)); cmed = float(np.median(cs))
            r = {"name": name, "threads": threads, "audio_s": dur, "wall_s": med, "cpu_s": cmed,
                 "x_realtime_wall": dur / med, "x_realtime_cpu": dur / cmed,
                 "loadavg": os.getloadavg()[0]}
        except Exception as e:
            r = {"name": name, "threads": threads, "error": repr(e)[:300]}
        print(json.dumps(r), flush=True)
        json.dump(r, open(f"{OUT}/time_{name}_{threads}.json", "w"))


def whistle_signal(seed=0, base_shift=1.0):
    """Synthetic whistle: near-sinusoid melody 700-2900 Hz, vibrato, glides, breath noise."""
    rng = np.random.default_rng(seed)
    notes = [79, 83, 86, 91, 88, 84, 81, 86, 93, 96, 98, 91]  # MIDI G5..D7 (784..2349 Hz)
    seg = 0.45
    f = []
    for i, m in enumerate(notes):
        n = int(seg * SR)
        f_target = 440 * 2 ** ((m - 69) / 12)
        f_prev = 440 * 2 ** ((notes[i - 1] - 69) / 12) if i else f_target
        glide = np.minimum(np.arange(n) / (0.04 * SR), 1.0)
        logf = np.log2(f_prev) * (1 - glide) + np.log2(f_target) * glide
        tt = np.arange(n) / SR
        vib = (30 / 1200) * np.sin(2 * np.pi * 5.5 * tt)  # +-30 cents at 5.5 Hz
        f.append(2 ** (logf + vib))
    f = np.concatenate(f) * base_shift
    phase = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(phase) + 0.03 * np.sin(2 * phase)
    # amplitude envelope with short gaps between notes
    env = np.ones_like(y)
    seg_n = int(seg * SR)
    for i in range(len(notes)):
        s = i * seg_n
        env[s:s + int(0.03 * SR)] = np.linspace(0, 1, int(0.03 * SR))
    breath = np.convolve(rng.standard_normal(len(y)), np.ones(8) / 8, mode="same")
    y = 0.5 * env * y + 0.05 * breath
    t = np.arange(len(f)) / SR
    return y.astype(np.float32), t, f


def run_whistle(names):
    import estimators as E
    set_threads(4)
    y, rt, rf = whistle_signal()
    rt_d, rf_d = rt[::160], rf[::160]
    res = {}
    for name in names:
        fn = E.REGISTRY[name]
        out = {}
        for mode in ("direct_fmax4000", "downshift2x"):
            try:
                if mode == "direct_fmax4000":
                    t, f0, conf, v = fn(y, 200.0, 4000.0)
                else:
                    # pitch-shift down one octave by time-stretching: upsample x2 and treat as 16 kHz
                    y2 = soxr.resample(y, SR, 2 * SR).astype(np.float32)
                    t, f0, conf, v = fn(y2, 100.0, 2000.0)
                    t = np.asarray(t) / 2.0; f0 = np.asarray(f0) * 2.0
                t = np.asarray(t, float); f0 = np.asarray(f0, float)
                n = min(len(t), len(f0), len(v))
                out[mode] = evaluate(rt_d, rf_d, t[:n], f0[:n], np.ones(n, bool))["RPA"]
            except Exception as e:
                out[mode] = "error: " + repr(e)[:150]
        res[name] = out
        print(name, out, flush=True)
    json.dump(res, open(f"{OUT}/whistle_{'_'.join(names)}.json", "w"), indent=1)


def lowhum_signal(seed=0):
    """Synthetic low male hum: MIDI 36-47 (65-123 Hz), harmonic source with -12 dB/oct roll-off,
    nasal-murmur-like resonance (~250 Hz) and weak upper formant, 1% jitter, breath noise."""
    from scipy.signal import lfilter
    rng = np.random.default_rng(seed)
    notes = [43, 45, 47, 45, 43, 40, 38, 36, 38, 40, 43, 41]
    seg = 0.45
    f = []
    for i, m in enumerate(notes):
        n = int(seg * SR)
        ft = 440 * 2 ** ((m - 69) / 12)
        fp = 440 * 2 ** ((notes[i - 1] - 69) / 12) if i else ft
        g = np.minimum(np.arange(n) / (0.05 * SR), 1.0)
        lf = np.log2(fp) * (1 - g) + np.log2(ft) * g
        jit = 0.01 * np.convolve(rng.standard_normal(n), np.ones(160) / 160, mode="same") * 12
        f.append(2 ** (lf + jit / 1200 * 100))
    f = np.concatenate(f)
    phase = 2 * np.pi * np.cumsum(f) / SR
    y = np.zeros_like(phase)
    for h in range(1, 40):
        amp = 10 ** (-12 * np.log2(h) / 20)
        y += amp * np.sin(h * phase) * (h * f < 7000)
    def reson(x, fc, bw):
        r = np.exp(-np.pi * bw / SR); th = 2 * np.pi * fc / SR
        return lfilter([1 - r], [1, -2 * r * np.cos(th), r * r], x)
    y = reson(y, 250, 80) + 0.1 * reson(y, 1000, 150)
    y = y / (np.max(np.abs(y)) + 1e-9)
    y = 0.5 * y + 0.01 * rng.standard_normal(len(y))
    t = np.arange(len(f)) / SR
    return y.astype(np.float32), t, f


def run_lowhum(names):
    import estimators as E
    set_threads(4)
    y, rt, rf = lowhum_signal()
    rt_d, rf_d = rt[::160], rf[::160]
    res = {}
    for name in names:
        fn = E.REGISTRY[name]
        try:
            t, f0, conf, v = fn(y, 50.0, 1100.0)
            t = np.asarray(t, float); f0 = np.asarray(f0, float)
            n = min(len(t), len(f0))
            ev = evaluate(rt_d, rf_d, t[:n], f0[:n], np.ones(n, bool))
            res[name] = {"RPA": ev["RPA"], "octave_err": ev["octave_err"], "gross_err": ev["gross_err"]}
        except Exception as e:
            res[name] = {"error": repr(e)[:150]}
        print(name, res[name], flush=True)
    json.dump(res, open(f"{OUT}/lowhum.json", "w"), indent=1)


if __name__ == "__main__":
    mode, names = sys.argv[1], sys.argv[2:]
    if mode == "accuracy":
        conds = tuple(os.environ.get("CONDS", "clean,pink10,pink0,reverb_pink20").split(","))
        run_accuracy(names, conds)
    elif mode == "timing":
        run_timing(names, int(os.environ.get("T", "1")))
    elif mode == "whistle":
        run_whistle(names)
    elif mode == "lowhum":
        run_lowhum(names)
