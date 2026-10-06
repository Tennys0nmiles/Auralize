#!/usr/bin/env bash
# Restart the Lab server on one port (default 8770). Kills only python processes running "server.py <port>" (never the
# calling shell, never a Lab on another port).
PORT="${1:-8770}"
pids=$(ps -eo pid=,comm=,args= | awk -v port="$PORT" '$2 ~ /^python/ && $NF == port && $(NF-1) ~ /server\.py$/ {print $1}')
for p in $pids; do kill "$p"; done
for i in $(seq 1 20); do alive=0; for p in $pids; do kill -0 "$p" 2>/dev/null && alive=1; done; [ $alive = 0 ] && break; sleep 0.5; done
sleep 2   # let its render pages and the singing-model worker exit, so the memory check sees the freed RAM
# inside a hard memory cap (LAB_MEM, default 4G): if the Lab overflows, only the Lab is killed, never the session.
# Measured 2026-10-06: ~2.1 GB idle with the singing model (1.1 GB) and 4 render pages, peaks 3.75 GB for a few seconds
# at the end of each Replicate (final renders); a 3-3.5 GB cap killed the Lab on a second Replicate.
cd "$(dirname "$0")" && LAB_PAGES="${LAB_PAGES:-3}" MEM="${LAB_MEM:-4G}" setsid nohup ../../scripts/capped.sh /mnt/data/Auralize/venv/bin/python server.py "$PORT" > "${AURALIZE_LAB:-/mnt/data/Auralize/lab}/server.log" 2>&1 &
LOG="${AURALIZE_LAB:-/mnt/data/Auralize/lab}/server.log"
for i in $(seq 1 90); do grep -q "Auralize Lab on" "$LOG" 2>/dev/null && break; sleep 1; done
tail -1 "$LOG"
