#!/usr/bin/env bash
# Set up Auralize on a new machine (SETUP.md). Safe to re-run: finished steps are skipped, so after a failure fix the
# cause and run it again. Not for the owner's laptop, whose data folder is the USB SSD.
#   bash setup/setup.sh [--data DIR] [--no-some] [--no-check]
#   --data DIR   keep the data (about 5 GB) in DIR and link <repo>/data to it (default: <repo>/data itself)
#   --no-some    skip the singing model (about 1.5 GB): notes then come from the older onset-first method
#   --no-check   skip the last step (a scratch Lab on :8779 running apps/lab/tests/setup_check.py, a few minutes)
set -euo pipefail
REPO=$(cd "$(dirname "$0")/.." && pwd); cd "$REPO"
DATA=""; SOME=1; CHECK=1
while [ $# -gt 0 ]; do
  case "$1" in --data) DATA="$2"; shift 2;; --no-some) SOME=0; shift;; --no-check) CHECK=0; shift;;
               *) echo "setup.sh: unknown option $1" >&2; exit 2;; esac
done
NODE_VERSION=v22.23.3; PY=${PYTHON:-python3}
UZU_COMMIT=2f3e05c70ab4d73ad053a1467adec89bd27377a0                     # github.com/tidalcycles/uzu-drumkit
SF_URL=https://felixroos.github.io/webaudiofontdata/sound                 # Strudel's General MIDI soundfonts
step() { printf '\n== %s\n' "$*"; }
sha256() { if command -v sha256sum >/dev/null; then sha256sum "$@"; else shasum -a 256 "$@"; fi; }
for t in git curl tar xz unzip "$PY"; do command -v "$t" >/dev/null || { echo "setup.sh: needs $t" >&2; exit 1; }; done
"$PY" -c 'import sys; sys.exit(0 if sys.version_info[:2] == (3, 12) else 1)' ||
  echo "setup.sh: WARNING: $("$PY" -V) found; the packages are pinned for Python 3.12 (PYTHON=python3.12 bash setup/setup.sh)"

step "1/7 the data folder"
if [ -n "$DATA" ]; then
  mkdir -p "$DATA"; D=$(cd "$DATA" && pwd -P)
  if [ -L data ]; then [ "$(cd data && pwd -P)" = "$D" ] || { echo "setup.sh: data already links elsewhere" >&2; exit 1; }
  elif [ -e data ]; then echo "setup.sh: <repo>/data already exists as a folder; leave out --data" >&2; exit 1
  else ln -s "$D" data; fi
fi
mkdir -p data; H=$(cd data && pwd -P); export AURALIZE_HOME=$H
mkdir -p "$H"/{lab,ext,models,units,soundfonts,samples/rec,recordings,baseline}
echo "$H"

step "2/7 unpack setup/assets.tar.xz (note model, preset fingerprints, voice profile, baseline, built renderer)"
tar -C "$H" -xJf setup/assets.tar.xz --exclude=./render-poc
mkdir -p spikes/render-poc/dist && tar -C spikes/render-poc --strip-components=2 -xJf setup/assets.tar.xz ./render-poc/dist
# the renderer is the repo's spikes/render-poc, linked into the data folder (a git pull updates both)
[ -e "$H/ext/render-poc" ] || ln -s "$REPO/spikes/render-poc" "$H/ext/render-poc"
[ -e spikes/render-poc/samples ] || ln -s "$H/samples" spikes/render-poc/samples
[ -e spikes/render-poc/soundfonts ] || ln -s "$H/soundfonts" spikes/render-poc/soundfonts

step "3/7 instrument sounds (122 soundfont files, ~29 MB) and the drum kit"
while read -r sum f; do
  [ -f "$H/soundfonts/$f" ] && [ "$(sha256 "$H/soundfonts/$f" | cut -d' ' -f1)" = "$sum" ] && continue
  curl -fsSL --retry 3 -o "$H/soundfonts/$f" "$SF_URL/$f"
done < setup/soundfonts.sha256
(cd "$H/soundfonts" && sha256 -c --quiet "$REPO/setup/soundfonts.sha256") || { echo "setup.sh: soundfont checksums differ" >&2; exit 1; }
U=$H/samples/uzu-drumkit
if [ ! -d "$U/bd" ]; then
  rm -rf "$U.tmp"; git clone -q https://github.com/tidalcycles/uzu-drumkit "$U.tmp"
  git -C "$U.tmp" checkout -q "$UZU_COMMIT"; rm -rf "$U.tmp/.git"; cp -R "$U.tmp/." "$U/"; rm -rf "$U.tmp"
fi

step "4/7 Node $NODE_VERSION, the renderer's packages, headless Chromium"
case "$(uname -s)-$(uname -m)" in
  Linux-x86_64) NP=linux-x64;; Linux-aarch64) NP=linux-arm64;; Darwin-arm64) NP=darwin-arm64;; Darwin-x86_64) NP=darwin-x64;;
  *) echo "setup.sh: no Node build for $(uname -sm)" >&2; exit 1;;
esac
if [ ! -x "$H/ext/node22/bin/node" ]; then
  curl -fsSL --retry 3 "https://nodejs.org/dist/$NODE_VERSION/node-$NODE_VERSION-$NP.tar.xz" | tar -xJ -C "$H/ext"
  mv "$H/ext/node-$NODE_VERSION-$NP" "$H/ext/node22"
fi
export PATH="$H/ext/node22/bin:$PATH" PLAYWRIGHT_BROWSERS_PATH="$H/ext/pw-browsers" npm_config_cache="$H/ext/.npm-cache"
(cd spikes/render-poc && { [ -d node_modules/playwright ] || npm ci --no-audit --no-fund --loglevel=error; } \
  && npx playwright install chromium-headless-shell)

step "5/7 Python packages (data/venv)"
[ -x "$H/venv/bin/python" ] || "$PY" -m venv "$H/venv"
export PIP_CACHE_DIR="$H/ext/pipcache"
"$H/venv/bin/pip" install -q --upgrade pip
if [ "$(uname -s)" = Linux ]; then   # the CPU build (the default Linux build pulls several GB of CUDA libraries)
  "$H/venv/bin/pip" install -q torch==2.14.1 torchaudio==2.11.0 --index-url https://download.pytorch.org/whl/cpu
else
  "$H/venv/bin/pip" install -q torch==2.14.1 torchaudio==2.11.0
fi
"$H/venv/bin/pip" install -q -r setup/requirements.txt

step "6/7 the singing model (SOME)"
if [ "$SOME" = 1 ]; then bash apps/lab/setup_some.sh; else echo "skipped (--no-some)"; fi

step "7/7 check: a scratch Lab on :8779 running apps/lab/tests/setup_check.py"
if [ "$CHECK" = 1 ]; then
  L=$(mktemp -d); mkdir -p "$L"/{takes,renders,trash,profiles,targets}
  (cd apps/lab && AURALIZE_LAB=$L LAB_PAGES=1 USE_SOME=$SOME MEM=3G setsid nohup ../../scripts/capped.sh \
     "$H/venv/bin/python" server.py 8779 > "$L/server.log" 2>&1 &)
  for i in $(seq 1 120); do grep -q "Auralize Lab on" "$L/server.log" 2>/dev/null && break; sleep 1; done
  grep -q "Auralize Lab on" "$L/server.log" || { echo "setup.sh: the scratch Lab did not start:" >&2; tail -20 "$L/server.log" >&2; exit 1; }
  set +e; "$H/venv/bin/python" apps/lab/tests/setup_check.py "$L"; rc=$?; set -e
  for p in $(ps -eo pid=,args= | awk '$NF == "8779" && $(NF-1) ~ /server\.py$/ {print $1}'); do kill "$p"; done
  [ $rc = 0 ] || { echo "setup.sh: the check failed (scratch Lab log: $L/server.log)" >&2; exit 1; }
  rm -rf "$L"
else
  echo "skipped (--no-check)"
fi
printf '\nDone. Start the Lab: bash apps/lab/restart.sh   then open http://127.0.0.1:8770 (Studio: /studio)\n'
