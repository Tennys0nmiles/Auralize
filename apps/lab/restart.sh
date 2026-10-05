#!/usr/bin/env bash
# Restart the Lab server (kills only python processes running server.py; never matches the calling shell).
for p in $(ps -eo pid=,comm=,args= | awk '$2 ~ /^python/ && /apps\/lab\/server\.py|[^/]server\.py 877/ {print $1}'); do kill "$p"; done
sleep 1
cd "$(dirname "$0")" && nohup /mnt/data/Auralize/venv/bin/python server.py "${1:-8770}" > /mnt/data/Auralize/lab/server.log 2>&1 &
sleep 6; tail -1 /mnt/data/Auralize/lab/server.log
