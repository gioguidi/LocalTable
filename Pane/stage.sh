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
trap 'rm -rf "$scratch"' EXIT
mkdir -p "$out/public" "$out/bin"
install -m 755 "$(xcrun swift build --show-bin-path)/LocalTableOCR" "$out/bin/LocalTableOCR"
install -m 600 Pane/server.py "$out/server.py"
install -m 600 Pane/second_reader.py Pane/choose_reading.py Pane/fast_layout.py Pane/recover_layout.py Pane/finance.py Pane/visual_style.py Pane/structured.py Pane/third_reader.py Pane/third_integrity.py "$out/"
ditto dist/pane/ocr-vendor "$out/ocr-vendor"
"$PYTHON" -I -B -S "$out/second_reader.py" --self-test
ditto Pane/public "$out/public"
"$PYTHON" -I -B -S Pane/integrity.py pane > "$out/public/taskpane.html"
ditto dist/pane/office "$out/public/office"
cp Resources/Example.png "$out/public/example.png"
"$PYTHON" -I -B -S Pane/integrity.py create "$out"
if [[ -e "$destination" ]]; then mv "$destination" "$scratch/previous"; fi
if ! mv "$out" "$destination"; then
    if [[ -d "$scratch/previous" ]]; then mv "$scratch/previous" "$destination"; fi
    exit 1
fi
