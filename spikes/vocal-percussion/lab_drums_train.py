"""Train + evaluate the Lab's 3-class (kick/snare/hat) hit classifier on AVP 'hand' features (cached by features.py).
Writes apps/lab/drums_model.json (zero-shot LR, all participants). Protocols as classify_eval.py:
B zero-shot LOPO (train others, test held-out improvisation); D few-shot kNN with K own isolated examples per class
(standardised with the AVP scaler, as the Lab does). AVP: Zenodo 3250230, CC BY 4.0."""
import json, sys
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

D = np.load(sys.argv[1])
OUT = sys.argv[2]
MAP = {'kd': 'kick', 'sd': 'snare', 'hhc': 'hat', 'hho': 'hat'}
CL = ['kick', 'snare', 'hat']
lab = np.array([MAP.get(l, '') for l in D['label']]); ok = lab != ''
X = D['hand'].astype(np.float64)[ok]; y = lab[ok]; P = (np.char.add(D['sub'], D['p'].astype(str)))[ok]
iso = (D['kind'] != 'Improvisation')[ok]
rng = np.random.default_rng(0)


def lr():
    return LogisticRegression(C=1.0, max_iter=4000)


def knn_pred(Ztr, ytr, Zte, k=5):
    out = []
    for z in Zte:
        d = np.sqrt(((Ztr - z) ** 2).sum(1)); idx = np.argsort(d)[:min(k, len(ytr))]
        w = {}
        for i in idx: w[ytr[i]] = w.get(ytr[i], 0) + 1 / (d[i] + 1e-6)
        out.append(max(w, key=w.get))
    return np.array(out)


res = {'B_zeroshot_LOPO': [], **{f'D_fewshot_K{k}': [] for k in (2, 3, 5, 8)}}
for p in np.unique(P):
    te = (P == p) & ~iso
    if te.sum() == 0: continue
    tr = P != p
    sc = StandardScaler().fit(X[tr]); m = lr().fit(sc.transform(X[tr]), y[tr])
    res['B_zeroshot_LOPO'].append((m.predict(sc.transform(X[te])) == y[te]).mean())
    for k in (2, 3, 5, 8):
        accs = []
        for rep in range(5):
            idx = []
            for c in CL:
                cand = np.where((P == p) & iso & (y == c))[0]
                if len(cand) >= k: idx += list(rng.choice(cand, k, replace=False))
            if len(idx) < 3 * k: continue
            accs.append((knn_pred(sc.transform(X[idx]), y[idx], sc.transform(X[te])) == y[te]).mean())
        if accs: res[f'D_fewshot_K{k}'].append(np.mean(accs))
summ = {k: round(float(np.mean(v)), 3) for k, v in res.items() if v}
summ['n_participants'] = len(res['B_zeroshot_LOPO'])
print(json.dumps(summ))
sc = StandardScaler().fit(X); m = lr().fit(sc.transform(X), y)
order = [list(m.classes_).index(c) for c in CL]
json.dump(dict(classes=CL, mean=sc.mean_.tolist(), scale=sc.scale_.tolist(), coef=m.coef_[order].tolist(),
               intercept=m.intercept_[order].tolist(), trained_on='AVP Personal+Fixed, all events (Zenodo 3250230, CC BY 4.0)',
               eval=summ), open(OUT, 'w'), indent=0)
