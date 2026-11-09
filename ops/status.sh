#!/usr/bin/env bash
set -euo pipefail
OPS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "${OPS_DIR}/common.sh"

check() {
  local name="$1" port="${2:-}"
  local super="-"
  local child="-"
  local listen="-"
  if pidfile_alive "${RUN_DIR}/${name}.supervisor.pid"; then
    super="$(cat "${RUN_DIR}/${name}.supervisor.pid")"
  fi
  if pidfile_alive "${RUN_DIR}/${name}.pid"; then
    child="$(cat "${RUN_DIR}/${name}.pid")"
  fi
  if [[ -n "$port" ]]; then
    if port_listening "$port"; then listen="up"; else listen="down"; fi
  fi
  printf '%-10s supervisor=%-8s child=%-8s port=%-5s %s\n' "$name" "$super" "$child" "${port:-n/a}" "$listen"
}

check mysql 3307
check frpc
check market "$MARKET_API_PORT"
check backend "$GUARDIAN_API_PORT"
check frontend "$GUARDIAN_WEB_PORT"
