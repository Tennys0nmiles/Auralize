#!/usr/bin/env bash
# One-time setup of the SOME singing-transcription model used as transcriber B in the Lab's Melody tab.
# Code: github.com/openvpi/SOME (MIT). Checkpoint: release v1.0.0-baseline (435 MB). Training-data licences of the
# checkpoint are not verified -> personal/evaluation use only until checked.
set -e
R=/mnt/data/Auralize/models/some; V=/mnt/data/Auralize/venv-some
export PIP_CACHE_DIR=/mnt/data/Auralize/ext/pipcache TMPDIR=/mnt/data/Auralize/ext/tmp
mkdir -p $R && cd $R
[ -d repo ] || git clone -q https://github.com/openvpi/SOME.git repo
[ -f ckpt/0119_continuous256_5spk/config.yaml ] || { curl -s -L -o 0119.zip https://github.com/openvpi/SOME/releases/download/v1.0.0-baseline/0119_continuous128_5spk.zip && unzip -q -o 0119.zip -d ckpt; }
[ -x $V/bin/python ] || python3 -m venv $V
$V/bin/pip install -q torch torchaudio --index-url https://download.pytorch.org/whl/cpu
$V/bin/pip install -q "librosa<0.10" einops pyyaml mido click h5py matplotlib praat-parselmouth lightning soundfile scipy numpy
echo '{"wav": "/dev/null"}' | timeout 120 $V/bin/python /mnt/data/Auralize/ext/render-poc/some_worker.py | head -1
