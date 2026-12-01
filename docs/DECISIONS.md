# Decisions

The decision log records what the owner has decided. Open decisions list the options and
a recommendation. **These are the owner's calls**; recommendations are only input.

## Decision log (decided)

| # | Decision | Date |
|---|---|---|
| L1 | The code is the single source of truth; the app writes code, never audio. | 2026-10-04 |
| L2 | ~~Our own pattern language~~ → superseded by L5. | 2026-10-04 |
| L3 | Any AI layer is **provider-agnostic and pluggable**, with a no-AI mode; no API key is assumed. | 2026-10-04 |
| L4 | Running cost must stay near $0: core features run on the user's machine. | 2026-10-04 |
| L5 | **Build on Strudel** (language + superdough engine). Auralize is therefore **AGPL-3.0-or-later**. | 2026-10-04 |
| L6 | **Pivot:** the main function is *mic noise → Strudel track*, in two modes, **Replicate** and **Perform**. Text/voice prompts → code is secondary. | 2026-10-05 |
| L7 | Auralize is a **desktop application**, not a webpage. (Resolves old D1.) | 2026-10-05 |
| L8 | ~~Replicate is literal (voice colour included)~~ → **revised 2026-10-05: Replicate = the synth sound the voice was imitating.** The output should sound like a synth, not a voice. Match the features imitations carry (pitch and its movement, loudness shape and rhythm, relative brightness, noisy vs tonal, attack sharpness), not voice-specific detail (formants, breath). Search only synth-like code (oscillators, filters, FM, noise, effects; no vowel/formant layers). The take as a sample remains a fallback. | 2026-10-05 |
| L9 | **Workflow = record a take, then convert.** Offline analysis; a few seconds of latency is fine; rhythmic takes are recorded against the project tempo with a count-in. | 2026-10-05 |
| L10 | **Perform presets** come from Strudel's built-in sounds (GM soundfonts, VCSL, drum-machine banks, Dirt-Samples), free redistributable libraries we add, and the user's own packs. **Not** DAWs or VSTs driven over MIDI. | 2026-10-05 |
| L11 | **Licence policy for assets:** non-commercial (NC) models and datasets are fine for research and evaluation only; anything shipped must allow commercial use; GPL/AGPL are fine. | 2026-10-05 |
| L12 | Defaults accepted: amateur voices on laptop or headset mics in normal rooms; the user picks the mode (auto-detection is a nice-to-have); zero-shot first, improved by optional per-user calibration and corrections. | 2026-10-05 |
| L13 | Heavy compute may use Runpod (prepaid credit); each pod is announced first with purpose, GPU, runtime and cost. | 2026-10-05 |
| L14 | The project lives in a **private GitHub repo**, `Tennys0nmiles/Auralize`. | 2026-10-05 |
| L15 | **Optional text hints** for Replicate and Perform matching ("drums", "techno synth", "heavy bass, low bit depth, crunchy"). **Always read by an LLM, never a keyword table** (must be robust and flexible): a small local model by default (no API key, $0), or the user's own provider. It turns the hint into validated constraints that narrow the deterministic audio analysis. Off by default; without a hint the pipeline works from audio alone. Design: [APPROACH.md §5](APPROACH.md). | 2026-10-05 |
| L16 | **Per-user voice calibration** at first use (~1 min, owner 2026-10-05): silence, "ooh"/"eee", "mmm"/"hhhh", a low→high siren, a steady "aah", "ta"/"ma" along a click (beatbox examples later, per mode). Features that people only imitate *relative to their own voice* (brightness, noisiness, register, attack, wobble) are measured as a position within the user's own range before being compared with synth ranges; 3-option picks refine the mapping. Rationale: research/03 (brightness imitated relative only; register compression) and listening rounds 1–2 ("ee" vs "oo", thud vs piercing, over-read wobble). | 2026-10-05 |

Consequences of L5 + L7 for the old open decisions: **D1** (web vs app) → app (L7);
**D3** (audio backend) → superdough (L5); **D4** (sound names) → Strudel's names;
**D5** (language details) → Strudel's syntax, with the convention 1 cycle = 1 bar;
**D6** (Auralize's licence) → AGPL-3.0-or-later.

---

## Open decisions

### D11. Desktop shell: Electron or Tauri? — OPEN (recommendation: Electron)
| | Electron | Tauri |
|---|---|---|
| Web Audio engine | Chromium everywhere: the same engine strudel.cc users mostly hear, and the one we measured | OS webview: WebKit on macOS/Linux, Chromium-based WebView2 on Windows |
| Replicate search ↔ playback parity | Identical engine for both | Differs per OS; a fit made against one engine can sound different on another (Node vs Chromium measured 16.5 dB SNR apart) |
| Download size | ~100 MB | ~10 MB |
| Mic constraints (AEC/NS/AGC off) | Chromium honours them | Varies by webview |

**Recommendation: Electron**, because Replicate depends on search renders sounding exactly
like playback. Owner to confirm.

### D12. Patents — LOW RISK, design-around already in place
Patents cover the specific combination in their claims, not generic techniques. The two
relevant US patents each need a specific neural element:
- Bace US 11,978,473: a CNN whose input layer is sized to the user's recorded sounds.
- ByteDance US 12,437,735: a network trained on beatbox audio that outputs an activation
  map of hit times.

Auralize's drum pipeline uses DSP onsets, hand-crafted features and k-NN, with no neural
network, which is also the variant that measured best. It therefore doesn't contain either
claim's elements (our reading, not legal advice). Writing the code ourselves would *not*
by itself avoid a patent; avoiding the claimed elements does. The constraint only bites if
we later want one of those two neural designs.
**Recommendation:** keep the design; optionally get a short attorney opinion before a
*commercial* release; not needed for a free/open-source release.

### D13. Report the offline-render determinism bug upstream? — OPEN
We found that superdough's `ended`-event cleanup races `OfflineAudioContext` rendering
(non-deterministic `vowel` output), and three smaller offline-render bugs
([research/05](research/05-strudel-audit.md) §4.1, §4.5). An existing upstream
issue (#2117, load-dependent non-determinism of `renderPatternAudio`) is probably a
different cause: our renderer does not reproduce it.
**Recommendation:** file a concise, human-written report with the minimal repro on
Codeberg (no LLM-written patches, given maintainers' stance). Posting publicly is the
owner's call.

### D16. Which note segmenter ships? — DECIDED 2026-12-01: (b), Auralize's own note model is the default
Owner (2026-12-01): "if the other note model [is] much better then change it". It was: the owner's 8 sing-backs 0.982 vs
SOME 0.903 (re-run through `analysis.melody` on the switch), HumTrans held-out 0.740 vs 0.726, Molina 0.780 vs 0.718,
note ends 0.601 vs 0.364; Replicate fits closer on 5 of 8 takes, equal on 2, worse on 1 (a sliding line). Since
2026-12-01 it is the default (A) in the Lab, the Studio and Replicate (`SEG_MODEL=nn`, set in `analysis.py`;
`SEG_MODEL=some` switches back); SOME stays as the Lab's B for comparison until it is removed.

Found 2026-10-05, session 3 part 2:
The best melody transcription measured so far uses note boundaries from **SOME** (openvpi): MIT code, but the
checkpoint's weights are non-commercial, so under L11 it can't ship. Pitch, key spelling and the beat grid are
ours. Benchmarks (HANDOFF, session 3 part 2):
- Molina sung melodies: onset+pitch F 0.757 vs 0.46 for our own onset-first segmenter.
- Hums: about equal.

Options:
- (a) ship our onset-first segmenter, which is fine on hums and weak on sung syllables;
- (b) train a small onset/offset model on commercially usable data (vocadito CC BY, our own recordings, synthetic
  data) with SOME as a teacher on unlabelled audio (needs a licence check on distillation);
- (c) find another singing transcriber with clean weights.

**Recommendation:** (b), with (a) as the fallback. Keep SOME in the research Lab, where the owner's A/B votes show
how much it matters on real takes.

### D17. Ask new users to teach their drum sounds at first use? — OPEN
People's own beatbox sounds are hard to classify zero-shot: AVP "Personal" ≈ 0.6–0.73 for kick/snare/hat. With 3–5
taught hits per sound it reaches 0.82–0.86 (`rhythm_bench.py`).
**Recommendation:** make a 20-second "teach your kick, snare, hat" step part of first use of drum mode (next to L16
voice calibration), skippable.

### D15. Which LLM reads text hints? — OPEN; the eval says local models are too weak
**Measured (session 3 part 2, `spikes/hints/`; 50 hints including vague, slangy and contradictory ones; laptop CPU, 4 threads, shared with other jobs):**

| model | format | field accuracy | invented constraints | fully right (of 50) | median latency |
|---|---|---|---|---|---|
| Granite-3.3-2B | dense | 0.80 | 86% | — | 15 s |
| Granite-3.3-2B | sparse | 0.46 | 23% | 1 | 13 s |
| Qwen3-1.7B | sparse | 0.53 | 16% | 3 | 8 s |
| Qwen3-4B | sparse | 0.69 | 19% | 3 | 15 s |
| Phi-4-mini | sparse | 0.55 | 25% | 1 | 15 s |
| SmolLM3-3B | sparse | 0.41 | 17% | 1 | 7 s |

None is good enough, and all are slow. This agrees with the owner's concern ("small local models … very bad and slow").
**Recommendation (changed):** read hints with an online model through the user's own API key (L3 already allows
BYOK), e.g. a small fast hosted model. Keep the hint box off when there's no key, or offer Qwen3-4B as a clearly
labelled "offline, rough" fallback. Next step: run the same eval against one hosted model once the owner provides a key.

Original framing (kept for history):
Candidates with shippable licences: Qwen3-1.7B or Qwen3-4B (Apache-2.0), Phi-4-mini (MIT), SmolLM3-3B, Granite-3.3-2B (Apache-2.0). Trade-off: bigger understands more unusual descriptions; smaller downloads faster (~1 vs ~2.5 GB) and answers faster on the laptop CPU.
**Recommendation:** build a ~50-hint eval (hint → expected constraints, including vague, slangy and contradictory hints), test 2–3 candidates on the laptop, and ship the smallest that passes. Download on first use of the hint box, not with the installer.

### D2. Which AI adapters first, and who pays? — PARTLY DECIDED (L3), lower priority now
Options: manual copy-paste ($0), BYOK, local model, MCP (desktop makes this possible),
hosted proxy (we pay). **Recommendation:** manual + BYOK later; nothing in the first
prototype needs an LLM.

### D7. How AI or mic edits are applied — OPEN
Review (diff + accept/reject) or auto-apply with undo. For mic takes the natural UI is
"insert as a new clip/track, then edit". **Recommendation:** auto-insert mic results as an
undoable edit; review-by-default for AI edits.

### D8. Where projects live — OPEN
**Recommendation:** local folders (ARCHITECTURE.md §5), no cloud sync in v1.

### D9. Speech-to-text for spoken prompts — OPEN, secondary
**Recommendation:** defer; a local Whisper-class model later, if spoken prompts matter.

### D10. UI framework — minor
Any of React, Svelte or Solid. **Recommendation:** whichever the owner prefers to maintain.

### D14. How much Replicate fidelity is "enough"? — OPEN (answered by the prototype)
The prototype's listening test (PROTOTYPE.md §3) sets the bar. If compact Strudel code
cannot reach it, choose between "Replicate-lite" (take as sample + fitted Strudel
processing) and a custom Auralize synth voice (less portable code).
