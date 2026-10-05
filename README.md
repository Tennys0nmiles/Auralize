# Auralize

Describe music by typing, talking or beatboxing, and an AI writes **code** that plays it.
The code is the song: you see it as tracks, you can edit any part of it exactly, and it
always sounds the same. The AI writes code, never audio. That is the difference from
generative-audio tools such as Suno, and the reason editing stays precise.

> **Status:** planning and skeleton (2026-10-04). Interfaces only, nothing runs yet.
> Open decisions are listed in [docs/DECISIONS.md](docs/DECISIONS.md) and need the owner's call.

## Core ideas

- **Code is the single source of truth.** Typed prompts, voice, mic sketches and UI drags
  all become *edits to code*.
- **One track = one block of code** in a small, safe pattern language
  ([docs/LANGUAGE.md](docs/LANGUAGE.md)). It is parsed, never `eval`'d.
- **Every note knows which characters of code made it.** Click a note to jump to its code;
  ask for a change to *that* note.
- **Works with zero AI.** Manual coding, playback and mic-to-pattern run locally. The AI
  provider is pluggable, and choosing one is still an open decision.
- **Cheap to run.** Everything core runs on the user's machine.

## Layout

```
docs/
  ARCHITECTURE.md   how the pieces fit together; main flows
  LANGUAGE.md       draft spec of the pattern language
  DECISIONS.md      open decisions (owner to decide) and the decision log
  ROADMAP.md        milestones and exit criteria
packages/           platform-agnostic TypeScript; no UI, no platform APIs
  core/             project model, Score IR, edit operations, diagnostics
  lang/             pattern language: parse → evaluate → Score events
  engine/           playback interface (audio backend undecided)
  ai/               provider-agnostic composer: prompt → validated code edits
  vocal/            mic: beatbox → drum pattern, humming → notes, noises → sound sketch
  export/           exporters: WAV, MIDI, Sonic Pi .rb, project archive
apps/
  studio/           the UI (web tech): tracks, code panel, prompt/mic bar
  desktop/          desktop wrapper, only if we ship as an app (decision D1)
```

The packages contain **TypeScript interfaces only**. There are no dependencies and nothing
is installed; see the roadmap for what gets built first.
