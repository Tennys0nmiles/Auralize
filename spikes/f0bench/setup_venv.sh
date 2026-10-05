#!/usr/bin/env bash
set -x
export PIP_CACHE_DIR=/mnt/data/Auralize/ext/pipcache
export TMPDIR=/mnt/data/Auralize/ext/tmp
V=/mnt/data/Auralize/ext/venv-f0
python3 -m venv $V
$V/bin/pip install -q --upgrade pip wheel setuptools
$V/bin/pip install -q torch torchaudio --index-url https://download.pytorch.org/whl/cpu
$V/bin/pip install -q numpy scipy soundfile soxr librosa mir_eval onnxruntime
for p in torchcrepe pesto-pitch swift-f0 torchfcpe penn pyworld praat-parselmouth pysptk; do
  $V/bin/pip install -q $p || { echo "RETRY $p"; $V/bin/pip install -q $p || echo "FAILED $p"; }
done
$V/bin/pip install -q --no-deps basic-pitch || echo "FAILED basic-pitch"
$V/bin/pip install -q pretty_midi resampy || true
$V/bin/pip list 2>/dev/null | grep -i -E 'torch|librosa|mir|onnx|crepe|pesto|swift|fcpe|penn|world|parselmouth|sptk|basic|numpy'
echo SETUP_DONE
