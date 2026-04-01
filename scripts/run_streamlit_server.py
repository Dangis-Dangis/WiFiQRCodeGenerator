#!/usr/bin/env python3
"""
Start the WiFi QR Studio Streamlit app.

Usage:
  python scripts/run_streamlit_server.py

Or double-click scripts/run_streamlit.bat (Windows) with the project venv active.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "web" / "streamlit_app.py"


def main() -> int:
    if not APP.is_file():
        print(f"Missing {APP}", file=sys.stderr)
        return 1
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            str(APP),
            "--server.port",
            "8501",
        ],
        cwd=ROOT,
    ).returncode


if __name__ == "__main__":
    raise SystemExit(main())
