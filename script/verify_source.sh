#!/bin/bash
# Use a trusted copy of this verifier or the separate Homebrew tap as the trust anchor.
set -euo pipefail
cd "$(dirname "$0")/.."
key=release/signing.pub
manifest=release/source.sha256
pin=1be714bda045f5d827ea4079fba4ceb968f7a16668d479a246eddf4afa09e2da
printf '%s  %s\n' "$pin" "$key" | /usr/bin/shasum -a 256 -c --quiet
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
/usr/bin/openssl base64 -d -in "$manifest.sig" -out "$tmp/signature.der"
/usr/bin/openssl dgst -sha256 -verify "$key" -signature "$tmp/signature.der" "$manifest"
/usr/bin/shasum -a 256 -c --quiet "$manifest"
source Pane/python.sh
"$PYTHON" -I -B -S script/source_manifest.py verify
