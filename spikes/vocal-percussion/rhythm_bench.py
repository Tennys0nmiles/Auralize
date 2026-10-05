"""End-to-end benchmark of the Lab's rhythm tab (apps/lab/analysis.rhythm) on real vocal percussion.
Two-bar beatbox patterns on a 16th grid are assembled from AVP isolated hits (Zenodo 3250230, CC BY 4.0) of held-out
participants, with human timing (constant lag + per-hit jitter), a 1-bar count-in of silence and a low noise floor,
then analysed exactly as a Lab take (count-in cut, onsets, classification, DP quantisation).
The zero-shot classifier is retrained without the test participant (LOPO) so its score is honest; 'teach' runs give
the k-NN K examples per class from the participant's other isolated hits (not used in the patterns).
Metrics (per take, averaged): hit F (right 16th step), class accuracy on matched hits, exact F (step + drum),
bar-pattern exact rate. Usage: python rhythm_bench.py <name> [--teach K] [--jitter 0.02] [--n 10]"""
import argparse, json, os, sys, tempfile
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '../../apps/lab')); sys.path.insert(0, '/mnt/data/Auralize/ext/render-poc')
from avp_common import participants, load_file
ap = argparse.ArgumentParser(); ap.add_argument('name'); ap.add_argument('--teach', type=int, default=0); ap.add_argument('--jitter', type=float, default=0.02)
ap.add_argument('--n', type=int, default=8); ap.add_argument('--parts', type=int, default=14); ap.add_argument('--seed', type=int, default=1)
ap.add_argument('--params', default='{}'); a = ap.parse_args()
FEAT = os.environ.get('AVP_FEATURES', '/tmp/claude-1000/-home-xesun/d2758244-e0ff-456e-ba41-7a66612c89cc/scratchpad/exp/features.npz')
os.environ['AURALIZE_LAB'] = tempfile.mkdtemp()   # empty examples store unless --teach
import analysis as A, drums as Dm
MAP = {'Kick': 'kick', 'Snare': 'snare', 'HHclosed': 'hat', 'HHopened': 'hat'}
rng = np.random.default_rng(a.seed)
F = np.load(FEAT); lab = np.array([{'kd': 'kick', 'sd': 'snare', 'hhc': 'hat', 'hho': 'hat'}.get(l, '') for l in F['label']])
X = F['hand'].astype(np.float64); P = np.char.add(F['sub'], F['p'].astype(str))


def lopo_model(pid):
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    tr = (P != pid) & (lab != '')
    sc = StandardScaler().fit(X[tr]); m = LogisticRegression(C=1.0, max_iter=4000).fit(sc.transform(X[tr]), lab[tr])
    order = [list(m.classes_).index(c) for c in Dm.CLASSES]
    return dict(classes=Dm.CLASSES, mean=sc.mean_, scale=sc.scale_, coef=m.coef_[order], intercept=m.intercept_[order])


def hits_of(p):
    out = {'kick': [], 'snare': [], 'hat': []}
    for kind, c in MAP.items():
        y, sr, on, _ = load_file('Personal', p, kind)
        y = resample_poly(y, 48000, sr); on = np.sort(on)
        for i, o in enumerate(on):
            nx = on[i + 1] if i + 1 < len(on) else o + 0.4
            seg = y[int(max(0, o - 0.01) * 48000):int(min(o + 0.35, nx - 0.02) * 48000)]
            if len(seg) > 0.04 * 48000: out[c].append(seg)
    return out


def pattern():
    g = {}
    for s in (0, 16): g[s] = 'kick'
    for s in (8, 24):
        if rng.random() < 0.6: g[s] = 'kick'
    for s in (4, 12, 20, 28): g[s] = 'snare'
    for s in range(32):
        if s in g: continue
        if s % 2 == 0 and rng.random() < 0.8: g[s] = 'hat'
        elif s % 2 == 1 and rng.random() < 0.12: g[s] = rng.choice(['hat', 'kick'])
        elif s % 4 == 2 and rng.random() < 0.15: g[s] = 'kick'
    return dict(sorted(g.items()))


def render(g, bank, bpm):
    step = 60 / bpm / 4; lead = 4 * 4 * step; lag = rng.uniform(-0.025, 0.03)
    n = int((lead + 32 * step + 0.8) * 48000); x = rng.normal(0, 10 ** (-55 / 20), n)
    times = {s: lead + s * step + lag + rng.normal(0, a.jitter) for s in g}
    ss = sorted(g)
    for i, s in enumerate(ss):
        seg = bank[g[s]][rng.integers(len(bank[g[s]]))].copy()
        if i + 1 < len(ss):  # a voice makes one sound at a time: cut at the next hit
            L = max(0.03, times[ss[i + 1]] - times[s]); m = int(L * 48000)
            if len(seg) > m: seg = seg[:m]; seg[-min(240, m):] *= np.linspace(1, 0, min(240, m))
        seg = seg / (np.max(np.abs(seg)) + 1e-9) * 10 ** (rng.uniform(-8, 0) / 20) * 0.6
        i0 = int(times[s] * 48000); x[i0:i0 + len(seg)] += seg[:max(0, n - i0)]
    return x


def score(g, hits):
    est = {}
    for h in hits:
        if 'step' in h and 0 <= h['step'] < 32: est.setdefault(h['step'], h['cls'])
    on = sum(1 for s in est if s in g); ex = sum(1 for s, c in est.items() if g.get(s) == c)
    f = lambda m: 2 * m / max(1, len(g) + len(est))
    bars = [all(est.get(s) == g.get(s) for s in range(b * 16, b * 16 + 16)) for b in (0, 1)]
    return dict(hit_F=f(on), exact_F=f(ex), cls_acc=ex / max(1, on), bar_exact=float(np.mean(bars)), n_ref=len(g), n_est=len(est))


ps = participants('Personal'); rng.shuffle(ps); ps = ps[:a.parts]
rows = []
for p in ps:
    pid = f'Personal{p}'
    Dm._M = lopo_model(pid)
    bank = hits_of(p)
    if any(len(v) < 4 for v in bank.values()): continue
    if a.teach:  # first K hits of each class teach the k-NN; patterns use the rest
        ex = []
        for c, v in bank.items():
            idx = rng.permutation(len(v)); teach, rest = [v[i] for i in idx[:a.teach]], [v[i] for i in idx[a.teach:]]
            for seg in teach:
                y22 = resample_poly(seg, 22050, 48000)
                f = Dm.features_for(np.concatenate([np.zeros(220), y22, np.zeros(2205)]), [0.01])[0]
                ex.append((f, c))
            bank[c] = rest
        open(A.CAL, 'w').write(''.join(json.dumps(dict(f=[float(v) for v in f], cls=c)) + '\n' for f, c in ex))
    elif os.path.exists(A.CAL): os.unlink(A.CAL)
    for i in range(a.n):
        bpm = float(rng.uniform(80, 130)); g = pattern(); x = render(g, bank, bpm)
        res, _ = A.rhythm(x, bpm, 2, True, 0.0, json.loads(a.params))
        rows.append(dict(p=p, bpm=bpm, **score(g, res['hits'])))
m = lambda k: round(float(np.mean([r[k] for r in rows])), 3)
s = dict(name=a.name, teach=a.teach, jitter=a.jitter, params=a.params, takes=len(rows), hit_F=m('hit_F'), cls_acc=m('cls_acc'), exact_F=m('exact_F'), bar_exact=m('bar_exact'),
         est_per_ref=round(sum(r['n_est'] for r in rows) / sum(r['n_ref'] for r in rows), 3))
print(json.dumps(s))
with open(os.path.join(HERE, 'rhythm_bench_results.jsonl'), 'a') as fh: fh.write(json.dumps(s) + '\n')
