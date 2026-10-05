## C. Recommendations, trade-offs and failure cases (synthesis)

### C1. Recommended Perform-mode pipeline and CPU budget [P]

| Stage | Component | Evidence | CPU cost on i5-13420H (estimate unless cited) |
|---|---|---|---|
| 1. Route | AudioSet tagger (CED-tiny/mini ONNX) labels the take hum / whistle / beatbox / sung syllables | AudioSet has Humming, Whistling and Beatboxing classes [A61] | ~25–30 ms per 10 s [A68] |
| 2. Cues | Interpretable descriptors: source type, onset class, duration/decay, relative brightness, register percentile, glide/vibrato, syllable class | A1.6 | < 100 ms [R] |
| 3a. Rules | Hand-written cue → family priors (A3.4) | A1.6, A3.4 | negligible |
| 3b. Render-and-compare | Render the transcribed phrase with K candidates (`renderPatternAudio` variant), then embed the take and each render | A §4; [A33][A34]; renderer [D6] | Render: OfflineAudioContext runs faster than real time, so K = 20 × 8 s is plausibly 1–3 s [R]. Embed: EfficientAT/CED tens of ms per render [R] |
| 3c. CLAP (optional) | Precomputed text embeddings × audio embedding | Unknown accuracy (A4.2) | ~63 ms per 10 s [A68] |
| 4. Priors | Role (register vs other tracks, density), style/genre, per-user bias | [A44][A48][A50] | negligible |
| 5. Output | Family-diverse top-3 with previews; calibrated auto-commit; cue chips | A3.8 | previews are the renders from 3b |

**Total.** About 1–4 s per take. That fits "a few seconds of latency" offline [R: estimate, to be benchmarked].

### C2. Approach options and trade-offs

| Approach | Strengths | Weaknesses / failure cases | Data / licence needs | Verdict |
|---|---|---|---|---|
| **Descriptor rules** (source type, onset, decay, register, syllables) | Zero-shot, transparent, cheap; explainable cue chips; supported by the human-cue literature (A1.6) | Brittle across users and mics; no single rule separates the sustained families; hand-tuning cost | none | **Ship first** as one term of the ranker |
| **Supervised family classifier on imitation data** | Directly optimises the label | Public data is single-note, "wild", mostly percussion; small instrument subsets (~800 + ~1,250 imitations); speaker leakage | VocalSketch / VIS CC BY 4.0 (VIS references keep per-file licences) | Train later on E1 data plus public sets |
| **QBV render-and-compare** | Open vocabulary: any preset or user pack can be ranked; melody mismatch removed; strongest published retrieval results (MRR 0.63 coarse [A34]) | The encoder needs imitation↔sound training. Public checkpoints have no licence [A34]; references in VimSketch carry mixed licences [A §5]; QVIM shows overfitting risk [A35] | Train on Runpod using E1 + VimSketch imitations, with references re-rendered from licence-clean presets (C5) | **Main medium-term bet** |
| **Zero-shot CLAP prompts** | No training; cheap ONNX; easy to add new labels | No published evidence on imitations; likely biased toward "a person humming" | Apache-2.0 weights | Test in E0 before relying on it |
| **Context / role priors** | Large cheap gains: zones +15 pts [A50], role 84–87% [A48]; essential for piano and guitar | Depends on project state; can override what the user meant | Lakh/Slakh CC BY 4.0 for priors; ComMU is NC | **Always on** |
| **User-in-the-loop top-3 + preference learning** | Turns errors into one click; per-user gains are well documented [A33][A44] | Cold start; needs a UI that avoids choice overload | none | **Always on** |

### C3. Preset-source strategy [P, from B5–B7]

1. **Defaults written into code.**
   - Use only licence-clean sources: superdough synths, VCSL (CC0), the Salamander piano (CC BY 3.0, credit), uzu-drumkit (Unlicense), and `gm_*` only through FluidR3/GeneralUser variants. That means explicit `.n(k)`, or better, an Auralize-owned alias map that pins file names.
   - Never rely on `n=0`.
2. **Self-host the vetted soundfont subset.** Use `setSoundfontUrl()` to serve about 83 MB of FluidR3 + GeneralUser presets. This removes the dependency on a 2019 GitHub Pages fork and the remote `eval` [B16]. Consider regenerating presets from MuseScore_General v0.2 (MIT, per-preset provenance) [C27].
3. **Hosted packs** (strudel.json + audio, with a `pack.json` licence sidecar):
   - Tier A, CC0: VSCO-2 CE, VCSL, Karoryfer, FreePats CC0, Virtuosity Drums.
   - Tier B, CC BY: Salamander full, DrumGizmo, TinySOL.
   - Tier C, GM fallback: MS Basic / FluidR3.
   - Optional Tier D, copyleft packs.
   - Gaps are filled by synth patches (C §3 coverage).
4. **Never bundle or host:** tidal-drum-machines, Dirt-Samples, `wt_digital`, or anything on the B6 avoid list. Strudel community banks may be offered as an explicit opt-in ("licence unknown").
5. **User imports.**
   - Accept SF2/SF3/DLS (spessasynth_core), SFZ (@sfz-tools/core), DecentSampler (XML) and WAV folders. ConvertWithMoss is optional for the long tail.
   - Convert to pitched `strudel.json` plus a sidecar. Keep them local-only unless the licence is CC0, CC BY or MIT-like.
   - Do not target Kontakt or factory DAW content. Warn users about rights.
6. **Fidelity escape hatch.** For velocity layers, loops and release samples, a project-prelude `registerSound` custom sampler can read the sidecar while keeping Strudel's effects [B §5.4.6].

### C4. Failure cases and mitigations

| Failure | Why (evidence) | Mitigation |
|---|---|---|
| Sustained families confused (brass / reed / flute / strings) | Wind heard as brass 22–28%; bowed collapses with name prompts [A §1.2] | Weight source type (buzz vs breath vs voiced legato); family-diverse top-3; context priors |
| Piano and guitar unrecognisable | 0.14 / 0.19 human 10-way [A §1.2] | Choose from role, genre and user default; offer as a top-3 alternative for impulsive takes |
| "Low" hum not actually low | Habitual-pitch bias [A28] | Range calibration and per-user register percentiles; output octave by role |
| Synth-like imitations ambiguous | Commercial-synth imitations hardest (0.42 / 0.29) [A1] | Context (genre, other tracks); synth presets in top-3; learn the user's habits |
| Tame onomatopoeia missing from public data | Imitators told to avoid onomatopoeia [A1] | Syllable recogniser trained on E1; cheat-sheet UI |
| Speaker identity dominates embeddings | Voice timbre is constant within a user [R] | Participant-disjoint splits; per-user normalisation; contrastive training across speakers |
| Laptop-mic bass roll-off, room noise | Ordinary mics and rooms [R] | Use harmonics-based F0; normalise spectral cues per user; robustness slices in E1 |
| Overfitting to small evaluation sets | QVIM dev→eval collapse [A35] | Held-out users; report CIs |
| Licence leakage | JCLive defaults; NC references in training data; user packs | Explicit `n` / alias map; licence-filtered training references; pack licence gate |
| WebKit-specific preset failures | `gm_synth_bass_1` variant removed for Safari [D4] | Test the shipped presets on the actual desktop webview |

### C5. Training-data note for a shippable QBV encoder [P]

In Perform mode the "references" are Auralize's own presets. That allows a cleaner training recipe:
- Pair imitations (E1, CC BY; plus VocalSketch / VIS imitations, CC BY 4.0) with references **re-rendered** from licence-clean presets: FluidR3/GU `gm_*`, VCSL, VSCO-2. This avoids training on Freesound references whose licences are mixed or non-commercial.
- Whether training on CC BY imitations creates attribution duties for the weights is unsettled. Keep an attribution file anyway.
- Train on Runpod later. Export to ONNX: the MobileNetV3 backbones are plain CNNs [R].

---

## D. Open questions (consolidated, roughly by priority)

1. **How well does zero-shot CLAP do?** Measure it on VocalSketch acoustic-instrument imitations under the same-trials 10-way protocol (A4.2). Cheap on CPU; not yet run.
2. **Render-and-compare with off-the-shelf embeddings.** Does EfficientAT/CED/PANNs/CLAP render-and-compare beat descriptor rules at family level before any imitation training?
3. **How do people imitate an intended instrument when singing melodies?** No dataset exists, so E1 must be collected. Open design questions: prompts, the name-only vs audio-prompt gap, cross-language syllables.
4. **Do context priors dominate acoustic cues in real projects?** This needs E1-C3 free-choice takes with project context, plus E4.
5. **Licences of trained weights.**
   - Weights trained on VimSketch/VIS (per-file Freesound reference licences) or MR20VI (CC BY-SA): legally unsettled.
   - CED and LAION weights: fine.
   - MS-CLAP: inconsistent licence.
6. **GeneralUser GS provenance.** The author is "not 100% sure where all of the samples originated" [C25]. Is that acceptable for commercial defaults, or should MS Basic / FluidR3 be preferred?
7. **jRhodes3c.** Its BY-SA grant names "Strudel software". Does that cover Auralize? Ask Jeff Learman (contact in [C51]).
8. **Strudel example tunes.** "Blippy Rhodes" loads `rhodes` samples (`MK2Md2*.mp3`) from `loophole-letters.vercel.app` and declares its tune code CC BY-NC-SA 4.0 [D26]. The samples' provenance is unverified, possibly jRhodes. Do not ship Strudel example tunes or their sample URLs as defaults.
9. **Ogg playback in Tauri's macOS WKWebView** [B §8]. This affects SF3 and Ogg-based packs.
10. **Freesound API commercial terms** ("negotiated on a case by case basis") [C36]. This affects any `shabda:`-style in-app search.
11. **Unverified upstream terms:** SM Drums, Naked Drums, Greg Sullivan EPs, Splendid Grand (AKAI PD, second-hand), OLPC samples [C §6].
12. **Unread sources:** Stowell & Plumbley 2008; the SkAT-VG CMMR 2017 results; Japanese instrument-onomatopoeia studies; a cappella "mouth instrument" studies; Humtap; the Tone Transfer instrument list [A §6].
