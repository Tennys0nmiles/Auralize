#!/bin/bash
P=/tmp/claude-1000/-home-xesun/d2758244-e0ff-456e-ba41-7a66612c89cc/scratchpad/research
for i in $(seq 1 90); do
  [ -f $P/02-final.lock ] && { echo "autosave stopped by lock"; exit 0; }
  python3 $P/assemble_wip.py 2>>$P/autosave.err
  sleep 120
done
echo "autosave finished"
