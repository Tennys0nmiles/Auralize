"""EfficientAT mn04 embeddings (MIT; ONNX export from session 2) for a list of WAV files.
Run with /mnt/data/Auralize/venv-emb/bin/python.  Usage: python emb.py list.txt out.npz [max_seconds]"""
import os, sys
import numpy as np, soundfile as sf, torch, onnxruntime as ort
from scipy.signal import resample_poly
sys.path.insert(0, '/mnt/data/Auralize/models/emb/EfficientAT')
from models.preprocess import AugmentMelSTFT
mel = AugmentMelSTFT(n_mels=128, sr=32000, win_length=800, hopsize=320).eval()
so = ort.SessionOptions(); so.intra_op_num_threads = 4
sess = ort.InferenceSession('/mnt/data/Auralize/models/emb/bench/mn04_as.onnx', so, providers=['CPUExecutionProvider'])
paths = [l.strip() for l in open(sys.argv[1]) if l.strip()]
maxs = float(sys.argv[3]) if len(sys.argv) > 3 else 4.0
embs, keep = [], []
for p in paths:
    try:
        y, sr = sf.read(p, always_2d=True); y = y.mean(1)
        y = resample_poly(y, 32000, sr) if sr != 32000 else y
        y = y[:int(maxs * 32000)]
        if len(y) < 3200: y = np.pad(y, (0, 3200 - len(y)))
        y = y / (np.max(np.abs(y)) + 1e-9) * 0.5
        with torch.no_grad():
            m = mel(torch.tensor(y, dtype=torch.float32)[None]).unsqueeze(1).numpy()
        e = sess.run(['embedding'], {'mel': m})[0][0]
        embs.append(e / (np.linalg.norm(e) + 1e-9)); keep.append(p)
    except Exception as ex:
        print('skip', p, ex)
np.savez(sys.argv[2], paths=np.array(keep), emb=np.array(embs, dtype=np.float32))
print(len(keep), 'embeddings ->', sys.argv[2])
