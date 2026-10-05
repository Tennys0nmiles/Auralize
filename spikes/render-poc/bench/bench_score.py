"""Throughput: session-2 path (render-server 48 kHz -> audio to Python -> 5-res mss) vs
in-page scoring (score-server, 24 kHz, 3-res), pipelined or not. Batches of 16 like CMA-ES."""
import json, os, struct, subprocess, sys, time
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fastfit as F
K = int(sys.argv[1]) if len(sys.argv) > 1 else 4
N = int(sys.argv[2]) if len(sys.argv) > 2 else 320
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class OldServer:
    def __init__(self, k):
        env = dict(os.environ, PATH=F.EXT + '/node22/bin:' + os.environ['PATH'], PLAYWRIGHT_BROWSERS_PATH=F.EXT + '/pw-browsers')
        self.p = subprocess.Popen(['nice', '-n', '10', 'node', 'render-server.mjs', str(k)], cwd=HERE, stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env)
    def _read(self, n):
        b = b''
        while len(b) < n:
            c = self.p.stdout.read(n - len(b)); b += c
        return b
    def render(self, codes, cps, tail):
        self.p.stdin.write((json.dumps(dict(codes=codes, cps=cps, tail=tail)) + '\n').encode()); self.p.stdin.flush()
        n = struct.unpack('<I', self._read(4))[0]; out = []
        for _ in range(n):
            m = struct.unpack('<I', self._read(4))[0]; out.append(np.frombuffer(self._read(m), dtype=np.float32).astype(np.float64))
        return out
    def close(self): self.p.stdin.close(); self.p.wait()

rows = []
for name in ['sung_vocadito_4', 'beatbox_Kick']:
    x48, _ = sf.read(f'/mnt/data/Auralize/renders/cmaes/{name}_target.wav')
    u, info = F.analyse(x48)
    rng = np.random.default_rng(1)
    U = [np.clip(u + 0.1 * rng.standard_normal(21), 0, 1) for _ in range(N)]
    codes = [F.code(F.decode(v), info['midi']) for v in U]
    cps = 1 / max(0.05, info['off'] - info['on'])
    pre48 = int(info['on'] * 48000); t48 = x48[pre48:]; tail48 = max(0.05, len(t48) / 48000 - 1 / cps + 0.01)
    # old path
    S = OldServer(K); S.render(codes[:16], cps, tail48)  # warm-up
    t = time.time()
    for b in range(0, N, 16):
        ys = S.render(codes[b:b + 16], cps, tail48); [F.mss(y, t48) for y in ys]
    old = N / (time.time() - t); S.close()
    # new path
    x24 = resample_poly(t48, 1, 2); tail24 = max(0.05, len(x24) / 24000 - 1 / cps + 0.01)
    S = F.ScoreServer(k=K, sr=24000, nice=10); S.set_target('t', x24)
    res = {}
    for pipe in (False, True):
        S.score('t', codes[:16], cps, tail24, pipeline=pipe)
        t = time.time(); sm = []
        for b in range(0, N, 16):
            r = S.score('t', codes[b:b + 16], cps, tail24, pipeline=pipe); sm.append(np.mean(r['scoreMs']))
        res[pipe] = (N / (time.time() - t), np.mean(sm) / (16 / K))
    S.close()
    row = dict(target=name, dur_s=round(len(t48) / 48000, 2), K=K, old_renders_per_s=round(old, 1),
               inpage_seq_per_s=round(res[False][0], 1), inpage_pipe_per_s=round(res[True][0], 1),
               score_ms_per_cand=round(res[True][1], 2))
    print(json.dumps(row), flush=True); rows.append(row)
