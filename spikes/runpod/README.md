# Runpod CPU pod for Replicate experiments

`pack.sh` (laptop) builds `auralize-pod.tgz`: the built Strudel bundle (`render-poc/dist`), the renderer and
search scripts (`score-server.mjs`, `fastfit.py`, `synthtpl.py`, `step_a.py`, `step_b.py`, …) and the target WAVs.
`setup_pod.sh` (pod, as root) installs Node 22, Playwright 1.63 with headless Chromium and its system libraries,
and a Python venv (numpy, scipy, librosa, soundfile), then runs a one-candidate smoke test.

```sh
bash spikes/runpod/pack.sh                       # -> /mnt/data/Auralize/pod/auralize-pod.tgz
scp -P <port> -i ~/.ssh/runpod_claude /mnt/data/Auralize/pod/auralize-pod.tgz root@<ip>:/root/
ssh -p <port> -i ~/.ssh/runpod_claude root@<ip> 'tar xzf auralize-pod.tgz && bash auralize/setup_pod.sh'
ssh ... 'cd auralize/render-poc && . /etc/profile.d/auralize.sh && SRC=../targets OUT=../out K=24 NICE=0 /opt/venv/bin/python step_b.py'
scp -r -P <port> -i ~/.ssh/runpod_claude root@<ip>:/root/auralize/out /mnt/data/Auralize/renders/step_b_pod
```

`fastfit.ScoreServer` finds Node and the browsers through `AURALIZE_EXT` (`/opt` on the pod: `/opt/pw-browsers`; Node is on PATH).
Delete the pod as soon as the results are copied back.
