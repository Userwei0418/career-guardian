#!/usr/bin/env bash
set -euo pipefail
OPS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "${OPS_DIR}/common.sh"
cd "$ROOT"
export MARKET_API_PORT GUARDIAN_API_PORT GUARDIAN_WEB_PORT MARKET_API_URL
# Official launcher derives MARKET_INTERNAL_TOKEN and MySQL domain URLs.
exec "${BACKEND_DIR}/.venv/bin/python" "${ROOT}/scripts/run-market.py"
