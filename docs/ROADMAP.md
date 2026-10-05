# Roadmap

Milestones are ordered so that each one is usable on its own and none needs AI or money
until M4.

| Milestone | Builds | Exit criteria | Needs decided |
|---|---|---|---|
| **M0 Decide** | — | D1 and D5 made; language draft reviewed | D1, D5 |
| **M1 Language** | `lang` parser + evaluator + diagnostics; `core` helpers | golden tests pass; every event has correct spans; same seed → same events | D5 |
| **M2 Sound** | one `engine` backend; transport; hot-swap per track | a 4-track demo plays in sync; editing one track swaps at the next bar without a glitch | D3, D4 |
| **M3 Studio** | track list, timeline/piano-roll from the Score, code panel, mute/solo, click-a-note ↔ code highlight, undo/redo of ops | a person can write and edit a song by hand, with no AI | D10, (D1 for the shell) |
| **M4 AI** | `Composer` + repair loop; **manual** adapter; one BYOK adapter; diff review; eval set (~30 cases) | ≥ 90% of eval prompts compile first or after repair, and edit only the intended track | D2, D7 |
| **M5 Mic** | drums: onsets → classify (+ calibration) → quantize → `s("…")`; then humming → `note("…")`; then noises → `VocalSketch` → AI picks a sound | beatboxing 2 bars at 90 BPM lands on the right 16th-steps ≥ 90% of the time on test recordings | D9 for talking |
| **M6 Song & ship** | arrangement/sections UI; export WAV, MIDI, Sonic Pi `.rb`; packaging (static deploy or installers) | a finished 1-minute song can be exported and opened in another DAW | D1, D6, D8 |

## Risks to watch

- **Language scope creep.** Keep v0 small; every feature must survive the "AI can use it
  correctly" test.
- **Click-to-code with generated patterns.** Mapping is exact for literal tokens; for
  transformed patterns (`.fast`, `<>`), the origin chain must stay readable in the UI.
- **Beatbox accuracy across voices and mics.** Calibration is the main mitigation; collect
  a small test set early.
- **Audio timing in webviews.** Verify scheduling jitter on each target platform during M2.
- **AI cost if a hosted tier is added.** Usage metering and quotas must exist before
  launch, not after.
