# Lab / Studio tests

End-to-end checks written while building the Studio. Run them against a **scratch Lab**, never the owner's Lab on
:8770 (it holds the owner's data, and the owner may be using it). The data drive `/mnt/data` must be mounted: the
venv, the renderer, Node and the browsers live there.

## A scratch Lab on :8779

From a checkout of the code you want to test (the main checkout, or a `git worktree` if the owner's Lab is running,
because the Lab serves its HTML from disk):

```bash
L=/tmp/auralize-scratch; mkdir -p $L/takes $L/renders $L/trash $L/profiles $L/targets
cd apps/lab && AURALIZE_LAB=$L LAB_PAGES=1 USE_SOME=0 MEM=2G setsid nohup ../../scripts/capped.sh \
  /mnt/data/Auralize/venv/bin/python server.py 8779 > $L/server.log 2>&1 &
```

It is ready when `$L/server.log` says "Auralize Lab on". Stop it by its exact PID
(`ps -eo pid,args | grep "[s]erver.py 8779"`, then `kill <pid>`), never with `pkill -f`.

## The tests

| File | What it checks | Run |
|---|---|---|
| `studio_e2e.py` | picks teach only once settled, latest choice wins, Other instrument, favorites un-teach, Audio layers (clip, render, greyed words, song, MIDI). 21 checks | `/mnt/data/Auralize/venv/bin/python apps/lab/tests/studio_e2e.py $L` |
| `calib_baseline_e2e.py` | the owner's Calibrate imitations as a guest's baseline; own picks override; the owner's files untouched. 15 checks | `/mnt/data/Auralize/venv/bin/python apps/lab/tests/calib_baseline_e2e.py $L` |
| `ui_mock.mjs` | the Studio page against simulated endpoints (no server): picker, search, drag edits, beat painting, Audio layer, greyed words. 21 checks | see its header |
| `ui_fakemic.mjs` | the real Studio on the scratch Lab with a fake microphone (`fakemic/line.wav`) | see its header |

`studio_e2e.py` and `calib_baseline_e2e.py` reset the scratch Lab's guest profile; run `studio_e2e.py` on a Lab with
no `calib/` folder (`calib_baseline_e2e.py` leaves one behind: `rm -rf $L/calib`).

Audio takes write their sample to the renderer's shared folder `/mnt/data/Auralize/ext/render-poc/samples/rec/`.
`studio_e2e.py` deletes its own. After `ui_fakemic.mjs`, delete the test's `rec` file by hand (the owner's own Audio
takes are in the same folder, so check the take id first).

Benchmarks (`apps/lab/bench_*.py`) measure quality rather than pass/fail. Each says how to run it in its header, and
their results are in `apps/lab/bench_results/`.
