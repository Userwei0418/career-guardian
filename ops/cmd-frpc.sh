#!/usr/bin/env bash
set -euo pipefail
# Prefer expose.sh regenerate if routes exist; otherwise use current toml.
if [[ -f /workspace/secrets/frp.env && -f /workspace/frp/expose.sh && -f /workspace/frp/routes.txt ]]; then
  # expose.sh rewrites toml and starts frpc itself; for supervise we only want the binary.
  set -a
  # shellcheck disable=SC1091
  source /workspace/secrets/frp.env
  set +a
fi
exec /workspace/tools_bin/frpc -c /workspace/frp/frpc.toml
