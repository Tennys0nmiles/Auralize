"""Throughput of the Step B feature loss vs number of pages (pod scaling test).
Usage: python bench/bench_feat.py SRC_DIR K1,K2,... [N]"""
import json, os, sys, time
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fastfit as F, synthtpl as T
src = sys.argv[1]; Ks = [int(k) for k in sys.argv[2].split(',')]; N = int(sys.argv[3]) if len(sys.argv) > 3 else 640
for name in ['sung_vocadito_4', 'beatbox_Kick']:
    x48, _ = sf.read(f'{src}/{name}_target.wav'); _, info = F.analyse(x48)
    x48a = x48[int(info['on'] * 48000):]; pl = T.plan(x48a, 48000, info, F.yin_f0)
    x24 = resample_poly(x48a, 1, 2); cps = 1 / max(.05, pl['dur']); tail = max(.05, len(x24) / 24000 - 1 / cps + .01)
    for fx in (False, True):
        st = T.Structure(wave='sawtooth', noise=True, click=True, fx=fx)
        u0 = st.encode(pl['vals']); rng = np.random.default_rng(0)
        codes = [st.code(np.clip(u0 + 0.15 * rng.standard_normal(st.n), 0, 1), pl['midi']) for _ in range(N)]
        for K in Ks:
            S = F.ScoreServer(k=K, sr=24000); S.set_target('t', x24, dict(mode='feat'))
            S.score('t', codes[:K * 2], cps, tail)
            t = time.time()
            for b in range(0, N, 64):
                S.score('t', codes[b:b + 64], cps, tail)
            rate = N / (time.time() - t); S.close()
            print(json.dumps(dict(target=name, fx=fx, K=K, cand_per_s=round(rate, 1))), flush=True)
