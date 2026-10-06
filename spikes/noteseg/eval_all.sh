#!/usr/bin/env bash
# D16 evaluation, SOME vs the trained note model, same clips and protocol (run inside a memory cap):
#   MEM=4G scripts/capped.sh bash spikes/noteseg/eval_all.sh MODEL.onnx OUTDIR
# 1. thresholds on the HumTrans tuning set (test_subset), 2. held-out set with the best pair and with SOME,
# 3. Molina sung melodies, 4. the owner's sing-backs. Results: OUTDIR/*.log
set -e
M=$1; O=$2; mkdir -p "$O"
PY=/mnt/data/Auralize/venv/bin/python; HERE=$(cd "$(dirname "$0")" && pwd); NB=$HERE/../notes-bench
export PROCS=${PROCS:-3}
SOME=/mnt/data/Auralize/ext/notes-bench/some_cache
echo "== SOME, tuning set"; SEG_JSON=$SOME/some_humtrans.json BENCH_SET=test_subset $PY $NB/bench_grid.py some_d16cmp | tee "$O/some_tuning.log"
echo "== model, tuning set (threshold sweep)"; $PY $HERE/sweep.py "$M" "$O" test_subset | tee "$O/sweep_tuning.log"
best=$($PY - "$O/sweep_tuning.log" <<'PY'
import sys, re, ast
best = None
for l in open(sys.argv[1]):
    m = re.match(r'on ([\d.]+) act ([\d.]+): (\{.*\})', l)
    if m:
        d = ast.literal_eval(m.group(3).replace('nan', 'None'))
        if d.get('stepP_F') is not None and (best is None or d['stepP_F'] > best[0]): best = (d['stepP_F'], m.group(1), m.group(2))
print(f'{best[1]},{best[2]}')
PY
)
echo "best thresholds (onset,activity): $best" | tee "$O/best.txt"
echo "== SOME, held-out"; SEG_JSON=$SOME/some_heldout.json BENCH_SET=heldout $PY $NB/bench_grid.py some_d16cmp | tee "$O/some_heldout.log"
echo "== model, held-out"; $PY $HERE/sweep.py "$M" "$O" heldout "$best" | tee "$O/nn_heldout.log"
echo "== onset-first (no model), held-out"; BENCH_SET=heldout $PY $NB/bench_grid.py onsetfirst_d16cmp | tee "$O/onset_heldout.log"
echo "== Molina"
NSON=${best%,*} NSACT=${best#*,}
NOTESEG_ON=$NSON NOTESEG_ACT=$NSACT $PY $HERE/make_segjson.py "$O/nn_molina.json" molina "$M"
SEG_JSON=$SOME/some_molina.json $PY $NB/eval_molina.py some_d16cmp | tee "$O/some_molina.log"
SEG_JSON=$O/nn_molina.json $PY $NB/eval_molina.py nn_d16 | tee "$O/nn_molina.log"
echo "== owner's sing-backs"; NOTESEG_ON=$NSON NOTESEG_ACT=$NSACT $PY $HERE/eval_owner.py "$M" | tee "$O/owner.log"
