"""Classification protocols on AVP with cached features (ground-truth onsets).
A  calibrated (user-based): train own isolated, test own improvisation
B  zero-shot LOPO: train other participants (isolated+improv, same subset), test held-out improvisation
C  hybrid: B's training data + own isolated (upweighted)
D  few-shot: K own isolated examples per class (K=1,3,5,10), with and without the zero-shot prior
E  cross-vocabulary zero-shot: train on the other subset (all participants except p), test p
"""
import json, sys, collections
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.metrics import f1_score

D = np.load('/tmp/claude-1000/-home-xesun/d2758244-e0ff-456e-ba41-7a66612c89cc/scratchpad/exp/features.npz')
sub, P, kind, lab = D['sub'], D['p'], D['kind'], D['label']
iso = kind != 'Improvisation'
CL = np.array(['kd', 'sd', 'hhc', 'hho'])
y = np.searchsorted(CL, lab) if False else np.array([list(CL).index(l) if l in CL else -1 for l in lab])
ok = y >= 0
print('events', len(y), 'unlabelled', (~ok).sum())


def feats(name):
    if name == 'hand': return D['hand'].astype(np.float64)
    if name == 'mel': return D['mel'].astype(np.float64)
    if name == 'effat': X = D['effat'].astype(np.float64); return X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)
    if name == 'ced': return D['ced'].astype(np.float64)
    if name == 'hand+effat': return np.hstack([feats('hand'), feats('effat') * 10])
    raise ValueError(name)


def make_clf(name, ntrain):
    if name == 'knn':
        return KNeighborsClassifier(n_neighbors=min(5, max(1, ntrain)), weights='distance')
    if name == 'lr':
        return LogisticRegression(C=1.0, max_iter=3000)
    raise ValueError(name)


def fit_predict(Xtr, ytr, Xte, clf, w=None, fname=''):
    sc = StandardScaler().fit(Xtr)
    A, B = sc.transform(Xtr), sc.transform(Xte)
    if fname == 'mel':
        k = min(48, A.shape[0] - 1, A.shape[1])
        pca = PCA(n_components=k, random_state=0).fit(A); A, B = pca.transform(A), pca.transform(B)
    m = make_clf(clf, len(ytr))
    if len(np.unique(ytr)) == 1:
        return np.full(len(B), ytr[0]), None
    if w is not None and clf == 'lr':
        m.fit(A, ytr, sample_weight=w)
    else:
        m.fit(A, ytr)
    pr = m.predict_proba(B)
    full = np.zeros((len(B), 4)); full[:, m.classes_] = pr
    return full.argmax(1), full


def summarize(preds):
    """preds: list of (participant, ytrue, ypred)."""
    acc_p = [np.mean(yt == yp) for _, yt, yp in preds]
    yt = np.concatenate([a for _, a, _ in preds]); yp = np.concatenate([b for _, _, b in preds])
    m3 = lambda v: np.where(v == 3, 2, v)
    return dict(acc_part=float(np.mean(acc_p)), acc_pool=float(np.mean(yt == yp)),
                acc3_pool=float(np.mean(m3(yt) == m3(yp))), macroF1=float(f1_score(yt, yp, average='macro')),
                n_part=len(preds), n_ev=int(len(yt)))


results = {}
FEATS = ['hand', 'mel', 'effat', 'ced', 'hand+effat']
for S in ['Personal', 'Fixed']:
    parts = sorted(set(P[(sub == S)]))
    for fname in FEATS:
        X = feats(fname)
        for clf in ['knn', 'lr']:
            out = collections.defaultdict(list)
            for p in parts:
                own_iso = (sub == S) & (P == p) & iso & ok
                own_imp = (sub == S) & (P == p) & ~iso & ok
                others = (sub == S) & (P != p) & ok
                yt = y[own_imp]
                # A calibrated
                yp, _ = fit_predict(X[own_iso], y[own_iso], X[own_imp], clf, fname=fname)
                out['A_calibrated'].append((p, yt, yp))
                # B zero-shot LOPO
                yp, prB = fit_predict(X[others], y[others], X[own_imp], clf, fname=fname)
                out['B_zeroshot_LOPO'].append((p, yt, yp))
                # C hybrid (LR uses weights; kNN just pools)
                tr = others | own_iso
                w = np.where(own_iso[tr], 10.0, 1.0)
                yp, _ = fit_predict(X[tr], y[tr], X[own_imp], clf, w=w, fname=fname)
                out['C_hybrid'].append((p, yt, yp))
                # E cross-vocabulary
                S2 = 'Fixed' if S == 'Personal' else 'Personal'
                xo = (sub == S2) & (P != p) & ok
                yp, _ = fit_predict(X[xo], y[xo], X[own_imp], clf, fname=fname)
                out['E_crossvocab_zeroshot'].append((p, yt, yp))
                # D few-shot
                rng = np.random.default_rng(0)
                idx_iso = np.where(own_iso)[0]
                if fname not in ('hand', 'effat', 'hand+effat'):
                    continue
                for K in [1, 3, 5, 10]:
                    for seed in range(2):
                        sel = []
                        for c in range(4):
                            cand = idx_iso[y[idx_iso] == c]
                            if len(cand): sel += list(rng.choice(cand, size=min(K, len(cand)), replace=False))
                        sel = np.array(sel)
                        m = np.zeros(len(y), bool); m[sel] = True
                        yp, _ = fit_predict(X[m], y[m], X[own_imp], clf, fname=fname)
                        out[f'D_fewshot_K{K}'].append((p, yt, yp))
                        if clf != 'lr':
                            continue
                        tr = others | m
                        w = np.where(m[tr], 20.0, 1.0)
                        yp, _ = fit_predict(X[tr], y[tr], X[own_imp], clf, w=w, fname=fname)
                        out[f'D_fewshot_K{K}+prior'].append((p, yt, yp))
            for k, v in out.items():
                results[f'{S}|{fname}|{clf}|{k}'] = summarize(v)
            print(S, fname, clf, {k: round(summarize(v)['acc_part'], 3) for k, v in out.items()}, flush=True)
json.dump(results, open('/tmp/claude-1000/-home-xesun/d2758244-e0ff-456e-ba41-7a66612c89cc/scratchpad/exp/classify_results.json', 'w'), indent=1)
