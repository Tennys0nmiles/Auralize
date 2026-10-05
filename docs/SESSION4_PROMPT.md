Continue Auralize (~/projects/Auralize). Session 3 paused for the night on 2026-10-05.

Read these first:
1. `docs/HANDOFF.md`, section "Session 3 status": what's done, the ordered next steps, the owner's preferences, where things are.
2. `docs/DECISIONS.md`: L8 (Replicate = the imitated synth), L15 (text hints), and the new **L16 (per-user voice calibration)**.
3. `docs/research/04-sound-matching.md` §5.7–5.10: Step A/B, the listening rounds, the 3-option design.

Then:
- If the owner pastes **word-library picks** or **3-option picks**, save them to the repo first (`spikes/descriptors/picks_v1.json` or `spikes/render-poc/results/`).
- Continue the "Next" list in HANDOFF: calibration profile → person-relative features → long-take (1–8 bar) pipeline → option diversity → run on the owner's 7 labelled imitations (`/mnt/data/Auralize/recordings/owner-20261005-0608/`) → pick page.
- Pause for the owner to listen after each significant step.
- The recorder is `python3 spikes/recorder/server.py`, at http://127.0.0.1:8765. Start it if the owner wants to record more.

Rules:
- **Runpod:** allowed for heavy runs (cpu3c 32 vCPU ≈ $0.96/h). Announce plainly first (purpose, hardware, time, cost), never top up, and delete the pod after copying the results. Recipe: `spikes/runpod/README.md`.
- **GitHub:** push as Tennys0nmiles over HTTPS.
- **Tokens:** the owner watches use. Use targeted reads, no subagents unless asked, commit as you go.
