#!/bin/bash
# Remove only the current user's matching registration.
set -euo pipefail
cd "$(dirname "$0")"
exec /usr/bin/python3 -I -B Pane/installer.py remove
