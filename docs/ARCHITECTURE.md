# Architecture

Status: draft, 2026-10-04. Items marked **(D#)** depend on an open decision in
[DECISIONS.md](DECISIONS.md).

## 1. Principles

1. **Code is the single source of truth.** A project is text: song settings, arrangement
   code and one code block per track. The AI, the mic and UI gestures never touch sound
   directly. They produce **edit operations** on that text (`ProjectOp`).
2. **AI writes code, never audio.** The same code always produces the same sound.
3. **Traceable.** Every sounding event carries the source spans that created it.
4. **Safe by construction.** The pattern language is parsed and interpreted from a
   whitelist. It is never `eval`'d, so AI output and shared projects cannot run arbitrary
   code.
5. **AI is optional and pluggable.** Everything except "turn words into code" works with
   no model attached. Providers sit behind one interface **(D2)**.
6. **Local-first, cheap to run.** Parsing, playback and mic analysis run on the user's
   machine. A server is optional and only ever thin.

## 2. The big picture

```
           ┌──────────── inputs ─────────────┐
 typed / spoken prompt     mic sketch        UI gesture (drag, click, mute…)
        │                      │                     │
        ▼                      ▼                     │
   ai/Composer  ◀── VocalSketch (vocal/)             │
        │  proposes                                  │
        ▼                                            ▼
   ┌──────────────────── ProjectOp batches (core/ops.ts) ───────────────┐
   │  validated by lang/ before apply · undo/redo · history · review    │
   └───────────────────────────────┬────────────────────────────────────┘
                                   ▼
                    Project (text: song + tracks)  ── save/load (D8)
                                   │ compile (lang/)
                                   ▼
                    Score IR: events + effects + origins (core/score.ts)
              ┌────────────────────┼──────────────────────┐
              ▼                    ▼                      ▼
       engine/ playback      studio/ track view      export/ WAV · MIDI · .rb
       (backend: D3)         piano roll, highlights
```

The **Score IR** is the hinge. Once code is compiled to a flat, deterministic list of
events, everything downstream (audio, visuals, export) is independent of the language and
of the audio backend.

## 3. Packages

| Package | Responsibility | Depends on |
|---|---|---|
| `core` | Types: `Project`, `Track`, `Score`, `ScoreEvent`, `SourceSpan`, `ProjectOp`, `Diagnostic`. No logic beyond pure helpers. | — |
| `lang` | Pattern language: tokenizer, parser (AST with spans), evaluator (AST → events), diagnostics with "did you mean". Also exports the spec text given to AI models. | core |
| `engine` | `AudioEngine` + `Transport` + `InstrumentRegistry` interfaces. One adapter per backend **(D3)**. Hot-swaps a single track without stopping playback. | core |
| `ai` | `ModelProvider` interface (any LLM), `Composer` (context building, tool loop, validation/repair), tool specs. | core, lang |
| `vocal` | Mic capture, onset detection, hit features, classification + calibration, quantization, pitch tracking, `VocalSketch`, speech-to-text interface **(D9)**. | core |
| `export` | Exporters: WAV (offline render), MIDI, Sonic Pi `.rb`, project archive. | core, engine |
| `apps/studio` | The UI. Web tech, shell-agnostic. | all packages |
| `apps/desktop` | Desktop wrapper, only if **D1** says app. | studio |

The rule: `packages/*` never touch the DOM, the file system or the network directly.
Platform specifics (mic, audio output, storage, model HTTP calls) are injected by the app
shell. That keeps web and desktop builds both possible.

## 4. Main flows

### 4.1 Prompt → code ("make the bass hit on the offbeats in the chorus")

1. The studio builds a `ComposeRequest`: the instruction, the current project, the
   **focus** (selected track or a clicked span) and an optional `VocalSketch`.
2. The `Composer` builds context for the model:
   - **Static** (identical on every call, so cacheable where the provider supports it):
     the language spec, the tool specs and the sound list.
   - **Volatile:** a project snapshot. By default this holds only the focused track(s),
     plus one-line summaries of the others, to keep tokens and cost down.
3. The model answers with **tool calls**, each mapping 1:1 to a `ProjectOp`
   (`add_track`, `replace_code`, `edit_code`, `edit_span`, `remove_track`, `set_song` …).
4. Each proposed op is applied to a *scratch copy* and compiled by `lang`. Any errors go
   back to the model as tool errors carrying spans and hints. This **repair loop** is
   capped at N rounds.
5. The result is one `OpBatch`. It is shown as a diff to accept or reject, or applied
   automatically **(D7)**. Either way it is a single undo step.

**No-AI mode:** the composer can instead produce a *copyable prompt* (spec + project +
instruction) for any chatbot the user already has, then parse the pasted reply back into
ops. This costs us nothing and works on day one.

### 4.2 Mic → code (beatbox, humming, noises)

```
mic ─▶ capture (count-in at song tempo) ─▶ onset detection ─▶ per-hit features
     ─▶ classify (heuristics + per-user calibration) ─▶ quantize to grid ─▶ notation
     ─▶ VocalSketch ─▶ (optional) AI picks sounds / wraps into code ─▶ ProjectOp
```

- **Deterministic parts stay deterministic.** Timing comes from DSP and quantization,
  pitch from pitch tracking. The AI never re-times your beat; it only decides *what it
  should sound like* (which kit and synth, effects) and how to fit it into the song.
- **Percussion:** "boom/ts/k/pff" are classified into kick/snare/hat/clap…
  Zero-shot heuristics use spectral centroid, noisiness and low/high band energy. A
  **calibration** mode, where the user records each sound 3–5×, enables nearest-neighbour
  classification, which works much better per person.
  Output: `s("bd ~ hh ~ sd ~ hh hh")`.
- **Melody (humming/singing):** pitch tracking (YIN-family algorithm first, a small ML
  model later) → note segmentation → `note("c4 eb4 ~ g4 …")`.
- **Noises ("whoosh", "zap", "wub"):** a timbre descriptor (brightness, noisiness, pitch
  contour, envelope) goes in the `VocalSketch`. The AI chooses and configures a synth or
  effects to imitate it. A later option is matching against the sample library with audio
  embeddings.
- **Privacy and cost:** raw audio never leaves the device; only the structured sketch
  does. This also avoids depending on models that accept audio. Some don't (for example,
  Claude's API takes text, images and PDFs, not audio).

### 4.3 UI gesture → code

UI edits are code edits too:
- Clicking a note selects its origin span.
- Changing a note's pitch from the piano roll becomes `edit_span` on that token.
- Dragging a section in the arrangement rewrites the song code.

Mixer state (mute, solo, gain, pan) is project *data*, not code, so muting never creates
a code diff.

### 4.4 Code → sound

`lang` compiles the project into a `Score` (beats-based, loop-unrolled for the song
length). The engine schedules it. When a single track's code changes during playback, only
that track is recompiled and swapped at the next bar, which gives a live-coding feel.

## 5. Source mapping (what makes precise editing work)

- The parser keeps `{start, end}` spans for every AST node, **including every token inside
  mini-notation strings**.
- During evaluation, each event collects `origin: SourceSpan[]`, innermost first: the
  token, then the call chain (`note(...)`, `.fast(2)`, …).
- The studio uses origins two ways:
  - **Highlight:** light up tokens as their events play.
  - **Scoped AI edits:** "change *this*" sends the span as focus, and the AI is asked to
    return `edit_span`.

## 6. AI layer (provider-agnostic)

- `ModelProvider` is the only thing that talks to an LLM. Planned adapter *kinds*, none
  chosen yet **(D2)**:
  - **manual:** copy/paste with any chatbot ($0)
  - **byok:** the user's own API key, stored locally
  - **local:** a model running on the user's machine through a local HTTP endpoint
  - **mcp:** desktop only. Auralize exposes itself as an MCP server so the user's existing
    AI app can drive it, on their own subscription.
  - **hosted:** our proxy with quotas. Only if we ever decide to pay for usage.
- Cost controls built into the composer, whatever the provider:
  - a static, cache-friendly prefix
  - focused context
  - small diffs (`edit_code` / `edit_span`) instead of rewriting whole tracks
  - capped repair rounds
  - a usage meter shown to the user
- **Quality bar:** an eval set of (instruction, starting project) → checks (compiles,
  touched only the intended track, the musical property holds). This is how adapters and
  models get compared fairly.

## 7. Audio engine **(D3)**

The interface is backend-neutral: `load(score)`, `updateTrack()`, `transport`,
`render()` for export. Candidate backends:

| Backend | Runs in | Sounds | Licence notes |
|---|---|---|---|
| Web Audio (e.g. Tone.js) | browser + desktop webview | build our own | MIT |
| SuperSonic (scsynth in WASM) | browser + desktop webview | Sonic Pi's synths (MIT) + samples (CC0) | engine core GPL-3 |
| Native scsynth/SuperSonic sidecar | desktop only | same as above, lowest latency | GPL-3 on distribution |

Sound names in the language resolve through an `InstrumentRegistry`, so the language
doesn't hard-code a backend **(D4)**.

## 8. Persistence **(D8)**

A project is a small folder of text, which makes it diffable and git-friendly:

```
my-song.auralize/
  project.json      settings, mixer state, track list (ids, names, colours)
  song.aura         arrangement code
  tracks/drums.aura
  tracks/bass.aura
```

- **Web:** browser storage (IndexedDB) plus import/export as a `.zip`.
- **Desktop:** real files.
- **Cloud sync/sharing:** only if decided; it is the main thing that would add server cost.

## 9. UI sketch (minimal, code-first)

```
┌──────────────────────────────────────────────────────────────────┐
│ ▶ ■ ⟲   92 BPM  4/4  C minor            undo  redo  export       │
├──────────────┬───────────────────────────────────────────────────┤
│ Drums  M S ▮ │ ▮ ▮▮ ▮  ▮ ▮▮ ▮ │ ▮ ▮▮ ▮  ▮ ▮▮ ▮ │ …               │
│ Bass   M S ▮ │ ▬▬  ▬ ▬▬       │ ▬▬  ▬ ▬▬       │ …               │
│ Keys   M S ▮ │ ███   ███      │ ███   ███      │ …               │
│ + track      │      intro     │     verse      │                 │
├──────────────┴───────────────────────────────────────────────────┤
│ Bass ▸ note("<c2 ab1 bb1 g1>!8").sound("bass.fm").lpf(900)       │
│        ^ selected note highlighted in code                       │
├──────────────────────────────────────────────────────────────────┤
│ 🎤 ● | "make the bass hit on the offbeats in the chorus"     ⏎   │
│ AI proposes: Bass · 1 edit   [view diff] [accept] [reject]       │
└──────────────────────────────────────────────────────────────────┘
```

## 10. Testing strategy

- `lang`: golden tests (code → events), with spans checked. Property tests: a fixed seed
  must always give the same output.
- `vocal`: synthetic signals (clicks at known times, sine sweeps) plus a small recorded
  fixture set, checking onsets, classes and quantized notation.
- `ai`: the eval set from §6, run per provider adapter. It costs money, so it is run
  deliberately, not in CI.
- `engine`: offline render of fixture scores, compared by loudness envelopes rather than
  bit-exact audio.

## 11. Security model

- Pattern code is interpreted from a whitelist: no `eval`, no network, no file access, and
  bounded runtime and event counts (protection against "a billion notes").
- API keys (BYOK) never leave the device except to their own provider.
- Raw mic audio never leaves the device.
