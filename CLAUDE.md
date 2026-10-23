# Auralize: notes for Claude sessions

Make a noise into the mic → Strudel code. **Replicate** fits a synth sound to the noise; **Perform** plays the voiced
notes / beat on instrument presets. The product prototype is the Studio; the Lab is the owner's test and feedback bench.

## Start here
1. **The data folder `data/`** (gitignored) holds the venv, the Lab's data (`data/lab`), the renderer
   (`data/ext/render-poc`), models, Node 22 (`data/ext/node22`) and the Playwright browsers (`data/ext/pw-browsers`);
   nothing runs without it (`apps/lab/home.py`; `AURALIZE_HOME` overrides). **On the owner's laptop** it is a link to
   the USB SSD, `/mnt/data/Auralize` (`/etc/fstab` entry with `nofail`): if `ls data/` fails, ask the owner to plug the
   drive in, and never run setup there. **On any other machine, if `data/` is missing, follow `SETUP.md`**
   (`bash setup/setup.sh`: unpacks `setup/assets.tar.xz`, downloads the rest, ends with a check).
2. `docs/HANDOFF.md` from the top (newest part first): what was built, measured and left open.
3. The Lab's **Ideas tab** (http://127.0.0.1:8770, data `data/lab/ideas.json`, seeded from
   `apps/lab/ideas_seed.py`): the owner's approve / reject decisions and notes, and the shared to-do list. Read the
   owner's notes before building anything.
4. As needed: `docs/TECHNICAL.md` (how each part works), `docs/INTERFACE.md` (Studio design and the owner's notes),
   `docs/DECISIONS.md`, `apps/lab/tests/README.md`.

## Where things are
- `apps/lab/server.py` (Lab + Studio server), `studio.html` (Studio), `index.html` (Lab), `analysis.py`,
  `instruments.py` (instrument matching, calibration), `adjust.py` (the adjust words), `ideas_seed.py`.
- The owner's Lab: **http://127.0.0.1:8770**, Studio at `/studio`. Start with `bash apps/lab/restart.sh` (runs capped).
- Owner feedback: `data/lab/feedback.jsonl`, `takes/*.json`, `calib/`, `profiles/guest/`.
- Setup for a new machine: `SETUP.md`, `setup/` (`setup.sh`, the asset bundle and `make_assets.sh` to refresh it).
- Tests: `apps/lab/tests/` (README there). Benchmarks: `apps/lab/bench_*.py`, results in `apps/lab/bench_results/`.

## Rules
- **Never stop or restart the owner's Lab on :8770 while they may be using it.** It serves its pages from disk, so
  while it runs, develop in a detached `git worktree` and test on a scratch Lab on :8779 (`apps/lab/tests/README.md`).
  Fast-forward the main checkout only when the Lab is restarted or not running. Front-end changes can be tested
  against simulated endpoints (`apps/lab/tests/ui_mock.mjs`) with no server at all.
- **Never touch the owner's data** (`data/lab`) from tests: scratch Labs use `AURALIZE_LAB=<dir>`.
- **Memory:** a 16 GB laptop. One heavy job at a time, always through `scripts/capped.sh` (`MEM=2G` etc.); it refuses
  to start when memory is short. Uncapped jobs crashed the desktop session twice.
- **Kill by exact PID** (`ps -eo pid,args | grep "[s]erver.py 8779"`); never `pkill -f`, which can match and kill
  the calling shell.
- **Git:** commit straight to main and push after each tested step. GitHub account Tennys0nmiles over HTTPS; use the
  repo's git config (never `-c user.email`).
- **Runpod** is allowed for heavy runs (about $30 of credit): announce purpose, GPU, time and cost first, never top
  up, delete the pod after copying the results (`spikes/runpod/README.md`).
- **Measure changes** on held-out data or the owner's real takes, and keep stock renders / fitted codes identical
  unless the change is meant to alter them (say why).
- **The owner** tests by ear and reports in the Lab; write to them in plain words, with the numbers that matter.
  They watch token use: targeted reads, no subagents unless asked.
