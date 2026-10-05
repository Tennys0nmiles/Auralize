#!/usr/bin/env bash
# Restart the Lab server on one port (default 8770). Kills only python processes running "server.py <port>" (never the
# calling shell, never a Lab on another port).
PORT="${1:-8770}"
for p in $(ps -eo pid=,comm=,args= | awk -v port="$PORT" '$2 ~ /^python/ && $NF == port && $(NF-1) ~ /server\.py$/ {print $1}'); do kill "$p"; done
sleep 1
cd "$(dirname "$0")" && nohup /mnt/data/Auralize/venv/bin/python server.py "$PORT" > "${AURALIZE_LAB:-/mnt/data/Auralize/lab}/server.log" 2>&1 &
sleep 6; tail -1 "${AURALIZE_LAB:-/mnt/data/Auralize/lab}/server.log"
