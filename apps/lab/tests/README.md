# Lab / Studio tests

End-to-end checks written while building the Studio. Run them against a **scratch Lab**, never the owner's Lab on
:8770 (it holds the owner's data, and the owner may be using it). Commands below run from the repo root and need the
data folder `data/` (the venv, the renderer, Node and the browsers; on the owner's laptop a link to the USB SSD
`/mnt/data/Auralize`, on a new machine made by `setup/setup.sh`, see `SETUP.md`). In a `git worktree`, link it first:
`ln -s <main checkout>/data data`.

## A scratch Lab on :8779

From a checkout of the code you want to test (the main checkout, or a `git worktree` if the owner's Lab is running,
because the Lab serves its HTML from disk):

```bash
L=/tmp/auralize-scratch; mkdir -p $L/takes $L/renders $L/trash $L/profiles $L/targets
cd apps/lab && AURALIZE_LAB=$L AURALIZE_BASELINE= LAB_PAGES=1 USE_SOME=0 MEM=2G setsid nohup ../../scripts/capped.sh \
  ../../data/venv/bin/python server.py 8779 > $L/server.log 2>&1 &
```

It is ready when `$L/server.log` says "Auralize Lab on". Stop it by its exact PID
(`ps -eo pid,args | grep "[s]erver.py 8779"`, then `kill <pid>`), never with `pkill -f`.
`AURALIZE_BASELINE=` turns off the instrument-matching baseline shipped in `setup/assets` so the tests below see only
what they set up themselves; `setup_check.py` is the one that wants it on.

## The tests

| File | What it checks | Run |
|---|---|---|
| `setup_check.py` | a new install works: instruments, a Perform line and beat, the shipped baseline, a render. Run on a scratch Lab started **without** `AURALIZE_BASELINE=` | `data/venv/bin/python apps/lab/tests/setup_check.py $L` |
| `studio_e2e.py` | picks teach only once settled, latest choice wins, Other instrument, favorites un-teach, Audio layers (clip, render, greyed words, song, MIDI). 21 checks | `data/venv/bin/python apps/lab/tests/studio_e2e.py $L` |
| `calib_baseline_e2e.py` | the owner's Calibrate imitations as a guest's baseline; own picks override; the owner's files untouched. 15 checks | `data/venv/bin/python apps/lab/tests/calib_baseline_e2e.py $L` |
| `ui_mock.mjs` | the Studio page against simulated endpoints (no server): picker, search, drag edits, beat painting, the mic test button, Audio layer, greyed words. 27 checks | see its header |
| `ui_fakemic.mjs` | the real Studio on the scratch Lab with a fake microphone (`fakemic/line.wav`) | see its header |

`studio_e2e.py` and `calib_baseline_e2e.py` reset the scratch Lab's guest profile; run `studio_e2e.py` on a Lab with
no `calib/` folder (`calib_baseline_e2e.py` leaves one behind: `rm -rf $L/calib`).

Audio takes write their sample to the renderer's shared folder `data/ext/render-poc/samples/rec/`.
`studio_e2e.py` deletes its own. After `ui_fakemic.mjs`, delete the test's `rec` file by hand (the owner's own Audio
takes are in the same folder, so check the take id first).

Benchmarks (`apps/lab/bench_*.py`) measure quality rather than pass/fail. Each says how to run it in its header, and
their results are in `apps/lab/bench_results/`. They read the owner's recordings and calibration audio, which only
exist on the owner's SSD (not in `setup/assets`).
