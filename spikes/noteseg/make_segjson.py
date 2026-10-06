"""Note boundaries from the trained model for a benchmark set, in the SEG_JSON format bench_grid.py reads
({wav path: [[t0, t1, midi or NaN], ...]}, s from the start of the file), so it is compared with SOME on the same clips.

  python make_segjson.py OUT.json heldout|test_subset|molina [MODEL.onnx]
"""
import json, os, sys
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
sys.path.insert(0, '/mnt/data/Auralize/ext/render-poc')
import noteseg

out, setname = sys.argv[1], sys.argv[2]; model = sys.argv[3] if len(sys.argv) > 3 else None
if setname == 'molina':   # Molina et al. 2014 sung melodies (eval_molina.py)
    import glob
    files = sorted(glob.glob('/mnt/data/Auralize/datasets/molina2014/ATIC_DataBase_Singing/Audios/*.wav'))
else:
    D = f'/mnt/data/Auralize/datasets/humtrans/{setname}'
    files = [f'{D}/wav/{l.strip()}.wav' for l in open(f'{D}/keys.txt')]
res = {}
for p in files:
    y, sr = sf.read(p, always_2d=True); y = y.mean(1)
    x = resample_poly(y, 48000, sr) if sr != 48000 else y
    res[p] = noteseg.segments(x, 48000, model) or []
json.dump(res, open(out, 'w'))
print(out, len(res), 'clips', sum(len(v) for v in res.values()), 'notes')
