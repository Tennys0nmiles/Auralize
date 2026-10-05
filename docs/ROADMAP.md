# Roadmap

Revised 2026-10-05 after the research phase. Each milestone is usable on its own. None
needs an LLM or a paid service.

| Milestone | Builds | Exit criteria | Needs decided |
|---|---|---|---|
| **M0 Research** ✅ | Research notes, renderer PoC, CMA-ES spike, benchmarks | [RESEARCH.md](RESEARCH.md), [APPROACH.md](APPROACH.md), [PROTOTYPE.md](PROTOTYPE.md) written | — |
| **M1 Prototype** (CLI, no UI) | P1 Replicate, P2 drums, P3 melody, P4 listening page ([PROTOTYPE.md](PROTOTYPE.md)) on the owner's recordings | The success/kill criteria in PROTOTYPE.md §3 are evaluated; go / pivot per mode | owner's test set recorded |
| **M2 Shell + playback** | Electron app; Strudel REPL per track (labelled blocks, mute/solo); code panel; transport; project folder format | A 4-track Strudel project plays in sync; editing one track hot-swaps it | D11, D8 |
| **M3 Record + Perform** | Capture (AEC/NS/AGC off), latency calibration, count-in; drums with calibration; melody; instrument suggestions; corrections that become calibration data | M1's Perform criteria hold inside the app; a take becomes an editable track in ≤ 5 s | D7 |
| **M4 Timeline** | Timeline and piano roll from `queryArc()`; click a note → its code token; edit notes → code edits | A person can record, fix and arrange a 1-minute song without typing code | D10 |
| **M5 Replicate in the app** | Search renderer (hidden Chromium pages, recycled), patch IR, structure loop + CMA-ES, in-page loss, quality slider, A/B player, sample fallback | M1's Replicate criteria hold in the app; a "quick" fit takes ≤ 10 s | D14 |
| **M6 Packs + export** | User sample packs and soundfonts; export WAV (chunked render), MIDI, the Strudel code | A finished song exports and its code plays on strudel.cc | — |
| **M7 Optional AI** | Provider-agnostic composer for text/voice prompts; manual copy-paste mode first | Prompts edit only the intended track and always produce valid Strudel | D2, D9 |
| **Later** | Amortised Replicate initialiser and/or clean-data note segmenter (trained on Runpod); Decomposer-style "tidy the code" pass | Measurable gain on the fixed test sets | Runpod budget per run |

## Risks to watch
- **Replicate fidelity** with compact code (the main risk; M1 decides).
- **Engine parity:** search renders must match playback; keep the `ended` fix and
  seeding, and re-check after every Strudel upgrade.
- **Memory in long search sessions:** pages leak ~2 MB per render; recycle them.
- **Patents** on beatbox classification and transcription (D12).
- **Strudel upstream changes** (Codeberg HEAD moves fast; npm releases lag HEAD). Pin a
  commit and upgrade deliberately.
- **Community reception:** present Auralize as a transcription and sound-design aid that
  writes ordinary Strudel; don't push LLM-written code upstream.
