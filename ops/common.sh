#!/usr/bin/env bash
# Shared paths and helpers for box production runtime.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUN_DIR="${ROOT}/run"
LOG_DIR="${ROOT}/logs"
OPS_DIR="${ROOT}/ops"
FRONTEND_DIR="${ROOT}/zhihu/zhihu-frontend"
BACKEND_DIR="${ROOT}/zhihu/zhihu-backend"
MARKET_DIR="${ROOT}/zhihu/market-data"
FRP_DIR="/workspace/frp"
FRPC_BIN="/workspace/tools_bin/frpc"
MYSQL_BIN="/workspace/mysqlenv/bin/mysqld"
MYSQL_DATADIR="/workspace/mysqlenv/data"
MYSQL_SOCKET="/workspace/mysqlenv/run/mysql.sock"
MYSQL_PIDFILE="/workspace/mysqlenv/run/mysqld.pid"
MYSQL_TMPDIR="/workspace/mysqlenv/tmp"

export GUARDIAN_WEB_PORT="${GUARDIAN_WEB_PORT:-13100}"
export GUARDIAN_API_PORT="${GUARDIAN_API_PORT:-18000}"
export MARKET_API_PORT="${MARKET_API_PORT:-18100}"
export GUARDIAN_API_INTERNAL_URL="${GUARDIAN_API_INTERNAL_URL:-http://127.0.0.1:${GUARDIAN_API_PORT}}"
export MARKET_API_URL="${MARKET_API_URL:-http://127.0.0.1:${MARKET_API_PORT}}"

mkdir -p "$RUN_DIR" "$LOG_DIR" /workspace/mysqlenv/run /workspace/mysqlenv/tmp

port_listening() {
  local port="$1"
  if command -v ss >/dev/null 2>&1; then
    ss -tln | awk '{print $4}' | grep -E "[:.]${port}$" >/dev/null 2>&1
  else
    python3 - "$port" <<'PY'
import socket, sys
port=int(sys.argv[1])
s=socket.socket()
s.settimeout(0.3)
try:
    s.connect(("127.0.0.1", port))
except OSError:
    sys.exit(1)
finally:
    s.close()
PY
  fi
}

wait_port() {
  local port="$1" name="$2" seconds="${3:-60}"
  local i=0
  while (( i < seconds )); do
    if port_listening "$port"; then
      echo "[ok] ${name} listening on ${port}"
      return 0
    fi
    sleep 1
    i=$((i+1))
  done
  echo "[fail] ${name} did not open port ${port} within ${seconds}s" >&2
  return 1
}

pidfile_alive() {
  local pf="$1"
  [[ -f "$pf" ]] || return 1
  local pid
  pid="$(cat "$pf" 2>/dev/null || true)"
  [[ -n "${pid:-}" ]] || return 1
  kill -0 "$pid" 2>/dev/null
}
