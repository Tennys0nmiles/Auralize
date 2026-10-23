# Setting up Auralize on a new machine

The code is all in this repo. What the Lab also needs is either in `setup/assets.tar.xz` (3.5 MB: things that exist
nowhere else) or downloaded by `setup/setup.sh` from public sources and checked against the owner's copies.
Everything lands in one folder, `data/` in the repo (gitignored).

**On the owner's laptop, don't run setup.** There `data/` is a link to the USB SSD (`ln -s /mnt/data/Auralize data`),
which already holds all of this plus the owner's own recordings and decisions.

## Needs
- **Linux, x86_64 or arm64.** Tested on Ubuntu 24.04 x86_64. On macOS the scripts may work but are untested: there is no
  `systemd-run` (the Lab then runs without its memory cap), and `setsid` and `timeout` must come from Homebrew coreutils.
- **Python 3.12** (`python3 -V`; another version: `PYTHON=python3.12 bash setup/setup.sh`, or install one with
  `uv python install 3.12`), plus `git`, `curl`, `tar`, `xz`, `unzip`.
- **About 5 GB of disk** (3 GB without the singing model; `data/ext/pipcache` and `data/ext/.npm-cache` can be deleted
  afterwards) and **an internet connection** for setup only.
- **Memory:** the Lab runs inside a 4 GB cap and won't start unless 5.5 GB is available (`scripts/capped.sh`). With
  less, use `LAB_MEM=3G bash apps/lab/restart.sh`; a Replicate can then run out.

## Set up
```bash
bash setup/setup.sh            # --data DIR: keep the data on another disk (data/ becomes a link to it)
                               # --no-some: skip the singing model (1.5 GB); --no-check: skip the last check
bash apps/lab/restart.sh       # the Lab: http://127.0.0.1:8770   the Studio: http://127.0.0.1:8770/studio
```
It takes 10–30 minutes depending on download speed (tested 2026-10-23 on a fresh clone: every check passed). It is safe to re-run: finished steps are skipped. The last step
starts a scratch Lab on port 8779, runs `apps/lab/tests/setup_check.py` (instruments, a Perform line, the shipped
baseline, a beat, a Replicate) and stops it. Every check should say PASS.

| Step | What | From | Size |
|---|---|---|---|
| 1 | `data/` (or a link to `--data DIR`) | | |
| 2 | Auralize's note model (D16), the 114 presets' sound fingerprints, a default voice profile, the owner's calibrations as numbers (the baseline, no audio), the built renderer (Strudel bundle, `spikes/render-poc/dist`) | `setup/assets.tar.xz` | 3.5 MB |
| 3 | the instrument sounds (122 General MIDI soundfont files) and the drum kit | felixroos.github.io/webaudiofontdata, github.com/tidalcycles/uzu-drumkit (pinned), checked by sha256 | 34 MB |
| 4 | Node 22, the renderer's packages (`npm ci`), headless Chromium | nodejs.org, npm, Playwright | 570 MB |
| 5 | Python packages, pinned (`setup/requirements.txt`; PyTorch CPU build) | PyPI, download.pytorch.org | 1.8 GB |
| 6 | the singing model SOME, its own venv (`setup/requirements-some.txt`) | github.com/openvpi/SOME (pinned) | 2.1 GB |
| 7 | `setup_check.py` on a scratch Lab | | |

## If something fails
- **Headless Chromium can't start** (missing system libraries, e.g. `libnss3`): install them with
  `cd spikes/render-poc && sudo env PATH=$PWD/../../data/ext/node22/bin:$PATH npx playwright install-deps chromium-headless-shell`,
  then re-run setup.
- **pip can't find a pinned version:** usually the wrong Python version (see Needs).
- **`capped.sh: refusing to start`:** not enough free memory; close programs or lower the cap (`LAB_MEM=3G`).
- **The check fails:** the scratch Lab's log path is printed; the server log names the missing file or module.

## What the data folder holds
| Path in `data/` | What |
|---|---|
| `lab/` | the Lab's own data: takes, renders, feedback, the Ideas tab (`ideas.json`, seeded from `apps/lab/ideas_seed.py`), calibrations, profiles. Empty on a new machine |
| `venv/`, `venv-some/` | Python for the Lab, and for the singing model |
| `ext/node22/`, `ext/pw-browsers/` | Node and headless Chromium for the renderer |
| `ext/render-poc` | a link to the repo's `spikes/render-poc` (the renderer); its `samples/` and `soundfonts/` link back to `data/` |
| `models/noteseg/`, `models/some/` | the note model (D16) and the singing model |
| `units/` | the presets' sound fingerprints (`presets.json`, `preset_emb.npz`) |
| `soundfonts/`, `samples/` | the instrument sounds, the drum kit, and recorded Audio layers (`samples/rec/`) |
| `recordings/owner-20261005-0608/profile.json` | the voice profile the "me" profile starts from (the owner's range and timing); the Studio's Setup re-measures it |
| `baseline/calib/` | the owner's Calibrate imitations: the instrument-matching baseline for every profile (TECHNICAL 8.7) |

`AURALIZE_HOME` overrides where the data folder is (`apps/lab/home.py`).

## Not included
The owner's own takes, recordings, feedback, Ideas decisions and notes, and the research data (datasets, embedding
models, benchmark recordings) stay on the owner's SSD. So `apps/lab/bench_*.py` and the research scripts in `spikes/`
(which still use `/mnt/data/Auralize` paths) don't run elsewhere. A new machine's Ideas tab shows the ideas from
`apps/lab/ideas_seed.py`, without the owner's decisions; `docs/` has the decisions and the history.

## Updating the bundle (owner's laptop)
After retraining the note model, re-caching the presets, new Calibrate recordings or rebuilding the renderer:
`bash setup/make_assets.sh`, then commit `setup/assets.tar.xz` and `setup/soundfonts.sha256`. The same inputs give a
byte-identical file, so a re-run with nothing changed leaves git clean.
