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


from wordcheck import *   # noqa: F401,F403  (the audio measures: MEASURE, UNIT, centroid, ...)
from wordcheck import _spec, _f0   # noqa: F401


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
