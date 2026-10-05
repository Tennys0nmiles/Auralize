# Research spikes (2026-10-05)

Throw-away scripts that produced the measurements in [docs/research/](../docs/research/). They are kept for reproducibility, not as product code. Datasets, models, audio and `node_modules` live on the external SSD under `/mnt/data/Auralize/` and are not in git.

| Folder | What | Doc |
|---|---|---|
| `render-poc/` | Headless Strudel/superdough rendering: browser route (`browser-renderer.mjs`, deterministic and page-recycling), Node route, chunked long renders, batch render server, benchmarks, determinism and leak tests; `cmaes_vocal.py` (CMA-ES fits of 10 vocal sounds) with `results.json`, `summary.md` and the fitted patches in `fits/` | [05](../docs/research/05-strudel-audit.md), [04 §5.6](../docs/research/04-sound-matching.md) |
| `render-poc/` (session 3) | Step A: `src/score.mjs` (in-page FFT loss + imitation-feature loss), `score-server.mjs`, `fastfit.py`, `step_a.py`, `bench/bench_score.py`. Step B: `synthtpl.py` (synth-only templates), `step_b.py` (structure search, lockstep CMA-ES, LM, simplification), `make_listen.py`, `bench/bench_feat.py`; results in `render-poc/results/` | [04 §5.7–5.8](../docs/research/04-sound-matching.md) |
| `runpod/` | `pack.sh` + `setup_pod.sh`: reusable CPU-pod setup (Node 22, Playwright Chromium, Python venv) for the search scripts | [runpod/README.md](runpod/README.md) |
| `sound-matching-pilot/` | Session-1 pilot on supradough with synthetic voices (`pilot2.py`, log) | [04 §5.5](../docs/research/04-sound-matching.md) |
| `vocal-percussion/` | AVP onset evaluation, ADTOF transfer test, per-hit features, classification protocols | [01](../docs/research/01-vocal-percussion.md) |
| `f0bench/` | f0 tracker benchmark on vocadito (accuracy, robustness, speed) | [02 §A.9](../docs/research/02-melody-transcription.md) |
| `notes-bench/` | Note-level evaluation on a 50-clip HumTrans subset (basic-pitch, essentia, pYIN-notes) | [02 §2](../docs/research/02-melody-transcription.md) |
| `rhythm-quant/` | Synthetic simulation of known-tempo rhythm quantisation | [02 §D.1](../docs/research/02-melody-transcription.md) |
| `embeddings/` | CPU timing of CED, CLAP and EfficientAT ONNX models | [07](../docs/research/07-embeddings.md) |

**Paths.** Several scripts hard-code paths on the SSD (`/mnt/data/Auralize/...`). Some session-1 scripts also refer to the old session scratchpad (`/tmp/claude-1000/.../d2758244.../scratchpad/...`); that folder is backed up at `/mnt/data/Auralize/ext/prev-scratchpad/`, so replace the prefix when re-running.

**Environments.** Python venvs at `/mnt/data/Auralize/venv` (main), `/mnt/data/Auralize/ext/venv-f0`, `venv-notes` and `/mnt/data/Auralize/venv-emb`; Node 22 at `/mnt/data/Auralize/ext/node22`; Playwright's Chromium at `/mnt/data/Auralize/ext/pw-browsers`. See `render-poc/README.md` for the render setup.

**Licences of inputs.** AVP and vocadito are CC BY 4.0; HumTrans is CC BY-NC 4.0 (evaluation only); ADTOF weights are CC BY-NC-SA 4.0 (evaluation only).
