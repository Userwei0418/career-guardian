#!/usr/bin/env bash
# Idempotent boot helper for the box production preview.
set -euo pipefail
OPS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "${OPS_DIR}/common.sh"
LOCK="${RUN_DIR}/ensure-boot.lock"
exec 8>"$LOCK"
flock -n 8 || exit 0
# If frontend build exists and services down, start them.
if [[ ! -f "${FRONTEND_DIR}/.next/BUILD_ID" ]]; then
  exit 0
fi
"${OPS_DIR}/start-production.sh" >>"${LOG_DIR}/ensure-boot.log" 2>&1 || true
if ! pidfile_alive "${RUN_DIR}/watchdog.pid"; then
  nohup "${OPS_DIR}/watchdog.sh" >/dev/null 2>&1 &
  disown || true
fi
