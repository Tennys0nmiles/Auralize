#!/usr/bin/env bash
# Continuation of run_pod.sh (the pod image has no unzip, and the first synth run stopped on a bug at 10.5k clips):
# finish the synthetic set with a second seed while the N20EM downloads finish, extract vocals with Python, train.
set -x
cd /root/ns
python prep.py synth data ${NSYNTH2:-19500} --seed 1 --per 500 --workers ${WORKERS:-6} > synth2.log 2>&1 &
SYN=$!
while pgrep -x xargs > /dev/null; do sleep 20; done   # run_pod.sh's downloads (4 at a time)
extract() {
python - "$@" <<'PY'
import glob, os, sys, zipfile
bad = []
for z in sorted(glob.glob('z*.zip')):
    try:
        with zipfile.ZipFile(z) as f:
            names = [n for n in f.namelist() if n.endswith('/vocals.wav')]
            for n in names: f.extract(n, 'n20em')
        print(z, len(names), 'vocals', flush=True); os.remove(z)
    except Exception as e:
        print(z, 'FAILED', e, flush=True); bad.append(z[1:-4])
open('bad_zips.txt', 'w').write(' '.join(bad))
PY
}
extract
for k in $(cat bad_zips.txt); do   # one retry for a broken download
  rm -f z$k.zip; curl -sL --retry 3 -o z$k.zip "https://zenodo.org/api/records/10814703/files/data_sub$k.zip/content"
done
[ -s bad_zips.txt ] && extract
find n20em -name vocals.wav | wc -l
python prep.py n20em data n20em annotations.json > n20em.log 2>&1
tail -3 n20em.log
wait $SYN; tail -2 synth2.log; ls data | wc -l; du -sh data
python train.py --data data --out out --steps ${STEPS:-30000} --batch 64 --frames 400 --eval_every 1000 > train.log 2>&1
tail -5 train.log
touch DONE
