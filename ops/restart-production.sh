#!/usr/bin/env bash
set -euo pipefail
OPS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
"${OPS_DIR}/stop-production.sh" "$@"
sleep 2
"${OPS_DIR}/start-production.sh"
