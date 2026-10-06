#!/usr/bin/env bash
# On a GPU pod (as root): data -> training -> ONNX. Logs in /root/ns/*.log; DONE marker at the end.
set -x
cd /root/ns
pip install -q librosa soundfile onnx onnxscript 2>&1 | tail -2
mkdir -p data out n20em
# 1. synthetic hums / sung lines (licence-clean, exact labels), in the background
python prep.py synth data ${NSYNTH:-30000} --per 500 --workers ${WORKERS:-6} > synth.log 2>&1 &
SYN=$!
# 2. N20EMv2 isolated vocals (CC BY-SA 4.0): 4 zips at a time (Zenodo throttles each connection), keep only vocals.wav
seq 1 10 | xargs -P 4 -I{} sh -c 'curl -sL -o z{}.zip "https://zenodo.org/api/records/10814703/files/data_sub{}.zip/content" && unzip -q -o z{}.zip "*/vocals.wav" -d n20em && rm -f z{}.zip && echo "n20em zip {} done"'
python prep.py n20em data n20em annotations.json > n20em.log 2>&1
wait $SYN; tail -2 synth.log; ls data | wc -l; du -sh data
# 3. train
python train.py --data data --out out --steps ${STEPS:-30000} --batch 64 --frames 400 --eval_every 1000 > train.log 2>&1
tail -5 train.log
touch DONE
