"""Few-shot classifier variants for the Lab's teach flow, on cached AVP 'hand' features (Personal subset: everyone
uses their own sounds, the realistic case). K taught examples per class from the participant's isolated recordings,
test on their improvisation; scaler/prior from the other participants (LOPO). 3 classes (open+closed hat = hat)."""
import numpy as np, json, sys
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
F = np.load(sys.argv[1])
lab = np.array([{'kd': 'kick', 'sd': 'snare', 'hhc': 'hat', 'hho': 'hat'}.get(l, '') for l in F['label']])
X = F['hand'].astype(float); P = np.char.add(F['sub'], F['p'].astype(str)); iso = F['kind'] != 'Improvisation'
CL = ['kick', 'snare', 'hat']; rng = np.random.default_rng(0)


def knn(Zt, yt, Z, k):
    out = []
    for z in Z:
        d = np.sqrt(((Zt - z) ** 2).sum(1)); idx = np.argsort(d)[:min(k, len(yt))]; w = {}
        for i in idx: w[yt[i]] = w.get(yt[i], 0) + 1 / (d[i] + 1e-6)
        out.append(max(w, key=w.get))
    return np.array(out)


def centroid(Zt, yt, Z):
    C = np.stack([Zt[yt == c].mean(0) for c in CL]); return np.array(CL)[np.argmin(((Z[:, None] - C[None]) ** 2).sum(-1), 1)]


res = {}
for p in [q for q in np.unique(P) if q.startswith('Personal')]:
    tr = (P != p) & (lab != ''); sc = StandardScaler().fit(X[tr]); prior = LogisticRegression(max_iter=4000).fit(sc.transform(X[tr]), lab[tr])
    te = (P == p) & ~iso & (lab != '')
    if te.sum() == 0: continue
    Zte = sc.transform(X[te]); yte = lab[te]
    res.setdefault('zero-shot LR', []).append((prior.predict(Zte) == yte).mean())
    for K in (3, 5, 8):
        for rep in range(4):
            idx = []
            for c in CL:
                cand = np.where((P == p) & iso & (lab == c))[0]
                if len(cand) >= K: idx += list(rng.choice(cand, K, replace=False))
            if len(idx) < 3 * K: continue
            Zt, yt = sc.transform(X[idx]), lab[idx]
            r = lambda name, pred: res.setdefault(f'K{K} {name}', []).append((pred == yte).mean())
            r('knn k1', knn(Zt, yt, Zte, 1)); r('knn k3', knn(Zt, yt, Zte, 3)); r('knn k5 (current)', knn(Zt, yt, Zte, 5))
            r('centroid', centroid(Zt, yt, Zte))
            r('LR user only', LogisticRegression(max_iter=4000, C=0.5).fit(Zt, yt).predict(Zte))
            # prior + user: refit LR on AVP others + user examples upweighted
            Xa = np.vstack([sc.transform(X[tr]), Zt]); ya = np.concatenate([lab[tr], yt])
            for wgt in (20, 100):
                w = np.concatenate([np.ones(tr.sum()), np.full(len(yt), wgt)])
                r(f'LR AVP+user w{wgt}', LogisticRegression(max_iter=4000).fit(Xa, ya, sample_weight=w).predict(Zte))
            # product of zero-shot probs and a kNN-ish likelihood
            pp = prior.predict_proba(Zte); order = [list(prior.classes_).index(c) for c in CL]; pp = pp[:, order]
            C = np.stack([Zt[yt == c].mean(0) for c in CL]); d2 = ((Zte[:, None] - C[None]) ** 2).sum(-1)
            for tau in (20.0, 50.0):
                lik = np.exp(-(d2 - d2.min(1, keepdims=True)) / tau)
                r(f'prior x centroid tau{int(tau)}', np.array(CL)[np.argmax(pp * lik, 1)])
out = {k: round(float(np.mean(v)), 3) for k, v in res.items()}
for k, v in sorted(out.items(), key=lambda kv: (kv[0].split()[0], -kv[1])): print(f'{k:32s} {v}')
