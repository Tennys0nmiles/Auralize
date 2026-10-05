# 07: Audio-embedding models for Auralize (licences, CPU speed, vocal-imitation evidence)

_Session 2, 2026-10-05. Rebuilt from the previous session's working files in `/mnt/data/Auralize/models/emb/` (models, ONNX exports, `bench/*.py`, `bench/results_*.json`), which had no notes. Tags: **[V]** verified in a primary source this session; **[M]** measured here; **[D]** derived; **[R]** recalled. The human-study and query-by-vocal-imitation (QBV) literature is covered in depth in [03-instrument-choice-presets.md](03-instrument-choice-presets.md) §A1–A2; this file summarises it and adds licences and timings._

## 0. Key takeaways

1. **Where embeddings help Auralize:**
   - **routing** a take (beatbox / hum / whistle / sung syllables / noise) with an AudioSet tagger;
   - ~~per-hit features for beatbox classification~~: measured worse than hand-crafted features (track 1 §3.3);
   - **ranking kits and presets** by similarity between the user's sound and rendered candidates (track 3);
   - **a perceptual term in the Replicate loss**, or a final re-ranking of Replicate candidates (track 4). For the inner CMA-ES loop, spectral/descriptor losses are cheaper and more controllable.
2. **Commercially usable, CPU-fast choices exist:**
   - **CED-tiny / CED-mini** (Apache-2.0 weights, ONNX on Hugging Face): ~3–4 ms per 1 s clip, ~25–30 ms per 10 s clip on the target laptop, even under heavy load [M].
   - **EfficientAT MobileNet mn04 / mn10** (MIT code; 4 MB / 20 MB ONNX exports made here) [V, M].
   - **LAION-CLAP** (Apache-2.0 weights; Xenova ONNX q8 audio encoder 34 MB): ~63 ms per 10 s [M]. It is the only one with a text side, so it can do zero-shot "a trumpet" vs "a flute" labels.
3. **Vocal imitations are hard for general embeddings.** The best published QBV systems reach MRR ≈ 0.6 on coarse VimSketch retrieval, and the 2025 QVIM challenge's eval-set MRR was only 0.21–0.36 (track 3 §A2.2). Zero-shot CLAP on imitations has no published evaluation. So embeddings should *rank and suggest* (top-3 with user choice), never decide silently.
4. **Avoid for shipping:** MERT (CC BY-NC 4.0), the best QBV checkpoints (Greif et al.; no licence file), MS-CLAP (MS-PL on Hugging Face vs CC BY 3.0 US on Zenodo: inconsistent). M2D's repo has a non-standard licence (GitHub reports NOASSERTION); read it before use.
5. **General caveat:** every AudioSet-trained model was trained on YouTube audio. The weight licences (Apache-2.0, MIT, CC BY) are what we rely on, but the training-data provenance is the same for all of them.

## 1. Candidate models

| Model | Weights licence | Code licence | Size | Output | Notes |
|---|---|---|---|---|---|
| **CED** tiny / mini / small / base (`mispeech/ced-*`) | **Apache-2.0** [V, HF API] | GPL-3.0 (`RicherMans/CED`) [V, GitHub API] | tiny ≈ 5.5 M params | AudioSet 527-class logits + embedding | ONNX on HF; we only need the ONNX, not the GPL training code |
| **EfficientAT** MobileNetV3 mn04 / mn10 (`fschmid56/EfficientAT`) | released with the MIT repo [V] | **MIT** [V] | mn04 4.0 MB, mn10 19.5 MB ONNX (exported here) | AudioSet logits + embedding | Basis of the JKU QBV system (Greif et al. 2024) |
| **LAION-CLAP** HTSAT-unfused (`laion/clap-htsat-unfused`); larger_clap_general | **Apache-2.0** [V, HF API] | CC0-1.0 (`LAION-AI/CLAP`) [V] | q8 audio encoder 34 MB (Xenova ONNX) | joint audio–text 512-d | Zero-shot text labels; runs in transformers.js |
| **PANNs** Cnn14 etc. (`qiuqiangkong/audioset_tagging_cnn`) | CC BY 4.0 (Zenodo) [track 3] | **MIT** [V] | Cnn14 327 MB | AudioSet logits + 2048-d | Large; older |
| **AST** (`MIT/ast-finetuned-audioset-10-10-0.4593`) | **BSD-3-Clause** [V, HF API] | BSD | ~87 M params | AudioSet logits | Too slow for per-hit use on CPU [D] |
| **BEATs** (`microsoft/unilm`) | MIT repo [V]; checkpoints hosted separately | MIT | ~90 M params | embedding | Strong tagger; CPU cost similar to AST [R] |
| **OpenL3** (`marl/openl3`) | code MIT [V]; weights per README | MIT | ~4.7 M params | 512/6144-d | Older self-supervised music/env embedding |
| **MS-CLAP** (`microsoft/msclap`) | **MS-PL** on HF [V] (Zenodo copy CC BY 3.0 US, per track 3) | MIT | | audio–text | Licence inconsistency → caution |
| **M2D** (`nttcslab/m2d`) | see repo (NOASSERTION) [V] | NOASSERTION | | embedding | Read the licence before use |
| **MERT** (`m-a-p/MERT-v1-95M`) | **CC BY-NC 4.0** [V] | | 95 M | music embedding | Research only |
| Greif et al. QBV / QVIM baseline checkpoints | **no licence file** [track 3] | | | QBV embedding | Research only, with permission |

## 2. CPU speed on the target laptop [M]

i5-13420H, onnxruntime CPU EP, random input, median of repeated runs. **Measured while the machine was heavily loaded by other jobs** (load average ~20 on 12 threads), so these are pessimistic. Source: `/mnt/data/Auralize/models/emb/bench/results_4.json`, `results_8_1.json`.

| Model | threads | 1 s clip | 5 s | 10 s | 16 × 1 s batch |
|---|---|---|---|---|---|
| CED-tiny | 4 | 2.9 ms | 13.3 ms | 24.8 ms | 38 ms |
| CED-tiny | 1 | 5.0 ms | 20.1 ms | 44.1 ms | 64 ms |
| CED-mini | 4 | 3.9 ms | 16.1 ms | 30.3 ms | 47 ms |
| CED-small | 4 | 6.1 ms | 26.2 ms | 52.7 ms | 88 ms |
| CED-base | 4 | 18.3 ms | 85.3 ms | 179 ms | 272 ms |
| CED-base | 1 | 38.6 ms | 189 ms | 389 ms | 567 ms |
| CLAP audio q8 (Xenova) | 4 | – | – | 63 ms | 581 ms (8 × 10 s) |
| CLAP audio fp32 | 4 | – | – | 77 ms | 661 ms (8 × 10 s) |
| CLAP audio q8 | 1 | – | – | 123 ms | |

Implications [D]:
- A 30-hit beatbox take costs < 0.1 s of CED-tiny embedding time.
- Ranking 128 GM presets for a phrase (render + embed ~2 s clips) costs ~1 s of embedding with CED-tiny; rendering dominates (track 5).
- An embedding term inside CMA-ES (2,000 candidates × 1 s) would add ~6–10 s per segment with CED-tiny: affordable for a final re-rank of the top ~50 candidates, wasteful as the inner loss.

**Idle-machine re-timing (session 2, load < 3, 4 threads)** [M] (`bench/bench_onnx2.py` → `bench/results_onnx2_idle.txt`); input is the 128-band log-mel (EfficientAT) or raw waveform (CED):

| Model | 0.5 s | 1 s | 2 s | 5 s | 10 s | 16 × 1 s |
|---|---|---|---|---|---|---|
| EfficientAT mn04_as (ONNX, 4.0 MB) | 0.44 ms | 0.86 ms | 0.80 ms | 1.22 ms | 2.14 ms | 3.3 ms |
| EfficientAT mn10_as (ONNX, 19.5 MB) | 1.34 ms | 1.56 ms | 2.01 ms | 3.35 ms | 6.38 ms | 13.1 ms |
| CED-tiny (ONNX) | | 2.97 ms | | 11.9 ms | | |
| EfficientAT mel front-end (torch) | | 0.65 ms | | 2.2 ms | | |

So **EfficientAT mn04 is ~3× cheaper than CED-tiny** and cheap enough to use as a re-ranking term over hundreds of candidates; at ~1.5 ms per 1 s candidate it could even sit inside the search loop as a secondary loss (compare the ~15 ms render).

## 3. Evidence on vocal imitations (summary of track 3)

- Humans reproduce pitch and tempo absolutely, brightness only relative to their own voice, and collapse onsets to abrupt vs gradual (Lemaitre et al. 2016).
- VocalSketch acoustic-instrument imitations, 20-way: stacked-autoencoder features + SVM and Timbre-Toolbox + SVM give MRR ≈ 0.5 (Zhang & Duan).
- Learned QBV: TL-IMINET fine-grained MRR 0.356; JKU dual MobileNet (EfficientAT-based) MRR 0.631 on coarse VimSketch; QVIM 2025 eval MRR 0.21–0.36 after dev-set overfitting.
- One extra imitation as feedback adds ~0.05–0.10 MRR.
- **Consequence:** for Perform-melody instrument choice, embeddings are one cue among register, articulation, envelope and source type (lip buzz → brass, whistle → flute/whistle, hum → pad/organ/strings…), and the UI offers top-3.

## 4. TODO
- ~~Re-time EfficientAT and CED-tiny on an idle machine~~ done (§2).
- ~~AVP per-hit classification~~ done (track 1 §3.3): **generic embeddings lost to hand-crafted features** for calibrated beatbox classification (EfficientAT 0.75–0.78, CED 0.67–0.73, hand-crafted 0.82 mean accuracy). Use embeddings for routing, kit/preset ranking and Replicate re-ranking, not for drum-hit classification.
- Zero-shot CLAP on VocalSketch acoustic-instrument imitations (track 3 TODO E0; needs the 4.6 GB VocalSketch audio).
