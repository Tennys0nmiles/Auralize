#!/usr/bin/env bash
# Owner's laptop only: pack what a new machine needs and cannot download into setup/assets.tar.xz (about 4 MB).
# Re-run and commit after retraining the note model, re-caching the presets (units.py cache), new Calibrate recordings
# (the shipped baseline) or rebuilding the renderer (node build.mjs). Same inputs give the same file, so an unchanged
# re-run leaves git clean.
#   bash setup/make_assets.sh
set -euo pipefail
cd "$(dirname "$0")"
H="${AURALIZE_HOME:-$(cd ../data && pwd -P)}"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir -p "$T"/{models/noteseg,units,soundfonts,samples/uzu-drumkit,recordings/owner-20261005-0608,baseline/calib,render-poc}
cp "$H"/models/noteseg/{noteseg.onnx,README.md} "$T/models/noteseg/"                 # Auralize's own note model (D16)
cp "$H"/units/{presets.json,preset_emb.npz} "$T/units/"                              # the presets' sound fingerprints
cp "$H"/soundfonts/{gm_clean.json,fonts.txt} "$T/soundfonts/"                        # the 122 GM presets (sounds: downloaded)
cp "$H/ext/render-poc/samples/uzu-drumkit/strudel.local.json" "$T/samples/uzu-drumkit/"  # the drum kit's local map
cp "$H/recordings/owner-20261005-0608/profile.json" "$T/recordings/owner-20261005-0608/"  # the default voice profile
cp -R "$H/ext/render-poc/dist" "$T/render-poc/dist"                                  # the built renderer (Strudel bundle)
# the instrument-matching baseline: the owner's Calibrate imitations as numbers (no audio), their picks left out
"$H/venv/bin/python" - "$H/lab/calib" "$T/baseline/calib" <<'EOF'
import json, os, sys
src, dst = sys.argv[1:]
for f in sorted(os.listdir(src)):
    if not f.endswith('.json'): continue
    c = json.load(open(f'{src}/{f}'))
    us = [u for u in c.get('units') or [] if u and not u.get('from_pick')]
    if us: json.dump(dict(c, units=us), open(f'{dst}/{f}', 'w'), sort_keys=True)
EOF
(cd "$H/soundfonts" && sha256sum ./*_sf2_file.js | sed 's#  \./#  #') > soundfonts.sha256
tar -C "$T" --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner -cf - . | xz -9e -T1 > assets.tar.xz
echo "setup/assets.tar.xz: $(du -h assets.tar.xz | cut -f1), $(ls "$T/baseline/calib" | wc -l) calibrated instruments"
