"""Onset detection on AVP improvisations with librosa-only methods.
Thresholds tuned on even-numbered participants, reported on odd-numbered (and vice versa = 2-fold).
"""
import sys, time, json, itertools
import numpy as np, librosa, mir_eval
sys.path.insert(0, '/tmp/claude-1000/-home-xesun/d2758244-e0ff-456e-ba41-7a66612c89cc/scratchpad/exp')
from avp_common import participants, load_file

SR = 22050
HOP = 128  # 5.8 ms


def odf(y, method):
    if method == 'flux_mel':  # librosa default: spectral flux on log-mel, lag 1
        return librosa.onset.onset_strength(y=y, sr=SR, hop_length=HOP, n_fft=1024)
    if method == 'superflux':  # librosa doc recipe: lag=2, max_size=3 on log-mel (138 bands in paper)
        S = librosa.feature.melspectrogram(y=y, sr=SR, n_fft=2048, hop_length=HOP, fmin=27.5, fmax=16000, n_mels=138)
        return librosa.onset.onset_strength(S=librosa.power_to_db(S, ref=np.max), sr=SR, hop_length=HOP, lag=2, max_size=3)
    if method == 'hfc':  # high-frequency content, positive difference
        S = np.abs(librosa.stft(y, n_fft=1024, hop_length=HOP))**2
        k = np.arange(S.shape[0])[:, None]
        h = (k * S).sum(0)
        h = np.log1p(h / (h.max() + 1e-12) * 1000)
        d = np.maximum(0, np.diff(h, prepend=h[0]))
        return d
    if method == 'logrms':
        r = librosa.feature.rms(y=y, frame_length=512, hop_length=HOP)[0]
        lr = np.log(r + 1e-4)
        return np.maximum(0, np.diff(lr, prepend=lr[0]))
    raise ValueError(method)


def detect(env, delta, wait_s, backtrack, y=None):
    env = env / (env.max() + 1e-12)
    wait = int(round(wait_s * SR / HOP))
    fr = librosa.onset.onset_detect(onset_envelope=env, sr=SR, hop_length=HOP, delta=delta, wait=wait,
                                    pre_max=int(0.03*SR/HOP), post_max=int(0.03*SR/HOP),
                                    pre_avg=int(0.1*SR/HOP), post_avg=int(0.1*SR/HOP), backtrack=False, units='frames')
    if backtrack and len(fr):
        fr = librosa.onset.onset_backtrack(fr, env)  # back to local minimum of the ODF
    return librosa.frames_to_time(fr, sr=SR, hop_length=HOP)


def main():
    files = []
    for sub in ['Personal', 'Fixed']:
        for p in participants(sub):
            y, sr, on, lab = load_file(sub, p, 'Improvisation')
            y = librosa.resample(y, orig_sr=sr, target_sr=SR)
            files.append((sub, p, y, on))
    print('files', len(files), 'events', sum(len(f[3]) for f in files), flush=True)
    methods = ['flux_mel', 'superflux', 'hfc', 'logrms']
    deltas = [0.02, 0.04, 0.06, 0.08, 0.1, 0.13, 0.16, 0.2, 0.25, 0.3]
    waits = [0.03, 0.05, 0.07, 0.09, 0.12]
    results = {}
    for m in methods:
        t0 = time.perf_counter()
        envs = [odf(f[2], m) for f in files]
        t_odf = time.perf_counter() - t0
        audio_s = sum(len(f[2]) for f in files) / SR
        grid = {}
        for delta, wait, bt in itertools.product(deltas, waits, [False, True]):
            per = []
            for (sub, p, y, ref), env in zip(files, envs):
                est = detect(env, delta, wait, bt)
                F50, P50, R50 = mir_eval.onset.f_measure(ref, est, window=0.05)
                F25, _, _ = mir_eval.onset.f_measure(ref, est, window=0.025)
                # mean absolute deviation of matched onsets (50ms)
                match = mir_eval.util.match_events(ref, est, 0.05)
                dev = [est[j] - ref[i] for i, j in match]
                per.append((p % 2, len(ref), F50, P50, R50, F25, dev))
            grid[(delta, wait, bt)] = per
        # 2-fold: tune on parity a, test on parity b
        def score(per, parity, key=2):
            sel = [x for x in per if x[0] == parity]
            return float(np.mean([x[key] for x in sel]))
        test_rows = []
        for tune_par in [0, 1]:
            best = max(grid, key=lambda k: score(grid[k], tune_par))
            per = grid[best]
            test = [x for x in per if x[0] != tune_par]
            test_rows.append((best, test))
        allt = [x for _, t in test_rows for x in t]
        devs = [d for x in allt for d in x[6]]
        res = dict(
            best_params=[str(b) for b, _ in test_rows],
            F50=float(np.mean([x[2] for x in allt])), P50=float(np.mean([x[3] for x in allt])),
            R50=float(np.mean([x[4] for x in allt])), F25=float(np.mean([x[5] for x in allt])),
            dev_mean_ms=float(np.mean(devs)*1000), dev_abs_ms=float(np.mean(np.abs(devs))*1000),
            odf_ms_per_audio_s=1000*t_odf/audio_s, n_files=len(allt))
        # oracle (tuned on all) for reference
        best_all = max(grid, key=lambda k: np.mean([x[2] for x in grid[k]]))
        res['oracle_params'] = str(best_all)
        res['oracle_F50'] = float(np.mean([x[2] for x in grid[best_all]]))
        results[m] = res
        print(m, json.dumps(res), flush=True)
    json.dump(results, open('/tmp/claude-1000/-home-xesun/d2758244-e0ff-456e-ba41-7a66612c89cc/scratchpad/exp/onsets_results.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
