"""Train the note segmenter (D16): a small CRNN over the log-CQT predicting, per 10 ms frame, note-active, onset and
offset. Data: shards written by prep.py (synthetic clips + licence-clean real singing). Validation: onset F1
(50 ms) after decoding, on held-out real clips. Exports ONNX for the Lab (onnxruntime, no torch needed there).

  python train.py --data DIR --out DIR [--steps 20000] [--batch 32] [--frames 400]
"""
import argparse, glob, json, os, time
import numpy as np
import torch, torch.nn as nn
from features import BINS, decode


class Seg(nn.Module):
    def __init__(self, bins=BINS, ch=(16, 32, 64), hid=128):
        super().__init__()
        layers, c0, fb = [], 1, bins
        for c in ch:
            layers += [nn.Conv2d(c0, c, 3, padding=1), nn.BatchNorm2d(c), nn.ReLU(), nn.Conv2d(c, c, 3, padding=1), nn.BatchNorm2d(c),
                       nn.ReLU(), nn.MaxPool2d((2, 1))]
            c0, fb = c, fb // 2
        self.conv = nn.Sequential(*layers)
        self.proj = nn.Linear(c0 * fb, 256)
        self.gru = nn.GRU(256, hid, batch_first=True, bidirectional=True)
        self.head = nn.Linear(2 * hid, 3)

    def forward(self, x):                 # x: (B, T, F) -> logits (B, T, 3): active, onset, offset
        z = self.conv(x.transpose(1, 2).unsqueeze(1))
        B, C, Fp, T = z.shape
        z = torch.relu(self.proj(z.permute(0, 3, 1, 2).reshape(B, T, C * Fp)))
        z, _ = self.gru(z)
        return self.head(z)


def load_shards(pattern):
    clips = []
    for f in sorted(glob.glob(pattern)):
        d = np.load(f, allow_pickle=False)
        X, Y, st = d['X'], d['Y'], d['starts']
        for i in range(len(st) - 1):
            if st[i + 1] - st[i] >= 50: clips.append((X[st[i]:st[i + 1]], Y[st[i]:st[i + 1]]))
    return clips


def batch(clips, weights, B, T, rng):
    xs, ys = [], []
    for k in rng.choice(len(clips), B, p=weights):
        X, Y = clips[k]
        if len(X) > T: a = int(rng.integers(0, len(X) - T)); X, Y = X[a:a + T], Y[a:a + T]
        pad = T - len(X)
        xs.append(np.pad(X.astype(np.float32), ((0, pad), (0, 0)), constant_values=-1)); ys.append(np.pad(Y.astype(np.float32), ((0, pad), (0, 0))))
    return torch.from_numpy(np.stack(xs)), torch.from_numpy(np.stack(ys))


THRS = (0.3, 0.4, 0.5, 0.6)


def onset_f1(model, clips, dev, tol=5):
    """Onset F1 (+-50 ms) over validation clips after decoding, for each onset threshold in THRS (the best one is
    used for model selection: the probabilities sharpen as training goes on, so a fixed 0.5 would mislead)."""
    model.eval(); c = {t: [0, 0, 0] for t in THRS}
    with torch.no_grad():
        for X, Y in clips:
            p = torch.sigmoid(model(torch.from_numpy(X.astype(np.float32))[None].to(dev)))[0].cpu().numpy()
            ref = [i for i in range(len(Y)) if Y[i, 1] >= 0.99]
            for t in THRS:
                est = [a for a, b in decode(p[:, 0], p[:, 1], thr_on=t)]
                used = set(); tp = fp = 0
                for e in est:
                    m = [r for r in ref if abs(r - e) <= tol and r not in used]
                    if m: used.add(min(m, key=lambda r: abs(r - e))); tp += 1
                    else: fp += 1
                c[t][0] += tp; c[t][1] += fp; c[t][2] += len(ref) - len(used)
    model.train()
    f = {t: 2 * tp / max(1, 2 * tp + fp + fn) for t, (tp, fp, fn) in c.items()}
    t = max(f, key=f.get)
    return f[t], t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--steps', type=int, default=20000); ap.add_argument('--batch', type=int, default=32); ap.add_argument('--frames', type=int, default=400)
    ap.add_argument('--real_weight', type=float, default=0.35, help='share of each batch drawn from real singing')
    ap.add_argument('--eval_every', type=int, default=500); ap.add_argument('--no_export', action='store_true')
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    synth = load_shards(f'{a.data}/synth_*.npz'); real = load_shards(f'{a.data}/real_train_*.npz'); val = load_shards(f'{a.data}/real_val_*.npz')
    clips = synth + real
    w = np.array([(1 - a.real_weight) / max(1, len(synth))] * len(synth) + [a.real_weight / max(1, len(real))] * len(real)) if real else np.ones(len(synth))
    w = w / w.sum()
    print(f'clips: synth {len(synth)}, real {len(real)}, val {len(val)}; device {dev}', flush=True)
    model = Seg().to(dev); opt = torch.optim.AdamW(model.parameters(), 1e-3, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, 2e-3, total_steps=a.steps, pct_start=0.05)
    pos_w = torch.tensor([1.0, 6.0, 3.0], device=dev); lw = torch.tensor([1.0, 2.0, 0.7], device=dev)
    rng = np.random.default_rng(0); best = (-1, 0); log = []; t0 = time.time()
    for step in range(1, a.steps + 1):
        x, y = batch(clips, w, a.batch, a.frames, rng); x, y = x.to(dev), y.to(dev)
        logits = model(x)
        loss = (nn.functional.binary_cross_entropy_with_logits(logits, y, pos_weight=pos_w, reduction='none').mean((0, 1)) * lw).sum()
        opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(model.parameters(), 3.0); opt.step(); sched.step()
        if step % a.eval_every == 0 or step == a.steps:
            f1, thr = onset_f1(model, val, dev) if val else (0.0, None)
            log.append(dict(step=step, loss=round(float(loss), 4), val_onset_f1=round(f1, 4), thr_on=thr, s=round(time.time() - t0)))
            print(json.dumps(log[-1]), flush=True)
            if f1 > best[0]: best = (f1, step); torch.save(model.state_dict(), f'{a.out}/best.pt')
            torch.save(model.state_dict(), f'{a.out}/last.pt')
    json.dump(dict(log=log, best_f1=best[0], best_step=best[1]), open(f'{a.out}/train_log.json', 'w'), indent=1)
    model.load_state_dict(torch.load(f'{a.out}/best.pt', map_location=dev)); model.eval().cpu()
    if a.no_export: return
    torch.onnx.export(model, torch.zeros(1, 500, BINS), f'{a.out}/noteseg.onnx', input_names=['x'], output_names=['logits'],
                      dynamic_axes={'x': {1: 'T'}, 'logits': {1: 'T'}}, opset_version=17)
    print('exported', f'{a.out}/noteseg.onnx', 'best val onset F1', best, flush=True)


if __name__ == '__main__':
    main()
