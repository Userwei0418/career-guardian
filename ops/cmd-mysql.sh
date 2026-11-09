#!/usr/bin/env bash
set -euo pipefail
OPS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "${OPS_DIR}/common.sh"
exec "$MYSQL_BIN" \
  --datadir="$MYSQL_DATADIR" \
  --socket="$MYSQL_SOCKET" \
  --port=3307 \
  --bind-address=127.0.0.1 \
  --pid-file="$MYSQL_PIDFILE" \
  --tmpdir="$MYSQL_TMPDIR" \
  --innodb-redo-log-capacity=512M
