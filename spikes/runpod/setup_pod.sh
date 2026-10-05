#!/usr/bin/env bash
# One-time setup on a fresh Ubuntu CPU pod (runs as root). Run from the unpacked auralize/ folder:
#   tar xzf auralize-pod.tgz && cd auralize && bash setup_pod.sh
# Installs Node 22, Playwright 1.63 + headless Chromium (with system deps), and a Python venv.
set -euo pipefail
cd "$(dirname "$0")"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq && apt-get install -y -qq curl xz-utils python3-venv python3-pip libsndfile1 >/dev/null
if ! command -v node >/dev/null || [ "$(node -v | cut -c2-3)" -lt 22 ]; then
  curl -fsSL https://nodejs.org/dist/v22.11.0/node-v22.11.0-linux-x64.tar.xz | tar -xJ -C /opt
  ln -sf /opt/node-v22.11.0-linux-x64/bin/* /usr/local/bin/
fi
export PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers
(cd render-poc && npm install --silent && npx playwright install --with-deps chromium-headless-shell >/dev/null)
python3 -m venv /opt/venv
/opt/venv/bin/pip install -q numpy scipy librosa soundfile
echo "export PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers AURALIZE_EXT=/opt OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1" > /etc/profile.d/auralize.sh
# smoke test: render + score one candidate
cd render-poc && PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers AURALIZE_EXT=/opt /opt/venv/bin/python - <<'PY'
import numpy as np, fastfit as F
S = F.ScoreServer(k=2, sr=24000)
x = np.sin(2 * np.pi * 220 * np.arange(24000) / 24000) * 0.3
S.set_target('t', x)
r = S.score('t', ['note(57).s("sine")'], 1.0, 0.05)
print('smoke test loss', r['results'][0]['loss'])
S.close()
PY
echo "setup done"
