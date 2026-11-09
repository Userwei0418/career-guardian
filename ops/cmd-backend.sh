#!/usr/bin/env bash
set -euo pipefail
OPS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "${OPS_DIR}/common.sh"
cd "$ROOT"
export MARKET_API_PORT GUARDIAN_API_PORT GUARDIAN_WEB_PORT MARKET_API_URL
export GUARDIAN_API_INTERNAL_URL="http://127.0.0.1:${GUARDIAN_API_PORT}"
exec "${BACKEND_DIR}/.venv/bin/python" "${OPS_DIR}/run_backend_prod.py"
