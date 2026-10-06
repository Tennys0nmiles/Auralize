#!/usr/bin/env python3
"""Do the "needs more / needs less" words do what they say? For each take's fitted option, every word in both
directions is refitted (analysis.adjust_option, exactly as the Lab's Refit button) and the result is compared with the
option it came from:
  moved : an audio measure tied to the word moved the asked way (e.g. brighter = higher spectral centroid);
  loss  : the fit to the voice before and after (lower = closer; the words trade some closeness for the change).

  MEM=4G scripts/capped.sh /mnt/data/Auralize/venv/bin/python apps/lab/bench_words.py run OUT.json [--takes a,b] [--words bright,warm]
  python apps/lab/bench_words.py report OUT.json

Reads the takes from the Lab's data folder (read-only). Resumable: results already in OUT.json are skipped.
"""
import argparse, json, os, sys, time
import numpy as np, soundfile as sf
from scipy.signal import resample_poly

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, '/mnt/data/Auralize/ext/render-poc')
LAB = os.environ.get('AURALIZE_LAB_READ', '/mnt/data/Auralize/lab')
PROFILE = os.environ.get('AURALIZE_PROFILE', '/mnt/data/Auralize/recordings/owner-20261005-0608/profile.json')
TAKES = ['20261006-023412-replicate', '20261006-023729-replicate', '20261006-040914-replicate', '20261006-041228-replicate',
         '20261006-060624-replicate']
SR = 48000


# ---- one audio measure per word (on the rendered line, 48 kHz mono); "more" should raise it
def _spec(y):
    import librosa
    S = np.abs(librosa.stft(y.astype(np.float32), n_fft=2048, hop_length=512)) ** 2
    rms = np.sqrt(S.mean(0)); act = rms > rms.max() * 0.05
    return S, act, librosa.fft_frequencies(sr=SR, n_fft=2048)


def centroid(y):   # energy-weighted over the whole line (a per-frame median follows the bright attacks of a dark sound)
    S, act, f = _spec(y)
    return float((S[:, act] * f[:, None]).sum() / (S[:, act].sum() + 1e-12)) if act.any() else 0.0


def contrast(y):   # spectral contrast (peaks over valleys) from 400 Hz to 6.4 kHz: a resonant filter adds a peak
    import librosa
    c = librosa.feature.spectral_contrast(y=y.astype(np.float32), sr=SR, n_fft=2048, hop_length=512, fmin=200.0, n_bands=5)
    return float(np.mean(c[1:5]))


def warmth(y):   # low-mid energy over high energy (dB)
    S, act, f = _spec(y); lo = S[(f > 80) & (f < 800)][:, act].sum(); hi = S[(f > 2500) & (f < 10000)][:, act].sum()
    return float(10 * np.log10((lo + 1e-12) / (hi + 1e-12)))


def onset_peak(y):   # how sharp the note starts are: top onset strength over the median
    import librosa
    env = librosa.onset.onset_strength(y=resample_poly(y, 1, 2).astype(np.float32), sr=24000, hop_length=256)
    return float(np.percentile(env, 97) / (np.median(env) + 1e-6))


def held(y):   # how much of its peak level the sound keeps on average (dB): longer, fuller notes -> higher
    import librosa
    r = librosa.feature.rms(y=y.astype(np.float32), frame_length=2048, hop_length=480)[0]
    return float(20 * np.log10((r.mean() + 1e-9) / (r.max() + 1e-9)))


def crest(y):   # spectral peakiness (a resonant filter makes a peak)
    S, act, f = _spec(y); sub = S[(f > 100) & (f < 8000)][:, act]
    return float(np.median(sub.max(0) / (sub.mean(0) + 1e-12))) if sub.size else 0.0


def flatness(y, lo=2000, hi=10000):   # noisiness of the top band (distortion, breath)
    S, act, f = _spec(y); sub = S[(f > lo) & (f < hi)][:, act] + 1e-12
    return float(np.median(np.exp(np.log(sub).mean(0)) / sub.mean(0))) if sub.size else 0.0


def hf_share(y, lo=4000):   # share of the energy above lo Hz (dB): distortion and crushing add upper harmonics
    S, act, f = _spec(y); hi = S[f > lo][:, act].sum(); tot = S[:, act].sum()
    return float(10 * np.log10((hi + 1e-12) / (tot + 1e-12)))


def rolloff(y):   # where 85% of the energy is below (harmonic richness)
    S, act, f = _spec(y); c = np.cumsum(S, 0) / (S.sum(0) + 1e-12)
    r = f[np.argmax(c >= 0.85, axis=0)]
    return float(np.median(r[act])) if act.any() else 0.0


def gap_energy(y):   # energy between notes and after them (reverb, echo): 20th percentile frame level over the 90th
    import librosa
    r = librosa.feature.rms(y=y.astype(np.float32), frame_length=2048, hop_length=480)[0]
    return float(20 * np.log10((np.percentile(r, 20) + 1e-6) / (np.percentile(r, 90) + 1e-6)))


def tail(y):   # the 0.3 s rendered after the loop's last cycle, relative to the loop (reverb and echo ring on)
    n = int(0.3 * SR); a, b = y[:-n], y[-n:]
    return float(10 * np.log10((np.mean(b ** 2) + 1e-12) / (np.mean(a ** 2) + 1e-12)))


def _f0(y):
    import replicate_lines as RL
    f0, v = RL.pyin_adaptive(resample_poly(y, 1, 3).astype(np.float32), hop=160)
    m = np.where(v & (f0 > 0), 12 * np.log2(np.maximum(f0, 1) / 440) + 69, np.nan)
    return m


def vibrato(y):   # pitch wobble inside notes: std of the f0 around its 150 ms running median (cents)
    m = _f0(y); out = []
    for i in range(7, len(m) - 7):
        w = m[i - 7:i + 8]
        if np.isfinite(w).all(): out.append(m[i] - np.median(w))
    return float(np.std(out) * 100) if out else 0.0


def pitch_motion(y):   # how much the pitch moves between frames inside voiced runs (scoops, glides), cents per 10 ms
    m = _f0(y); d = np.abs(np.diff(m)); d = d[np.isfinite(d) & (d < 3)]
    return float(d.mean() * 100) if len(d) else 0.0


MEASURE = dict(bright=centroid, warm=lambda y: -centroid(y), punch=onset_peak, sustain=held, squelch=contrast, grit=hf_share,
               buzz=rolloff, wobble=vibrato, space=tail, echo=tail, swoop=pitch_motion, air=lambda y: flatness(y, 3000, 11000),
               glide=pitch_motion)
UNIT = dict(bright='Hz', warm='-Hz', punch='x', sustain='dB', squelch='dB', grit='dB', buzz='Hz', wobble='c', space='dB', echo='dB',
            swoop='c', air='', glide='c')


def run(out, takes, words):
    import analysis as A, fastfit as F, adjust as ADJ
    res = json.load(open(out)) if os.path.exists(out) else []
    done = {(r['take'], r['word'], r['dir']) for r in res}
    S24 = F.ScoreServer(k=int(os.environ.get('LAB_PAGES', 3)), sr=24000, nice=5)
    S48 = F.ScoreServer(k=2, sr=48000, nice=5)
    prof = json.load(open(PROFILE)) if os.path.exists(PROFILE) else None
    try:
        for tid in takes:
            take = json.load(open(f'{LAB}/takes/{tid}.json'))
            y, sr = sf.read(f'{LAB}/takes/{tid}.wav', always_2d=True); x = y.mean(1)
            if sr != SR: x = resample_poly(x, SR, sr)
            k = next((i + 1 for i, o in enumerate(take['options']) if o.get('patch') and not o.get('articulation') and not o.get('adjusted_from')), None)
            if not k:   # fitted before patches were saved: fit it again (deterministic, as the Lab would now), cached
                fits = json.load(open(out + '.fits.json')) if os.path.exists(out + '.fits.json') else {}
                if tid not in fits:
                    op = take.get('opts') or {}; pr = op.get('params') or {}; t0 = time.perf_counter()
                    fit, _ = A.replicate(x, take.get('bpm'), take.get('bars'), bool(op.get('countin', True)), float(op.get('latency_ms', 0)) / 1000,
                                         prof if op.get('profile', True) else None, S24, S48, porta=float(pr.get('porta') or 0), porta_mode=pr.get('porta_mode', 'always'))
                    for o_ in fit['options']: o_.pop('y', None)
                    fits[tid] = dict(options=fit['options'], bpm=fit.get('bpm') or take.get('bpm'), bars=fit.get('bars') or take.get('bars'))
                    json.dump(fits, open(out + '.fits.json', 'w'), indent=1, default=float)
                    print(tid, f'refitted in {time.perf_counter() - t0:.0f} s:', [o_.get('loss') for o_ in fit['options']], flush=True)
                take = dict(take, **fits[tid])
                k = next((i + 1 for i, o in enumerate(take['options']) if o.get('patch') and not o.get('articulation')), None)
                if not k: print(tid, 'no fitted option with a patch'); continue
            o = take['options'][k - 1]
            base = S48.render([o['code']], take['bpm'] / 240, 0.3, cycles=take['bars'])[0]
            os.makedirs(out + '.audio', exist_ok=True); np.save(f'{out}.audio/{tid}_base.npy', base.astype(np.float16))
            for w in words:
                for d in (1, -1):
                    if (tid, w, d) in done: continue
                    t0 = time.perf_counter()
                    try:
                        r = A.adjust_option(x, take, k, {w: d}, S24, S48, prof, refit=True)
                    except Exception as e:
                        print(tid, w, d, 'FAILED', e, flush=True); continue
                    mb, ma = MEASURE[w](base), MEASURE[w](r['y']) if len(r['y']) else float('nan')
                    rec = dict(take=tid, opt=k, word=w, dir=d, base_loss=o.get('loss'), loss=r['loss'], base_m=round(mb, 4), m=round(ma, 4),
                               s=round(time.perf_counter() - t0, 1), structure=r.get('structure'), code_changed=r['code'] != o['code'],
                               code=r['code'], base_code=o['code'])
                    res.append(rec); json.dump(res, open(out, 'w'), indent=1)
                    np.save(f"{out}.audio/{tid}_{w}_{'more' if d > 0 else 'less'}.npy", np.asarray(r['y']).astype(np.float16))   # to re-measure offline
                    print(f"{tid[:15]} {w:8s} {'more' if d > 0 else 'less'}: {mb:9.3f} -> {ma:9.3f}  loss {o.get('loss')} -> {r['loss']}  {rec['s']} s", flush=True)
    finally:
        S24.close(); S48.close()


def remeasure(path):
    """Recompute every measure from the saved renders (after changing a measure)."""
    res = json.load(open(path)); base = {}
    for r in res:
        if r['take'] not in base: base[r['take']] = np.load(f"{path}.audio/{r['take']}_base.npy").astype(np.float32)
        f = f"{path}.audio/{r['take']}_{r['word']}_{'more' if r['dir'] > 0 else 'less'}.npy"
        if not os.path.exists(f): continue
        y = np.load(f).astype(np.float32)
        r['base_m'] = round(MEASURE[r['word']](base[r['take']]), 4); r['m'] = round(MEASURE[r['word']](y), 4) if len(y) else float('nan')
    json.dump(res, open(path, 'w'), indent=1)


# the control each word moves in the code ("more" raises it; a missing control counts as 0)
PARAM = dict(bright='lpf', warm='lpf', punch='attack', sustain='sustain', squelch='lpq', grit='distort', wobble='vibmod',
             space='room', echo='delay', air='noise')
PSIGN = dict(warm=-1, punch=-1)


def param_moved(r):
    import adjust as ADJ
    k = PARAM.get(r['word'])
    if not k or 'code' not in r: return None
    a, b = ADJ.get(r['base_code'], k) or 0.0, ADJ.get(r['code'], k) or 0.0
    return (b - a) * r['dir'] * PSIGN.get(r['word'], 1) > 1e-9 or (a == b and r['dir'] < 0 and a in (0.0,) and k not in ('lpf', 'attack'))


def report(path):
    import adjust as ADJ
    res = json.load(open(path)); lab = {w[0]: (w[2], w[3]) for w in ADJ.WORDS}
    print(f"{'word':16s} {'moved the asked way':>20s} {'median change':>14s} {'loss before -> after (median)':>30s}  control in the code")
    for w in ADJ.WORD_KEYS:
        for d in (1, -1):
            rs = [r for r in res if r['word'] == w and r['dir'] == d and r['m'] == r['m']]
            if not rs: continue
            ch = [(r['m'] - r['base_m']) * d for r in rs]
            tol = 0.02 * max(1e-6, np.median([abs(r['base_m']) for r in rs]))
            ok = sum(c > tol for c in ch); same = sum(abs(c) <= tol for c in ch)
            lb = np.median([r['base_loss'] for r in rs if r['base_loss'] is not None]); la = np.median([r['loss'] for r in rs])
            pm = [param_moved(r) for r in rs]; pm = [x for x in pm if x is not None]
            print(f"{lab[w][1 if d > 0 else 0]:16s} {ok:>9d}/{len(rs)} ({same} same) {np.median([r['m'] - r['base_m'] for r in rs]):+13.3f}{UNIT[w]:3s}"
                  f" {lb:>13.3f} -> {la:.3f} ({(la - lb) / lb * 100:+.0f}%)" + (f"   {PARAM[w]} {sum(pm)}/{len(pm)}" if pm else ''))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest='cmd', required=True)
    r_ = sp.add_parser('run'); r_.add_argument('out'); r_.add_argument('--takes', default=','.join(TAKES)); r_.add_argument('--words', default='')
    p_ = sp.add_parser('report'); p_.add_argument('out')
    m_ = sp.add_parser('remeasure'); m_.add_argument('out')
    a = ap.parse_args()
    if a.cmd == 'run':
        import adjust as ADJ
        run(a.out, a.takes.split(','), a.words.split(',') if a.words else ADJ.WORD_KEYS)
    elif a.cmd == 'remeasure':
        remeasure(a.out); report(a.out)
    else:
        report(a.out)
