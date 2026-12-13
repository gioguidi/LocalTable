#!/bin/bash
# Remove only the current user's matching registration.
set -euo pipefail
cd "$(dirname "$0")"
source Pane/python.sh
exec "$PYTHON" -I -B -S Pane/installer.py remove
