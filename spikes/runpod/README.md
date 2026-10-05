# Runpod CPU pod for Replicate experiments

`pack.sh` (laptop) builds `auralize-pod.tgz`: the built Strudel bundle (`render-poc/dist`), the renderer and
search scripts (`score-server.mjs`, `fastfit.py`, `synthtpl.py`, `step_a.py`, `step_b.py`, …) and the target WAVs.
`setup_pod.sh` (pod, as root) installs Node 22, Playwright 1.63 with headless Chromium and its system libraries,
and a Python venv (numpy, scipy, librosa, soundfile), then runs a one-candidate smoke test.

**Creating the pod.** runpodctl's `pod create` can't choose the CPU size, so use the v2 REST API (the same call the
Runpod plugin makes). The API key is the plugin's OAuth token (an `rpa_` key) in `~/.claude-amiles/.credentials.json`:
```sh
export RUNPOD_API_KEY=$(python3 -c "import json;d=json.load(open('$HOME/.claude-amiles/.credentials.json'))['mcpOAuth'];print(next(iter(d.values()))['accessToken'])")
curl -s -X POST -H "Authorization: Bearer $RUNPOD_API_KEY" -H "Content-Type: application/json" https://api.runpod.io/v2/pods \
  -d '{"name":"auralize-replicate","image":"runpod/base:1.0.2-ubuntu2404","cpu":{"id":"cpu3c","vcpuCount":32},"disk":20,"ports":["22/tcp"],"startSsh":true}'
curl -s -H "Authorization: Bearer $RUNPOD_API_KEY" https://api.runpod.io/v2/pods/<id>     # ssh.direct appears after ~30 s
curl -s -X DELETE -H "Authorization: Bearer $RUNPOD_API_KEY" https://api.runpod.io/v2/pods/<id>
```
The account's SSH key `~/.ssh/runpod_claude` is injected automatically. Setup takes ~45 s. 24 pages saturate the 32 vCPUs.

```sh
bash spikes/runpod/pack.sh                       # -> /mnt/data/Auralize/pod/auralize-pod.tgz
scp -P <port> -i ~/.ssh/runpod_claude /mnt/data/Auralize/pod/auralize-pod.tgz root@<ip>:/root/
ssh -p <port> -i ~/.ssh/runpod_claude root@<ip> 'tar xzf auralize-pod.tgz && bash auralize/setup_pod.sh'
ssh ... 'cd auralize/render-poc && . /etc/profile.d/auralize.sh && SRC=../targets OUT=../out K=24 NICE=0 /opt/venv/bin/python step_b.py'
scp -r -P <port> -i ~/.ssh/runpod_claude root@<ip>:/root/auralize/out /mnt/data/Auralize/renders/step_b_pod
```

`fastfit.ScoreServer` finds Node and the browsers through `AURALIZE_EXT` (`/opt` on the pod: `/opt/pw-browsers`; Node is on PATH).
Delete the pod as soon as the results are copied back.
