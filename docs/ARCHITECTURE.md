# Architecture

Status: revised 2026-10-05 after the research phase ([RESEARCH.md](RESEARCH.md)). Items
marked **(D#)** depend on an open decision in [DECISIONS.md](DECISIONS.md). The
pre-pivot version (own pattern language, backend undecided) is superseded; its language
spec is in [archive/LANGUAGE.md](archive/LANGUAGE.md).

## 1. Principles

1. **Code is the single source of truth.** A project is Strudel code: one block per track
   plus song settings. The mic, the UI and the optional AI only ever produce **edits to
   that code**.
2. **Strudel is the language and the engine** (decided, L5). Auralize code runs unchanged
   on strudel.cc. Auralize-only features must not break that, except an explicit opt-in
   such as a custom voice (R7 in APPROACH.md).
3. **One engine for search and playback.** Replicate scores candidates by rendering them
   with the same superdough build and the same Chromium Web Audio that plays the project.
   Measured: Node's Web Audio and Chromium differ audibly (16.5 dB SNR on a filtered saw),
   so a fit made in one engine would not sound the same in the other.
4. **Deterministic analysis.** Seeded renders, fixed model versions, no hidden randomness:
   the same take and settings give the same code.
5. **Local-first and cheap.** All analysis runs on the user's CPU. Models are small ONNX
   files with permissive licences. A server is never required.
6. **AI is optional and pluggable** (L3). No feature in the mic pipeline depends on an LLM. An optional text hint per take (L15) can narrow the search. The hint is always read by an LLM (a small local model by default, or the user's provider), which only turns it into validated, structured constraints.

## 2. The big picture

```
 mic take (record against click, count-in)          typed / spoken prompt (secondary)
        │                                                     │
        ▼                                                     ▼
 Capture + latency correction                           ai/Composer (optional, D2)
        │                                                     │
        ▼                                                     │
 Analysis worker (vocal/) ──────────────┐                     │
   routing · onsets · f0 · notes ·      │                     │
   features · embeddings · key/tempo    │                     │
        │                               │                     │
   ┌────┴──────────────┐                │                     │
   ▼                   ▼                ▼                     │
 Perform              Replicate      Instrument choice        │
 drums / melody       patch search   (rank presets)           │
 → mini-notation      (CMA-ES)          │                     │
   │                   │  ▲             │                     │
   │                   ▼  │ renders     │                     │
   │            Search renderer (hidden Chromium, superdough) │
   │                   │                │                     │
   └─────────┬─────────┴────────────────┘                     │
             ▼                                                ▼
     Code edits (ProjectOp batches): validated by evaluating with Strudel, undoable
             ▼
     Project = Strudel code per track ──► Strudel REPL (scheduler + superdough) ──► audio out
             │                                   │
             ▼                                   ▼
     timeline / piano roll from queryArc()   highlights from hap source locations
```

## 3. Components

| Component | Runs in | Responsibility |
|---|---|---|
| **App shell** | Electron main process | windows, file system, permissions, launching workers **(D1/D11)** |
| **Studio UI** | renderer window | track timeline, code panel, record bar, suggestion lists, corrections |
| **Playback** | renderer window | Strudel `repl()` / `webaudioRepl()`: evaluate code, schedule, superdough audio; per-track blocks with mute/solo (`name:` labels, `_` mute, `S` solo) |
| **Capture** | renderer window | `getUserMedia` with AEC/NS/AGC **off**, AudioWorklet raw PCM, click track, latency calibration |
| **Analysis worker** (`packages/vocal`) | Node worker / utility process | onsets, f0 (SwiftF0 ONNX, pYIN), notes, tuning/key, rhythm DP, features, embeddings (EfficientAT/CED ONNX), routing |
| **Search renderer** | hidden Chromium window(s), K pages | renders candidate code offline (OfflineAudioContext), seeded, `ended`-cleanup disabled, pages recycled every ~100 renders; chunked overlap-add for long renders |
| **Replicate search** | analysis worker + search renderer | patch IR, DSP initialisation, structure loop + CMA-ES, loss (in-page FFT), simplification, code emission |
| **Perform** | analysis worker | drums: calibrated k-NN → grid DP → `s()`; melody: notes → grid DP → `note()`/`n().scale()`; instrument ranking via render + embed |
| **Hint parser** | local LLM process (llama.cpp-style, downloaded on first use) or the user's configured provider | optional text hint → grammar-constrained constraint JSON, grounded in Strudel's control registry and the loaded sound libraries, validated before use; plus a CLAP text–audio ranking term. Feeds routing, Replicate templates/ranges and preset filtering ([APPROACH.md §5](APPROACH.md)). No keyword tables |
| **Calibration store** | local files | per-user drum examples, corrections, instrument choices (for k-NN and re-ranking) |
| **AI layer** (`packages/ai`) | optional | provider-agnostic `ModelProvider`; manual copy-paste mode; edits code via validated ops |

`packages/*` stay free of DOM and platform APIs where possible; the Electron shell injects
mic, storage and windows.

## 4. Main flows

### 4.1 Record → Perform (drums)
1. Count-in at the project tempo; record N bars; subtract the measured latency.
2. Onsets (HFC detection, log-RMS refinement) → per-hit features → k-NN on the user's
   calibrated classes (zero-shot prior from AVP until calibrated).
3. Grid DP to 16ths (triplets allowed per beat) → velocities → `s("bd ~ sd ~, hh*8")`.
4. Kit suggestions: the user's hits vs each drum bank's samples by embedding similarity.
5. The user fixes any hit (class or position) in the piano roll; the fix is stored as a new
   calibration example. Output is one undoable code edit on the track.

### 4.2 Record → Perform (melody)
f0 → notes (HMM + energy onsets) → tuning and key (project key if set) → grid DP →
expression (velocity, vibrato, scoops, legato) above thresholds → `note("…")` per bar →
instrument top-3 (cues + render-and-embed) → code edit.

### 4.3 Record → Replicate
1. Segment the take; analyse f0, loudness, formants, noisiness, transients.
2. Choose candidate structures (oscillator types, layers, segments).
3. CMA-ES per structure against the search renderer (budget set by a quality slider:
   ~250 renders "quick", ~2,000 "best").
4. Re-rank the best candidates with an embedding term; simplify; emit code; show the
   loss and an A/B player (take vs fit). The take itself is always offered as a sample
   fallback.

### 4.4 Code → sound and back
The project is evaluated by Strudel. The timeline is drawn from `pattern.queryArc()`, and
clicking a note uses the hap's `context.locations` (character offsets in the code) to
select the token that made it. UI edits (move a note, change a drum) are text edits to that
token. Mixer state (mute, solo, gain) is project data, not code.

## 5. Project format **(D8)**

```
my-song.auralize/
  project.json        tempo, key, meter, track list, mixer state, latency calibration
  tracks/drums.strudel
  tracks/lead.strudel
  takes/2026-10-05-001.wav        recorded takes (kept for re-analysis and as sample fallback)
  calibration/drums/*.wav         the user's labelled examples
```

## 6. Performance budget (measured on the target laptop)

| Operation | Measured | Target in the app |
|---|---|---|
| 1 s candidate render, one page | 5.7 ms in-page | – |
| Candidate throughput, 8 pages | ~190 renders/s (simple), ~86/s (supersaw) | – |
| Replicate fit, 1,500 renders, 1 s sound | ~35 s (Python loss bottleneck) | ≤ 10 s per 1,000 renders with the loss in-page |
| Embedding, 1 s clip | 0.9 ms (EfficientAT mn04) | – |
| Export of a 1-minute song | 4.4 s chunked (61 s dense pattern) | – |

## 7. Testing
- Renderer: determinism tests (repeat / new page / new browser), leak test, chunked vs
  full equivalence (scripts in `spikes/render-poc/bench/`).
- Perform: AVP and vocadito regression sets; the owner's labelled set (PROTOTYPE.md §4);
  metrics per stage (onset F, class F, COnP, exact-slot accuracy, edits per bar).
- Replicate: fixed target set with stored losses; periodic listening tests.

## 8. Security and privacy
- Strudel code from shared projects is JavaScript and is evaluated. Treat shared projects
  like code: run them in the renderer sandbox (context isolation, no Node integration in the
  window that evaluates user code) and show where a project came from.
- Raw mic audio never leaves the device unless the user exports it.
- API keys (if any) are stored locally and only sent to their provider.
