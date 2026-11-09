#!/usr/bin/env bash
# One-command redeploy for the box production preview.
# Usage: ./deploy.sh [--skip-pull] [--skip-build]
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OPS="${ROOT}/ops"
# shellcheck source=ops/common.sh
source "${OPS}/common.sh"

SKIP_PULL=0
SKIP_BUILD=0
for arg in "$@"; do
  case "$arg" in
    --skip-pull) SKIP_PULL=1 ;;
    --skip-build) SKIP_BUILD=1 ;;
    -h|--help)
      sed -n '2,4p' "$0"
      exit 0
      ;;
  esac
done

cd "$ROOT"

hash_file() {
  local f="$1"
  if [[ -f "$f" ]]; then sha256sum "$f" | awk '{print $1}'; else echo none; fi
}

BACKEND_REQ_BEFORE="$(hash_file "${BACKEND_DIR}/requirements.txt")"
MARKET_REQ_BEFORE="$(hash_file "${MARKET_DIR}/requirements.txt")"
FE_LOCK_BEFORE="$(hash_file "${FRONTEND_DIR}/package-lock.json")"

if [[ "$SKIP_PULL" -eq 0 ]]; then
  echo "[deploy] git fetch + reset to origin/main"
  git fetch origin main
  git checkout main
  git reset --hard origin/main
fi

BACKEND_REQ_AFTER="$(hash_file "${BACKEND_DIR}/requirements.txt")"
MARKET_REQ_AFTER="$(hash_file "${MARKET_DIR}/requirements.txt")"
FE_LOCK_AFTER="$(hash_file "${FRONTEND_DIR}/package-lock.json")"

if [[ "$BACKEND_REQ_BEFORE" != "$BACKEND_REQ_AFTER" || ! -x "${BACKEND_DIR}/.venv/bin/python" ]]; then
  echo "[deploy] install backend deps"
  "${BACKEND_DIR}/.venv/bin/pip" install -r "${BACKEND_DIR}/requirements.txt"
fi
if [[ "$MARKET_REQ_BEFORE" != "$MARKET_REQ_AFTER" || ! -x "${MARKET_DIR}/.venv/bin/python" ]]; then
  echo "[deploy] install market deps"
  "${MARKET_DIR}/.venv/bin/pip" install -r "${MARKET_DIR}/requirements.txt"
fi
if [[ "$FE_LOCK_BEFORE" != "$FE_LOCK_AFTER" || ! -d "${FRONTEND_DIR}/node_modules" ]]; then
  echo "[deploy] npm ci"
  (cd "$FRONTEND_DIR" && npm ci)
fi

echo "[deploy] alembic upgrade head"
(
  cd "$BACKEND_DIR"
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
  .venv/bin/alembic upgrade head
)

if [[ -f "${RUN_DIR}/watchdog.pid" ]]; then
  kill "$(cat "${RUN_DIR}/watchdog.pid")" 2>/dev/null || true
  rm -f "${RUN_DIR}/watchdog.pid"
fi

if [[ "$SKIP_BUILD" -eq 0 ]]; then
  echo "[deploy] stop frontend before build"
  "${OPS}/stop-production.sh" --no-frpc || true
  pkill -f "${FRONTEND_DIR}/node_modules/.bin/next" 2>/dev/null || true
  sleep 1
  echo "[deploy] next build"
  (
    cd "$FRONTEND_DIR"
    # Preserve .env.local NEXT_PUBLIC_*; do not set voice flag.
    npm run build
  )
fi

echo "[deploy] restart production services"
"${OPS}/restart-production.sh" --no-frpc
"${OPS}/start-production.sh"
if ! pidfile_alive "${RUN_DIR}/watchdog.pid"; then
  nohup "${OPS}/watchdog.sh" >/dev/null 2>&1 &
  disown || true
  echo "[deploy] watchdog started"
fi

echo "[deploy] smoke"
curl -fsS -o /dev/null -w "local_frontend=%{http_code}\n" "http://127.0.0.1:${GUARDIAN_WEB_PORT}/career/" || true
curl -fsS "http://127.0.0.1:${GUARDIAN_API_PORT}/api/health" | python3 -c 'import sys,json; d=json.load(sys.stdin); print("health", d.get("status"), d.get("environment"))'
"${OPS}/status.sh"
echo "[deploy] done. public: https://grokbot.zwwwblog.top/career/"
