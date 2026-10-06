"""Training data for the note segmenter as shards: X (frames, 168) float16 log-CQT, Y (frames, 3) float16 targets
(active, onset, offset), starts (clip boundaries).

  python prep.py synth   OUT N [--seed S] [--workers W]     synthetic hums / sung lines (licence-clean, exact labels)
  python prep.py n20em   OUT DIR ANNOTATIONS.json            N20EMv2 isolated vocals (CC BY-SA 4.0): train / valid / test
  python prep.py vocadito OUT DIR                            Vocadito (CC BY 4.0), validation only
"""
import argparse, glob, json, os, sys
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from features import SR, HOP, cqt_feats, targets


def clip_arrays(y, notes):
    X = cqt_feats(y); act, on, off = targets(notes, len(X))
    return X.astype(np.float16), np.stack([act, on, off], 1).astype(np.float16)


def write_shard(path, items):
    Xs, Ys, st = [], [], [0]
    for X, Y in items:
        Xs.append(X); Ys.append(Y); st.append(st[-1] + len(X))
    np.savez(path, X=np.concatenate(Xs), Y=np.concatenate(Ys), starts=np.array(st, np.int64))
    print('wrote', path, len(items), 'clips', st[-1], 'frames', flush=True)


def _synth(args):
    seed, n = args
    import synth
    rng = np.random.default_rng(seed); out = []
    for _ in range(n):
        y, lab, _meta = synth.render(rng, dur_s=float(rng.uniform(4, 8)))
        out.append(clip_arrays(y, lab))
    return out


def load16(path):
    y, sr = sf.read(path, always_2d=True); y = y.mean(1)
    return resample_poly(y, SR, sr).astype(np.float32) if sr != SR else y.astype(np.float32)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('mode'); ap.add_argument('out'); ap.add_argument('a'); ap.add_argument('b', nargs='?')
    ap.add_argument('--seed', type=int, default=0); ap.add_argument('--workers', type=int, default=os.cpu_count()); ap.add_argument('--per', type=int, default=500)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    if a.mode == 'synth':
        from multiprocessing import Pool
        N = int(a.a); jobs = [(a.seed * 100000 + k, min(a.per, N - k * a.per)) for k in range((N + a.per - 1) // a.per)]
        with Pool(a.workers) as pool:
            for k, items in enumerate(pool.imap(_synth, jobs)):
                write_shard(f'{a.out}/synth_{a.seed}_{k:03d}.npz', items)
    elif a.mode == 'n20em':
        ann = json.load(open(a.b)); groups = {}
        for item, d in ann.items():
            vp = glob.glob(f'{a.a}/**/{item}/vocals.wav', recursive=True)
            if not vp: continue
            y = load16(vp[0]); notes = [[on, off, p] for on, off, p in d['midi']]
            split = {'train': 'train', 'valid': 'val', 'val': 'val'}.get(d.get('split', 'train'), 'test')
            # long songs: cut into ~30 s pieces at silences so features stay comparable to short takes
            L = len(y) / SR; cuts = [0.0]
            while cuts[-1] + 30 < L:
                c = cuts[-1] + 30; gap = [b for (_, b, _) in notes if c - 8 < b < c + 8 and not any(o < b + 0.3 < f for o, f, _ in notes)]
                cuts.append(min(gap, key=lambda b: abs(b - c)) + 0.15 if gap else c)
            cuts.append(L)
            for c0, c1 in zip(cuts, cuts[1:]):
                seg = y[int(c0 * SR):int(c1 * SR)]
                ns = [[o - c0, f - c0, p] for o, f, p in notes if o >= c0 and o < c1]
                if len(seg) > SR and ns: groups.setdefault(split, []).append(clip_arrays(seg, ns))
            print(item, split, round(L, 1), 's', flush=True)
        for split, items in groups.items():
            for k in range(0, len(items), a.per): write_shard(f'{a.out}/real_{split}_n20em_{k // a.per:03d}.npz', items[k:k + a.per])
    elif a.mode == 'vocadito':
        items = []
        for f in sorted(glob.glob(f'{a.a}/Annotations/Notes/*_notesA1.csv')):
            name = os.path.basename(f).replace('_notesA1.csv', '')
            rows = np.loadtxt(f, delimiter=',', ndmin=2)
            notes = [[t, t + d, 69 + 12 * np.log2(hz / 440)] for t, hz, d in rows]
            items.append(clip_arrays(load16(f'{a.a}/Audio/{name}.wav'), notes))
        write_shard(f'{a.out}/real_val_vocadito.npz', items)


if __name__ == '__main__':
    main()
