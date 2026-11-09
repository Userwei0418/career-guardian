#!/usr/bin/env bash
set -euo pipefail
OPS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "${OPS_DIR}/common.sh"

free_port() {
  local port="$1"
  local pids
  pids="$(ss -tlnp 2>/dev/null | awk "/:${port} /{print}" | grep -oE 'pid=[0-9]+' | cut -d= -f2 | sort -u || true)"
  for pid in $pids; do
    echo "[free] killing pid ${pid} on port ${port}"
    kill "$pid" 2>/dev/null || true
  done
  sleep 1
  pids="$(ss -tlnp 2>/dev/null | awk "/:${port} /{print}" | grep -oE 'pid=[0-9]+' | cut -d= -f2 | sort -u || true)"
  for pid in $pids; do
    kill -9 "$pid" 2>/dev/null || true
  done
}

start_supervised() {
  local name="$1"
  local cmd="$2"
  local super_pf="${RUN_DIR}/${name}.supervisor.pid"
  if pidfile_alive "$super_pf"; then
    echo "[skip] ${name} supervisor already running (pid $(cat "$super_pf"))"
    return 0
  fi
  rm -f "$super_pf" "${RUN_DIR}/${name}.pid"
  nohup "${OPS_DIR}/supervise.sh" "$name" -- "$cmd" >/dev/null 2>&1 &
  disown || true
  echo "[start] supervised ${name}"
}

echo "[start] ensuring production services..."

# MySQL — never kill an existing healthy mysqld
if port_listening 3307; then
  echo "[skip] mysql already on 3307"
else
  start_supervised mysql "${OPS_DIR}/cmd-mysql.sh"
  wait_port 3307 mysql 90
fi

# frpc
if pidfile_alive "${RUN_DIR}/frpc.supervisor.pid"; then
  echo "[skip] frpc supervisor already running"
elif pgrep -f '/workspace/tools_bin/frpc -c /workspace/frp/frpc.toml' >/dev/null 2>&1; then
  echo "[skip] frpc already running (unsupervised)"
else
  start_supervised frpc "${OPS_DIR}/cmd-frpc.sh"
  sleep 2
fi

# market / backend / frontend: if supervisor missing, free port then start
for spec in "market:${MARKET_API_PORT}:${OPS_DIR}/cmd-market.sh" \
            "backend:${GUARDIAN_API_PORT}:${OPS_DIR}/cmd-backend.sh" \
            "frontend:${GUARDIAN_WEB_PORT}:${OPS_DIR}/cmd-frontend.sh"; do
  IFS=':' read -r name port cmd <<<"$spec"
  if pidfile_alive "${RUN_DIR}/${name}.supervisor.pid"; then
    echo "[skip] ${name} supervisor already running"
    continue
  fi
  if [[ "$name" == "frontend" && ! -f "${FRONTEND_DIR}/.next/BUILD_ID" ]]; then
    echo "[fail] frontend production build missing; run deploy.sh or npm run build first" >&2
    exit 1
  fi
  if port_listening "$port"; then
    echo "[warn] ${name} port ${port} held without supervisor; freeing"
    free_port "$port"
  fi
  start_supervised "$name" "$cmd"
  wait_port "$port" "$name" 60
done

echo "[start] all set"
"${OPS_DIR}/status.sh" || true
