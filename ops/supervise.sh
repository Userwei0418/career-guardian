#!/usr/bin/env bash
# Restart-loop supervisor for one named process.
# Usage: supervise.sh <name> -- <command...>
set -euo pipefail
OPS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "${OPS_DIR}/common.sh"

if [[ $# -lt 3 || "$2" != "--" ]]; then
  echo "usage: $0 <name> -- <command...>" >&2
  exit 2
fi

NAME="$1"
shift 2
PID_FILE="${RUN_DIR}/${NAME}.pid"
SUPER_PID_FILE="${RUN_DIR}/${NAME}.supervisor.pid"
LOCK_FILE="${RUN_DIR}/${NAME}.lock"
LOG_FILE="${LOG_DIR}/${NAME}.log"
BACKOFF=1
MAX_BACKOFF=30

case "$NAME" in
  frontend) SERVICE_PORT="${GUARDIAN_WEB_PORT}" ;;
  backend) SERVICE_PORT="${GUARDIAN_API_PORT}" ;;
  market) SERVICE_PORT="${MARKET_API_PORT}" ;;
  mysql) SERVICE_PORT="3307" ;;
  *) SERVICE_PORT="" ;;
esac

exec 9>"$LOCK_FILE"
if ! flock -n 9; then
  echo "[supervise] ${NAME} already locked; exiting" >>"$LOG_FILE"
  exit 0
fi

echo $$ > "$SUPER_PID_FILE"
echo "[supervise] starting ${NAME}: $*" >>"$LOG_FILE"

kill_tree() {
  local pid="$1"
  local children
  children="$(ps -o pid= --ppid "$pid" 2>/dev/null || true)"
  for c in $children; do
    kill_tree "$c"
  done
  kill "$pid" 2>/dev/null || true
}

cleanup() {
  if [[ -n "${CHILD_PID:-}" ]] && kill -0 "$CHILD_PID" 2>/dev/null; then
    kill_tree "$CHILD_PID"
    wait "$CHILD_PID" 2>/dev/null || true
  fi
  rm -f "$PID_FILE" "$SUPER_PID_FILE"
}
trap cleanup EXIT INT TERM

while true; do
  "$@" >>"$LOG_FILE" 2>&1 &
  CHILD_PID=$!
  echo "$CHILD_PID" > "$PID_FILE"
  started_at=$(date +%s)
  echo "[supervise] ${NAME} pid=${CHILD_PID} at $(date '+%F %T')" >>"$LOG_FILE"
  set +e
  wait "$CHILD_PID"
  rc=$?
  set -e
  lived=$(( $(date +%s) - started_at ))
  unset CHILD_PID
  echo "[supervise] ${NAME} exited rc=${rc} after ${lived}s at $(date '+%F %T'); restart in ${BACKOFF}s" >>"$LOG_FILE"
  rm -f "$PID_FILE"
  # Reset backoff after a healthy run
  if (( lived >= 30 )); then
    BACKOFF=1
  fi
  sleep "$BACKOFF"
  if (( BACKOFF < MAX_BACKOFF )); then
    BACKOFF=$((BACKOFF * 2))
    if (( BACKOFF > MAX_BACKOFF )); then BACKOFF=$MAX_BACKOFF; fi
  fi
done
