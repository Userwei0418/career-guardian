#!/usr/bin/env python3
"""Production backend launcher: derive runtime env then exec uvicorn (single process)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from mysql_runtime import BACKEND_DIR, runtime_environment  # noqa: E402


def main() -> None:
    env = runtime_environment()
    port = env.get("GUARDIAN_API_PORT", "18000")
    os.chdir(BACKEND_DIR)
    os.execve(
        str(BACKEND_DIR / ".venv/bin/python"),
        [
            str(BACKEND_DIR / ".venv/bin/python"),
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            port,
            "--proxy-headers",
            "--no-access-log",
        ],
        env,
    )


if __name__ == "__main__":
    main()
