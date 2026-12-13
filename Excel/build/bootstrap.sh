#!/bin/bash
# Build-time only. Keep tools, Python, and cache inside the ignored environment.
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv .venv
export UV_CACHE_DIR="$PWD/.venv/cache"
export UV_PYTHON_INSTALL_DIR="$PWD/.venv/python"
export UV_PYTHON_BIN_DIR="$PWD/.venv/bin"
.venv/bin/python -m pip --disable-pip-version-check install --only-binary=:all: --require-hashes -r uv.txt
.venv/bin/uv venv --python 3.13 .venv/vba
.venv/bin/uv pip install --python .venv/vba/bin/python --only-binary=:all: --require-hashes -r requirements.txt
