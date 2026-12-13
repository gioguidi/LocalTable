#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
xcrun swift build --product LocalTableOCR
./Pane/office/prepare.sh
./Pane/ocr_vendor/prepare.sh
out="${1:-$PWD/dist/pane/stage}"
mkdir -p "$out/public" "$out/bin"
install -m 755 "$(xcrun swift build --show-bin-path)/LocalTableOCR" "$out/bin/LocalTableOCR"
install -m 600 Pane/server.py "$out/server.py"
install -m 600 Pane/second_reader.py Pane/choose_reading.py Pane/fast_layout.py Pane/finance.py Pane/visual_style.py Pane/structured.py Pane/third_reader.py "$out/"
ditto dist/pane/ocr-vendor "$out/ocr-vendor"
/usr/bin/python3 -I -B "$out/second_reader.py" --self-test
ditto Pane/public "$out/public"
ditto dist/pane/office "$out/public/office"
cp Resources/Example.png "$out/public/example.png"
