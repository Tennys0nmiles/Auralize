#!/usr/bin/env bash
# Restart the Lab server on one port (default 8770). Kills only python processes running "server.py <port>" (never the
# calling shell, never a Lab on another port).
PORT="${1:-8770}"
for p in $(ps -eo pid=,comm=,args= | awk -v port="$PORT" '$2 ~ /^python/ && $NF == port && $(NF-1) ~ /server\.py$/ {print $1}'); do kill "$p"; done
sleep 1
# inside a hard memory cap (LAB_MEM, default 3500M; the Lab peaks ~2.4 GB with the singing model loaded): if the Lab overflows, only the Lab is killed, never the session
cd "$(dirname "$0")" && LAB_PAGES="${LAB_PAGES:-2}" MEM="${LAB_MEM:-3500M}" setsid nohup ../../scripts/capped.sh /mnt/data/Auralize/venv/bin/python server.py "$PORT" > "${AURALIZE_LAB:-/mnt/data/Auralize/lab}/server.log" 2>&1 &
LOG="${AURALIZE_LAB:-/mnt/data/Auralize/lab}/server.log"
for i in $(seq 1 90); do grep -q "Auralize Lab on" "$LOG" 2>/dev/null && break; sleep 1; done
tail -1 "$LOG"
