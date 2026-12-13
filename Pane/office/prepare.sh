#!/bin/bash
# Provision a private Office.js copy for the Mac Excel task pane. Never run by Excel.
set -euo pipefail
cd "$(dirname "$0")/../.."
version=2.0.0
archive=".build/office-js-${version}.tgz"
integrity='x6wtfGQCER7LZFAXQNTNgfK5UqmV4SHsSZ7YRq+ATgfcPSTjd0OqXbUkqnORIK5LPrFmT/7bYeRwSwVKf5BSgw=='
out=dist/pane/office
mkdir -p .build "$out/excel/lib"
check_archive() {
    [[ -f "$1" ]] && [[ "$(openssl dgst -sha512 -binary "$1" | openssl base64 -A)" == "$integrity" ]]
}
if ! check_archive "$archive"; then
    scratch="$(mktemp "$archive.XXXXXXXX")"
    trap 'rm -f "$scratch"' EXIT
    curl -q --fail --show-error --silent --proto '=https' --max-time 90 \
        "https://registry.npmjs.org/@microsoft/office-js/-/office-js-${version}.tgz" -o "$scratch"
    check_archive "$scratch" || { echo 'Unexpected Office.js package digest' >&2; exit 1; }
    mv "$scratch" "$archive"
fi
# Preserve Microsoft's original files and license verbatim. Excel's ESM package
# embeds its own error strings and imports just these two JavaScript modules.
for part in LICENSE.md excel/index.js excel/lib/officebase.js excel/lib/excelapis.js; do
    tar -xOzf "$archive" "package/$part" > "$out/$part"
    test -s "$out/$part"
done
cp Pane/office/index.js "$out/index.js"
echo "Local Office.js $version is ready in $out"
