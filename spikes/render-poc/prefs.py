"""Learn a user's Replicate preferences from 3-option picks (owner design note, 2026-10-05).

Each pick says "chosen beats the other two" for one take. Two things are learned (Bradley-Terry / logistic):
  1. loss weights  w (one per feature-loss part): P(chosen > other) = sigmoid(sum_k w_k * (part_k(other) - part_k(chosen)))
     with an L2 prior pulling w towards the defaults (FEAT_W), so a few picks can't wreck the loss;
  2. style preference theta over sound-character descriptors (wave, brightness, grit, noise, attack, tone):
     P(chosen > other) = sigmoid(theta . (desc(chosen) - desc(other))), with an L2 prior towards 0.
Leave-one-out: train on all picks but one, predict the held-out pick (argmax over its options), compared with
the default rule "the lowest loss wins" (= option 1).
Usage: python prefs.py <run dir with results.json> <picks.json>   -> prints LOO accuracy and the fitted model
"""
import json, sys
import numpy as np

PARTS = ['loud', 'f0', 'voicing', 'cent', 'centAbs', 'flat', 'att']
FEAT_W = dict(loud=1, f0=1.5, voicing=0.5, cent=1, centAbs=0.8, flat=0.7, att=0.5)
DESC = ['wave', 'bright', 'grit', 'noise', 'attack', 'tone']


def load(run_dir, picks_path):
    R = {r['target']: r for r in json.load(open(f'{run_dir}/results.json'))}
    P = json.load(open(picks_path))
    data = []
    for n, p in P.items():
        if n.startswith('_') or n not in R or p.get('tag') in (None, 'none'):
            continue
        opts = R[n]['options']
        X = np.array([[o['parts48'][k] for k in PARTS] for o in opts])
        Dm = np.array([[o['descriptor'][k] for k in DESC] for o in opts])
        y = [o['tag'] for o in opts].index(p['tag'])
        data.append((n, X, Dm, y))
    return data


def fit(data, lam_w=2.0, lam_t=1.0, iters=400, lr=0.05):
    w0 = np.array([FEAT_W[k] for k in PARTS], float)
    w = w0.copy(); th = np.zeros(len(DESC))
    for _ in range(iters):
        gw = lam_w * (w - w0); gt = lam_t * th
        for _, X, Dm, y in data:
            for j in range(len(X)):
                if j == y: continue
                z = w @ (X[j] - X[y]) + th @ (Dm[y] - Dm[j])   # >0 means the model prefers the chosen one
                g = -1 / (1 + np.exp(z))                        # d/dz of -log sigmoid(z)
                gw += g * (X[j] - X[y]); gt += g * (Dm[y] - Dm[j])
        w = np.maximum(0.0, w - lr * gw); th -= lr * gt
    return w, th


def predict(w, th, X, Dm):
    # utility: low weighted loss, plus style preference
    return int(np.argmax(-(X @ w) + Dm @ th))


def main(run_dir, picks_path):
    data = load(run_dir, picks_path)
    if len(data) < 3:
        print('need at least 3 picks'); return
    hit_model = hit_default = 0
    for i in range(len(data)):
        tr = data[:i] + data[i + 1:]
        w, th = fit(tr)
        _, X, Dm, y = data[i]
        hit_model += predict(w, th, X, Dm) == y
        hit_default += int(np.argmin(X @ np.array([FEAT_W[k] for k in PARTS]))) == y
    w, th = fit(data)
    print(json.dumps(dict(picks=len(data), loo_model=f'{hit_model}/{len(data)}', loo_default_lowest_loss=f'{hit_default}/{len(data)}',
                          chance=f'{len(data) / 3:.1f}/{len(data)}',
                          weights={k: round(float(v), 3) for k, v in zip(PARTS, w)},
                          style={k: round(float(v), 3) for k, v in zip(DESC, th)}), indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
