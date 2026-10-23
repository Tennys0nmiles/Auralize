#!/usr/bin/env bash
# One-time setup of the SOME singing-transcription model used as transcriber B in the Lab's Melody tab (and the notes of
# every Line take). setup/setup.sh runs it; on its own: bash apps/lab/setup_some.sh (data folder as in home.py).
# Code: github.com/openvpi/SOME (MIT). Checkpoint: release v1.0.0-baseline (435 MB). Training-data licences of the
# checkpoint are not verified -> personal/evaluation use only until checked.
set -e
REPO=$(cd "$(dirname "$0")/../.." && pwd)
H="${AURALIZE_HOME:-$(cd "$REPO/data" && pwd -P)}"
R=$H/models/some; V=$H/venv-some; PY=${PYTHON:-python3}
export PIP_CACHE_DIR=$H/ext/pipcache TMPDIR=$H/ext/tmp; mkdir -p "$TMPDIR"
mkdir -p "$R" && cd "$R"
[ -d repo ] || { git clone -q https://github.com/openvpi/SOME.git repo && git -C repo checkout -q e523eef70777c1370199363de03eb37d66dce76e; }
[ -f ckpt/0119_continuous256_5spk/config.yaml ] || { curl -fsSL --retry 3 -o 0119.zip https://github.com/openvpi/SOME/releases/download/v1.0.0-baseline/0119_continuous128_5spk.zip && unzip -q -o 0119.zip -d ckpt && rm 0119.zip; }
[ -x "$V/bin/python" ] || "$PY" -m venv "$V"
if [ "$(uname -s)" = Linux ]; then
  "$V/bin/pip" install -q torch==2.14.1 torchaudio==2.11.0 --index-url https://download.pytorch.org/whl/cpu
else
  "$V/bin/pip" install -q torch==2.14.1 torchaudio==2.11.0
fi
"$V/bin/pip" install -q -r "$REPO/setup/requirements-some.txt"
out=$(echo "{\"wav\": \"$REPO/apps/lab/tests/fakemic/line.wav\"}" | timeout 300 "$V/bin/python" "$H/ext/render-poc/some_worker.py" 2>/dev/null | tail -1)
case "$out" in *'"notes"'*) echo "the singing model works: $(echo "$out" | cut -c1-70)...";;
  *) echo "setup_some.sh: the singing model gave no notes: $out" >&2; exit 1;; esac
