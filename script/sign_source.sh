#!/bin/bash
# Run only on the publishing Mac, with the reviewed release staged in git.
set -euo pipefail
cd "$(dirname "$0")/.."
source Pane/python.sh
signer="$HOME/Library/Application Support/LocalTable Release/ReleaseSigner"
"$signer" public | cmp - release/signing.pub
git diff --quiet -- . ':!release/source.sha256' ':!release/source.sha256.sig' ||
    { echo 'Stage all reviewed edits before signing.' >&2; exit 1; }
git diff --cached --check
"$PYTHON" -I -B -S script/source_manifest.py create
"$signer" sign < release/source.sha256 > release/source.sha256.sig
./script/verify_source.sh
git add -- release/source.sha256 release/source.sha256.sig
