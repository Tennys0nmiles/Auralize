#!/usr/bin/env python3
"""Replicate speed benchmark: run the Lab's own analysis.replicate on fixed takes, time every stage, and keep the
exact output codes, so a speed-up can be checked to arrive at the SAME fits (identical code strings).

  MEM=4G scripts/capped.sh /mnt/data/Auralize/venv/bin/python apps/lab/bench_fit.py run OUT.json [--takes a,b,...]
  python apps/lab/bench_fit.py compare A.json B.json

Reads the takes from the Lab's data folder (read-only); nothing is written there. Same servers as the Lab: a 24 kHz
scorer with LAB_PAGES pages and a 48 kHz renderer with 2 pages.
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
STATS = {}
TRACE = [] if os.environ.get('TRACE') else None; RES = {}


STAGE = ['-']; STAGE_OP = ['-']
MEMLOG = [] if os.environ.get('MEMLOG') else None
BREAK = [None]
DUMP = {}


def timed(name, fn):
    def w(*a, **k):
        prev = STAGE[0]; STAGE[0] = name
        t = time.perf_counter()
        try: return fn(*a, **k)
        finally:
            STAGE[0] = prev
            s = STATS.setdefault(name, [0, 0.0]); s[0] += 1; s[1] += time.perf_counter() - t
    return w


def instrument(A, F):
    R, B = A.R, sys.modules.get('step_b') or __import__('step_b')
    for mod, names in ((R, ['line_events', 'some_segments', 'pyin_adaptive', 'fit_excerpt', 'diverse_options', 'tame_noise', 'harmonic_clean',
                            'voice_contour', 'contour_code', 'line_code', 'clean_breath', 'profile_for']),
                       (B, ['cma_lockstep', 'simplify'])):
        for n in names:
            if hasattr(mod, n): setattr(mod, n, timed(f'{mod.__name__}.{n}', getattr(mod, n)))
    B.Search.lm = timed('step_b.Search.lm', B.Search.lm)
    call = F.ScoreServer._call
    import hashlib
    H = lambda v: hashlib.md5(json.dumps(v).encode()).hexdigest()[:10]
    def _call(self, obj):
        if os.environ.get('DUMP_EACH'):   # debugging: the request in flight is always on disk (find a hanging call)
            if obj.get('op') == 'target': DUMP['target'] = obj
            if obj.get('op') == 'score': json.dump(dict(target=DUMP.get('target'), score=obj, sr=self.sr), open(os.environ['DUMP_EACH'], 'w'))
        if os.environ.get('DUMP_FIRST_SCORE'):   # debugging: save the target and the first score request, then stop
            if obj.get('op') == 'target': DUMP['target'] = obj
            if obj.get('op') == 'score' and self.sr == 24000:
                json.dump(dict(target=DUMP.get('target'), score=obj), open(os.environ['DUMP_FIRST_SCORE'], 'w')); os._exit(0)
        t = time.perf_counter(); STAGE_OP[0] = f"{self.sr // 1000}k {obj.get('op')} x{len(obj.get('codes') or [])}"
        r = call(self, obj)
        key = f"server{self.sr // 1000}k.{obj.get('op')}"; s = STATS.setdefault(key, [0, 0.0, 0]); s[0] += 1; s[1] += time.perf_counter() - t
        s[2] += len(obj.get('codes') or [])
        if TRACE is not None:   # request and result fingerprints of every call, to find where two runs diverge
            req = H([obj.get('op'), obj.get('codes'), (obj.get('pcm') or '')[:5000], obj.get('cps'), obj.get('tail')])
            res = H([[round(x.get('loss', 0), 12) for x in r['results']]] if 'results' in r else [str(r.get('audio', ''))[:5000], r.get('loss')])
            TRACE.append([self.sr, obj.get('op'), req, res, len(obj.get('codes') or []),
                          [round(x.get('loss', 0), 12) for x in r['results']][:64] if 'results' in r else None,
                          round((time.perf_counter() - t) * 1000), r.get('ms'), r.get('pageMs'), r.get('scoreMs'), r.get('evalMs'),
                          (obj.get('codes') or [''])[0][:400] if os.environ.get('TRACE_CODES') else None, obj.get('cps'), obj.get('tail')])
        return r
    F.ScoreServer._call = _call


def cgroup_peak():
    """Peak memory of this job's cgroup (the capped.sh scope: python + render pages + the singing model), sampled."""
    import threading
    try: cg = '/sys/fs/cgroup' + open('/proc/self/cgroup').read().strip().split(':', 2)[2]
    except Exception: return lambda: None
    peak = [0]; where = ['']
    def loop():
        while True:
            try:
                v = int(open(f'{cg}/memory.current').read())
                if v > peak[0]:
                    peak[0] = v; where[0] = STAGE[0] + ' / ' + STAGE_OP[0]
                    if os.environ.get('MEMBREAK'):   # what the memory is at the peak: cgroup stat + per-process RSS by kind
                        st = dict(l.split() for l in open(f'{cg}/memory.stat') if l.split()[0] in ('anon', 'file', 'shmem', 'kernel'))
                        procs = {}
                        for pid in open(f'{cg}/cgroup.procs').read().split():
                            try:
                                cmd = open(f'/proc/{pid}/cmdline').read().replace('\0', ' ')
                                rss = int([l for l in open(f'/proc/{pid}/status') if l.startswith('VmRSS')][0].split()[1]) // 1024
                            except Exception: continue
                            kind = ('renderer' if 'type=renderer' in cmd else 'gpu' if 'type=gpu' in cmd else 'utility' if 'type=utility' in cmd
                                    else 'zygote' if 'zygote' in cmd else 'chrome-main' if 'chrom' in cmd else 'node' if 'node ' in cmd[:30] or cmd.startswith('node')
                                    else 'some' if 'some_worker' in cmd else 'python')
                            procs.setdefault(kind, []).append(rss)
                        BREAK[0] = dict(stat_mb={k: int(v) // 2 ** 20 for k, v in st.items()}, procs={k: (len(v), sum(v)) for k, v in procs.items()})
                if MEMLOG is not None and (not MEMLOG or time.time() - MEMLOG[-1][0] >= 0.5):
                    MEMLOG.append((time.time(), round(v / 2 ** 20), STAGE[0].split('.')[-1], STAGE_OP[0]))
                    if os.environ.get('MEMLIVE'):
                        kinds = {}
                        for pid in open(f'{cg}/cgroup.procs').read().split():
                            try:
                                cmd = open(f'/proc/{pid}/cmdline').read()
                                rss = int([l for l in open(f'/proc/{pid}/status') if l.startswith('VmRSS')][0].split()[1]) // 1024
                            except Exception: continue
                            kd = 'renderer' if 'type=renderer' in cmd else 'some' if 'some_worker' in cmd else 'node' if cmd.startswith('node') else 'python' if 'python' in cmd[:60] else 'chrome'
                            kinds[kd] = kinds.get(kd, 0) + rss
                        print(f'  mem {MEMLOG[-1][1]} MB  {MEMLOG[-1][2]}  {MEMLOG[-1][3]}  {kinds}', flush=True)
            except Exception: pass
            time.sleep(0.1)
    threading.Thread(target=loop, daemon=True).start()
    def get():
        v = peak[0]; peak[0] = 0; return f'{round(v / 2 ** 20)} ({where[0]})'
    return get


def run(out, takes):
    import analysis as A, fastfit as F
    mem = cgroup_peak()
    instrument(A, F)
    S24 = F.ScoreServer(k=int(os.environ.get('LAB_PAGES', 2)), sr=24000, nice=5)
    S48 = F.ScoreServer(k=2, sr=48000, nice=5); S48.samples('http://localhost:7357/samples/uzu-drumkit/strudel.local.json')
    prof = json.load(open(PROFILE)) if os.path.exists(PROFILE) else None
    A.R.some_segments(np.zeros(48000 * 2), 48000)   # load the singing model before timing
    rows = []
    for tid in takes:
        r0 = json.load(open(f'{LAB}/takes/{tid}.json')); o = r0.get('opts') or {}
        y, sr = sf.read(f'{LAB}/takes/{tid}.wav', always_2d=True); x = y.mean(1)
        if sr != 48000: x = resample_poly(x, 48000, sr)
        p = o.get('params') or {}
        STATS.clear(); t0 = time.perf_counter()
        res, _ = A.replicate(x, float(o.get('bpm') or 0) or None, int(o.get('bars') or 0) or None, bool(o.get('countin', True)),
                             float(o.get('latency_ms', 0)) / 1000, prof if o.get('profile', True) else None, S24, S48,
                             porta=float(p.get('porta') or 0), porta_mode=p.get('porta_mode', 'always'))
        wall = time.perf_counter() - t0
        rows.append(dict(take=tid, wall_s=round(wall, 2), draft_s=res.get('draft_s'), pattern=res.get('pattern'), mem_peak_mb=mem(),
                         options=[dict(code=x['code'], loss=x['loss'], structure=x['structure'], simplified=x.get('simplified')) for x in res['options']],
                         stats={k: [v[0], round(v[1], 3)] + v[2:] for k, v in sorted(STATS.items(), key=lambda kv: -kv[1][1])},
                         trace=list(TRACE) if TRACE is not None else None))
        if TRACE is not None: TRACE.clear()
        print(f"{tid}: {wall:.1f} s  losses {[x['loss'] for x in res['options']]}  peak {rows[-1]['mem_peak_mb']} MB", flush=True)
        if BREAK[0]: print('   at peak:', json.dumps(BREAK[0]), flush=True); BREAK[0] = None
        json.dump(rows, open(out, 'w'), indent=1)
    S24.close(); S48.close()
    if MEMLOG:
        t0 = MEMLOG[0][0]; json.dump([(round(t - t0, 1), m, st, op) for t, m, st, op in MEMLOG], open(out + '.mem.json', 'w'))


def refit(out, lab, tid, k, words):
    """Profile one adjust/refit (analysis.adjust_option) on a take from another lab folder."""
    import analysis as A, fastfit as F
    mem = cgroup_peak(); instrument(A, F)
    import replicate_lines as RL
    RL.refit_excerpt = timed('replicate_lines.refit_excerpt', RL.refit_excerpt); RL.prepare_excerpt = timed('replicate_lines.prepare_excerpt', RL.prepare_excerpt)
    S24 = F.ScoreServer(k=int(os.environ.get('LAB_PAGES', 3)), sr=24000, nice=5)
    S48 = F.ScoreServer(k=2, sr=48000, nice=5); S48.samples('http://localhost:7357/samples/uzu-drumkit/strudel.local.json')
    take = json.load(open(f'{lab}/takes/{tid}.json'))
    y, sr = sf.read(f'{lab}/takes/{tid}.wav', always_2d=True); x = y.mean(1)
    if sr != 48000: x = resample_poly(x, 48000, sr)
    prof = json.load(open(PROFILE)) if os.path.exists(PROFILE) else None
    t0 = time.perf_counter(); o = A.adjust_option(x, take, k, words, S24, S48, prof, refit=True)
    print(f"refit {words}: {time.perf_counter() - t0:.1f} s loss {o['loss']} peak {mem()} MB  {o['label']}", flush=True)
    print('  stages:', {kk: [v[0], round(v[1], 2)] for kk, v in sorted(STATS.items(), key=lambda kv: -kv[1][1])[:8]})
    S24.close(); S48.close()
    if MEMLOG:
        t0 = MEMLOG[0][0]; json.dump([(round(t - t0, 1), m, st, op) for t, m, st, op in MEMLOG], open(out + '.mem.json', 'w'))


def compare(a, b):
    A_, B_ = json.load(open(a)), json.load(open(b)); same_all = True
    bt = {r['take']: r for r in B_}
    ta = tb = 0
    for r in A_:
        s = bt.get(r['take'])
        if not s: continue
        same = [x['code'] == y['code'] for x, y in zip(r['options'], s['options'])] if len(r['options']) == len(s['options']) else [False]
        same_all &= all(same); ta += r['wall_s']; tb += s['wall_s']
        print(f"{r['take']}: {r['wall_s']:6.1f} s -> {s['wall_s']:6.1f} s  ({s['wall_s'] / r['wall_s']:.2f}x)  identical codes: {same}"
              + ('' if all(same) else f"  losses {[x['loss'] for x in r['options']]} -> {[x['loss'] for x in s['options']]}"))
    print(f'total {ta:.1f} s -> {tb:.1f} s ({tb / max(ta, 1e-9):.2f}x); all identical: {same_all}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest='cmd')
    r_ = sp.add_parser('run'); r_.add_argument('out'); r_.add_argument('--takes', default=','.join(TAKES))
    c_ = sp.add_parser('compare'); c_.add_argument('a'); c_.add_argument('b')
    f_ = sp.add_parser('refit'); f_.add_argument('out'); f_.add_argument('lab'); f_.add_argument('tid'); f_.add_argument('opt', type=int); f_.add_argument('words')
    a = ap.parse_args()
    if a.cmd == 'run': run(a.out, [t for t in a.takes.split(',') if t])
    elif a.cmd == 'refit': refit(a.out, a.lab, a.tid, a.opt, json.loads(a.words))
    else: compare(a.a, a.b)
