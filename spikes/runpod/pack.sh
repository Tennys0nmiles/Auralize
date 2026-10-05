#!/usr/bin/env bash
# Pack what a CPU pod needs to run the Replicate search (no Strudel clone, no node_modules):
# the built bundle (dist/), the renderer + search scripts, and the target WAVs.
# Usage: bash pack.sh [out.tgz]   (run on the laptop; paths are the SSD layout)
set -euo pipefail
OUT=${1:-/mnt/data/Auralize/pod/auralize-pod.tgz}
RP=/mnt/data/Auralize/ext/render-poc
mkdir -p "$(dirname "$OUT")"
TMP=$(mktemp -d)
mkdir -p "$TMP/auralize/render-poc" "$TMP/auralize/targets"
cp -r "$RP/dist" "$RP"/*.mjs "$RP"/*.py "$TMP/auralize/render-poc/"
cp -r "$RP/src" "$TMP/auralize/render-poc/"
cp /mnt/data/Auralize/renders/cmaes/*_target.wav /mnt/data/Auralize/renders/cmaes/results.json "$TMP/auralize/targets/"
cp "$(dirname "$0")/setup_pod.sh" "$TMP/auralize/"
cat > "$TMP/auralize/render-poc/package.json" <<'J'
{ "name": "auralize-pod", "private": true, "type": "module", "dependencies": { "playwright": "1.63.0" } }
J
tar -C "$TMP" -czf "$OUT" auralize
rm -rf "$TMP"
ls -la "$OUT"
