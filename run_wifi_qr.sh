#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/.venv"
PYTHON_CMD=()

try_python() {
    local candidate=("$@")
    if "${candidate[@]}" -c "import sys" >/dev/null 2>&1; then
        PYTHON_CMD=("${candidate[@]}")
        return 0
    fi

    return 1
}

resolve_python() {
    local candidate

    if try_python python3; then
        return 0
    fi

    if try_python python; then
        return 0
    fi

    if try_python py -3; then
        return 0
    fi

    for candidate in \
        "/c/Windows/py.exe" \
        "/c/Users/$USERNAME/AppData/Local/Programs/Python/Python311/python.exe" \
        "/c/Users/$USERNAME/AppData/Local/Programs/Python/Python312/python.exe" \
        "/c/Users/$USERNAME/AppData/Local/Programs/Python/Python313/python.exe" \
        "/c/Program Files/Python311/python.exe" \
        "/c/Program Files/Python312/python.exe" \
        "/c/Program Files/Python313/python.exe"
    do
        if [ -x "$candidate" ] && try_python "$candidate"; then
            return 0
        fi
    done

    return 1
}

if ! resolve_python; then
    echo "No working Python interpreter was found." >&2
    echo "If Python is installed, disable the Microsoft Store app execution aliases or add the real interpreter to PATH." >&2
    exit 1
fi

if [ ! -x "$VENV_DIR/Scripts/python.exe" ] && [ ! -x "$VENV_DIR/bin/python" ]; then
    echo "Creating virtual environment in $VENV_DIR"
    "${PYTHON_CMD[@]}" -m venv "$VENV_DIR"
fi

if [ -f "$VENV_DIR/Scripts/activate" ]; then
    # Git Bash on Windows typically uses Scripts/activate.
    # shellcheck disable=SC1091
    source "$VENV_DIR/Scripts/activate"
elif [ -f "$VENV_DIR/bin/activate" ]; then
    # shellcheck disable=SC1091
    source "$VENV_DIR/bin/activate"
else
    echo "Could not find a virtual environment activate script." >&2
    exit 1
fi

python -m pip install --upgrade pip
python -m pip install -r "$SCRIPT_DIR/requirements-desktop.txt"
python "$SCRIPT_DIR/desktop/wifi_qr_generator.py"
