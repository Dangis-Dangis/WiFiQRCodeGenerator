#!/usr/bin/env python3
"""
Start MLflow UI in the background, then the Streamlit app in the foreground.

MLflow UI: http://127.0.0.1:5000  (default)
Streamlit: http://127.0.0.1:8501

When you stop Streamlit (Ctrl+C), the MLflow process is terminated.

Usage:
  python scripts/run_streamlit_and_mlflow.py
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "web" / "streamlit_app.py"
MLRUNS = ROOT / "mlruns"

MLFLOW_PORT = "5000"
STREAMLIT_PORT = "8501"


def main() -> int:
    if not APP.is_file():
        print(f"Missing {APP}", file=sys.stderr)
        return 1

    MLRUNS.mkdir(parents=True, exist_ok=True)

    mlflow_p = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "mlflow",
            "ui",
            "--backend-store-uri",
            str(MLRUNS),
            "--host",
            "127.0.0.1",
            "--port",
            MLFLOW_PORT,
        ],
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    print(
        f"MLflow UI: http://127.0.0.1:{MLFLOW_PORT}  (PID {mlflow_p.pid})",
        flush=True,
    )
    print(
        f"Streamlit: http://127.0.0.1:{STREAMLIT_PORT}",
        flush=True,
    )

    try:
        return subprocess.run(
            [
                sys.executable,
                "-m",
                "streamlit",
                "run",
                str(APP),
                "--server.port",
                STREAMLIT_PORT,
            ],
            cwd=ROOT,
        ).returncode
    except KeyboardInterrupt:
        return 0
    finally:
        mlflow_p.terminate()
        try:
            mlflow_p.wait(timeout=8)
        except subprocess.TimeoutExpired:
            mlflow_p.kill()


if __name__ == "__main__":
    raise SystemExit(main())
