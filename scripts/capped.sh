#!/usr/bin/env bash
# Run a heavy Auralize job inside a hard memory cap, so it can never take the desktop session down (it happened twice
# on 2026-10-05/06: several render jobs + the Lab + SOME workers filled the 16 GB machine and crashed the terminal).
#   MEM=3G scripts/capped.sh <command...>
# Refuses to start unless free memory covers the cap plus a 1.5 GB margin. Exceeding the cap kills only this job.
set -e
MEM="${MEM:-3G}"
if ! command -v systemd-run >/dev/null || [ ! -r /proc/meminfo ]; then   # not Linux with systemd (e.g. macOS)
  echo "capped.sh: no systemd-run here: running WITHOUT a memory cap" >&2; exec "$@"
fi
need_mb=$(( $(numfmt --from=iec "$MEM") / 1048576 + 1536 ))
avail_mb=$(awk '/MemAvailable/ {print int($2 / 1024)}' /proc/meminfo)
if [ "$avail_mb" -lt "$need_mb" ]; then
  echo "capped.sh: refusing to start: ${avail_mb} MB available, need ${need_mb} MB (cap ${MEM} + 1.5 GB margin)." >&2
  exit 75
fi
exec systemd-run --user --scope --quiet -p MemoryMax="$MEM" -p MemorySwapMax=0 "$@"
