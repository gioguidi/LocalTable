#!/bin/bash
# This is a build step only. Installation and recognition always use local files.
set -euo pipefail
cd "$(dirname "$0")"
exec /usr/bin/python3 -I -B prepare.py "$@"
