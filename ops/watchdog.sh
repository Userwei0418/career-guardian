#!/usr/bin/env bash
set -euo pipefail
OPS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "${OPS_DIR}/common.sh"
PF="${RUN_DIR}/watchdog.pid"
echo $$ > "$PF"
trap 'rm -f "$PF"' EXIT INT TERM
echo "[watchdog] started at $(date '+%F %T')" >>"${LOG_DIR}/watchdog.log"

while true; do
  # If start-production can fill gaps, call it quietly.
  if ! "${OPS_DIR}/start-production.sh" >>"${LOG_DIR}/watchdog.log" 2>&1; then
    echo "[watchdog] start-production reported failure at $(date '+%F %T')" >>"${LOG_DIR}/watchdog.log"
  fi
  sleep 30
done
