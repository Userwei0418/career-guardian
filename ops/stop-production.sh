#!/usr/bin/env bash
set -euo pipefail
OPS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "${OPS_DIR}/common.sh"

WITH_MYSQL=0
WITH_FRPC=1
for arg in "$@"; do
  case "$arg" in
    --all) WITH_MYSQL=1; WITH_FRPC=1 ;;
    --with-mysql) WITH_MYSQL=1 ;;
    --no-frpc) WITH_FRPC=0 ;;
  esac
done

stop_one() {
  local name="$1"
  local super_pf="${RUN_DIR}/${name}.supervisor.pid"
  local pf="${RUN_DIR}/${name}.pid"
  if [[ -f "$super_pf" ]]; then
    local spid
    spid="$(cat "$super_pf" 2>/dev/null || true)"
    if [[ -n "${spid:-}" ]] && kill -0 "$spid" 2>/dev/null; then
      echo "[stop] supervisor ${name} pid=${spid}"
      kill "$spid" 2>/dev/null || true
      sleep 1
      kill -9 "$spid" 2>/dev/null || true
    fi
  fi
  if [[ -f "$pf" ]]; then
    local pid
    pid="$(cat "$pf" 2>/dev/null || true)"
    if [[ -n "${pid:-}" ]] && kill -0 "$pid" 2>/dev/null; then
      echo "[stop] ${name} pid=${pid}"
      kill "$pid" 2>/dev/null || true
      sleep 1
      kill -9 "$pid" 2>/dev/null || true
    fi
  fi
  rm -f "$super_pf" "$pf"
}

stop_one frontend
stop_one backend
stop_one market
# Catch duplicates that lost pidfiles
pkill -f "${OPS_DIR}/supervise.sh frontend" 2>/dev/null || true
pkill -f "${OPS_DIR}/supervise.sh backend" 2>/dev/null || true
pkill -f "${OPS_DIR}/supervise.sh market" 2>/dev/null || true
pkill -f "${FRONTEND_DIR}/node_modules/.bin/next start" 2>/dev/null || true
pkill -f "uvicorn app.main:app --host 127.0.0.1 --port ${GUARDIAN_API_PORT}" 2>/dev/null || true
pkill -f "scripts/run_market_api.py" 2>/dev/null || true

if [[ "$WITH_FRPC" -eq 1 ]]; then
  stop_one frpc
  pkill -f "${OPS_DIR}/supervise.sh frpc" 2>/dev/null || true
  pkill -f '/workspace/tools_bin/frpc -c /workspace/frp/frpc.toml' 2>/dev/null || true
fi
if [[ "$WITH_MYSQL" -eq 1 ]]; then
  stop_one mysql
  pkill -f "${OPS_DIR}/supervise.sh mysql" 2>/dev/null || true
fi

echo "[stop] done"
