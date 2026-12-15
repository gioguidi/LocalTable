#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
source Pane/python.sh
xcrun swift build --product LocalTableOCR
./Pane/office/prepare.sh
./Pane/ocr_vendor/prepare.sh
destination="${1:-$PWD/dist/pane/stage}"
parent="$(dirname "$destination")"
mkdir -p "$parent"
if [[ -L "$destination" || -e "$destination/.localtable-install" ]] ||
   [[ -e "$destination" && ! -f "$destination/bin/LocalTableOCR" && -n "$(ls -A "$destination")" ]]; then
    echo "Choose an empty directory or a previous staging directory." >&2
    exit 1
fi
scratch="$(mktemp -d "$parent/.localtable-stage.XXXXXXXX")"
out="$scratch/runtime"
cleanup() {
    if [[ -d "$scratch/previous" && ! -e "$destination" ]]; then
        mv "$scratch/previous" "$destination" || {
            echo "Previous build preserved in $scratch/previous" >&2
            return 1
        }
    fi
    rm -rf "$scratch"
}
trap cleanup EXIT
mkdir -p "$out/public" "$out/bin"
install -m 755 "$(xcrun swift build --show-bin-path)/LocalTableOCR" "$out/bin/LocalTableOCR"
"$PYTHON" -I -B -S Pane/integrity.py modules "$out"
ditto dist/pane/ocr-vendor "$out/ocr-vendor"
"$PYTHON" -I -B -S "$out/second_reader.py" --self-test
ditto Pane/public "$out/public"
"$PYTHON" -I -B -S Pane/integrity.py pane > "$out/public/taskpane.html"
ditto dist/pane/office "$out/public/office"
cp Resources/Example.png "$out/public/example.png"
"$PYTHON" -I -B -S Pane/integrity.py create "$out"
if [[ -e "$destination" ]]; then mv "$destination" "$scratch/previous"; fi
mv "$out" "$destination"
