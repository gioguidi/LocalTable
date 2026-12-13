#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mode="${1:-run}"
bundle="$PWD/dist/LocalTable.app"
binary="$bundle/Contents/MacOS/LocalTable"
if [[ "$mode" != "--build" ]]; then
    # Only stop the development instance. Excel may have its own active review.
    pkill -f "^$binary$" >/dev/null 2>&1 || true
fi
xcrun swift build --product LocalTable
build_dir="$(xcrun swift build --show-bin-path)"
mkdir -p "$bundle/Contents/MacOS" "$bundle/Contents/Resources"
install -m 755 "$build_dir/LocalTable" "$binary"
cp Resources/Info.plist "$bundle/Contents/"
cp Resources/Example.png "$bundle/Contents/Resources/"
if [[ ! -f .build/AppIcon.icns || script/make_icon.swift -nt .build/AppIcon.icns ]]; then
    mkdir -p .build/AppIcon.iconset
    xcrun swift script/make_icon.swift .build/AppIcon.iconset
    iconutil -c icns -o .build/AppIcon.icns .build/AppIcon.iconset
fi
cp .build/AppIcon.icns "$bundle/Contents/Resources/"
codesign --force --sign - --entitlements Resources/LocalTable.entitlements "$bundle"
codesign --verify --strict "$bundle"
case "$mode" in
    --build) ;;
    run) open -n "$bundle" ;;
    --verify)
        open -gn "$bundle"
        sleep 1
        pgrep -x LocalTable >/dev/null ;;
    --debug) lldb -- "$binary" ;;
    --logs) open -n "$bundle"; /usr/bin/log stream --info --style compact --predicate 'process == "LocalTable"' ;;
    --telemetry) open -n "$bundle"; /usr/bin/log stream --info --style compact --predicate 'subsystem == "local.gguidi.LocalTable"' ;;
    *) echo "Usage: $0 [--build|--verify|--debug|--logs|--telemetry]" >&2; exit 2 ;;
esac
