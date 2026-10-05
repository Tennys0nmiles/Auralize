Continue Auralize (~/projects/Auralize). Session 3 part 2 ended on 2026-10-05 while the owner was away.

## Read first
1. `docs/HANDOFF.md`, section **"Session 3, part 2"**: what was built, the benchmark tables and the "Next" list.
2. **The owner's feedback:** `/mnt/data/Auralize/lab/feedback.jsonl`, written by the Auralize Lab.
   - **Melody items:** `verdict` rates transcriber A; `closer` = A / same / B decides whether SOME-based segmentation stays the default.
   - **Replicate items:** `verdict` = the picked option (`opt1`–`opt3`) or `none`, plus tags such as "too noisy / static".
     The condition (with/without profile) is in `/mnt/data/Auralize/lab/takes/<id>.json` → `condition`.
   - Taught drum sounds are in `/mnt/data/Auralize/lab/rhythm_examples.jsonl`.
3. `docs/DECISIONS.md`: L8, L11, L15, L16 and the open D15 (hint LLM: local models too weak), D16 (licence-clean note segmenter), D17 (teach drums at first use).

## Then
- Summarise the feedback for the owner in plain words. Change defaults only where the votes are clear.
- Continue the HANDOFF "Next" list.
- The Lab is the feedback channel:
  - Put new things to review into its queue with `apps/lab/queue_import.py`.
  - Don't make separate HTML pick pages.
  - Test on a scratch Lab (`AURALIZE_LAB=<scratch dir> bash apps/lab/restart.sh 8771`), never the owner's data dir.
- Benchmark melody and rhythm changes on held-out data:
  - `spikes/notes-bench/bench_grid.py` with `BENCH_SET=heldout`;
  - `eval_molina.py`;
  - `spikes/vocal-percussion/rhythm_bench.py`.

## Rules
- **Runpod:** allowed for heavy runs. Announce plainly first (purpose, hardware, time, cost), never top up, and delete the pod after copying the results. Recipe: `spikes/runpod/README.md`.
- **GitHub:** push as Tennys0nmiles over HTTPS; commit straight to main.
- **Tokens:** the owner watches use. Use targeted reads, no subagents unless asked, commit as you go.
- **Never** use an API key the owner hasn't explicitly given for that purpose.
