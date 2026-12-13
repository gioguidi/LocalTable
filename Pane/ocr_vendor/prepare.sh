#!/bin/bash
# This is a build step only. Installation and recognition always use local files.
set -euo pipefail
cd "$(dirname "$0")"
source ../python.sh
exec "$PYTHON" -I -B -S prepare.py "$@"
