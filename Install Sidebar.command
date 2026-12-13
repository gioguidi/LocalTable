#!/bin/bash
# The installer runs in your own account, separately from any Homebrew build.
set -euo pipefail
cd "$(dirname "$0")"
source Pane/python.sh
exec "$PYTHON" -I -B -S Pane/installer.py install "$@"
