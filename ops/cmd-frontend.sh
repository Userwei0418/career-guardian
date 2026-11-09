#!/usr/bin/env bash
set -euo pipefail
OPS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "${OPS_DIR}/common.sh"
cd "$FRONTEND_DIR"
# Keep NEXT_PUBLIC_* from .env.local; do NOT enable voice.
export NODE_ENV=production
export PORT="$GUARDIAN_WEB_PORT"
export HOSTNAME=127.0.0.1
exec "${FRONTEND_DIR}/node_modules/.bin/next" start -H 127.0.0.1 -p "$GUARDIAN_WEB_PORT"
