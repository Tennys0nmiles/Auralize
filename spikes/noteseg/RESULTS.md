# D16 note segmenter: results (2026-10-06)

Model v1 (`/mnt/data/Auralize/models/noteseg/noteseg.onnx`): run 1's best validation checkpoint (step 2000; 35% real
singing per batch). Decoding thresholds tuned on the HumTrans tuning set: onset 0.4, activity 0.5.
All rows use our pitch, spelling and grid rules; only the note boundaries differ. `eval_all.sh` reproduces them.

| Test (higher is better) | SOME | model v1 | onset-first |
|---|---|---|---|
| HumTrans tuning set (50, used to tune the rules), step+pitch F | 0.798 | 0.797 | |
| HumTrans held-out (150), step+pitch F | 0.726 | **0.740** | 0.706 |
| HumTrans held-out, step F (note starts on the right 16th) | 0.876 | **0.892** | 0.870 |
| HumTrans held-out, COnP (free timing, 50 ms) | 0.669 | **0.691** | 0.639 |
| HumTrans held-out, pitch sequence | 0.783 | **0.796** | 0.736 |
| Molina sung melodies (38), COnP | 0.718 | **0.780** | |
| Molina, COnPOff (note ends too) | 0.364 | **0.601** | |
| Owner's sing-backs (8, latency 318 ms), step+pitch F | 0.903 | **0.982** | 0.877 |
| Owner's sing-backs, step F | 0.959 | **1.000** | 0.950 |

Training notes:
- Run 1 (35% real): val onset F1 0.864 at step 1000, peak 0.871 at step 2000, then down to 0.852 by step 8000 as it fit
  the synthetic data; stopped.
- Run 2 (60% real, model selection over onset thresholds): peak 0.869 at step 1500, then down; stopped.
- Both peak early: more real data or augmentation (pitch shift, noise, room) is the next lever, not more steps.
- Cost: one RTX A5000 pod for 1.3 h (data download and synthesis included), about $0.36.
