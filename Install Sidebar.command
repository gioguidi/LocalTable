#!/bin/bash
# The installer runs in your own account, separately from any Homebrew build.
set -euo pipefail
cd "$(dirname "$0")"
exec /usr/bin/python3 -I -B Pane/installer.py install
