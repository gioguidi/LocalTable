#!/bin/bash
# Per-user installation. Preserve previous LocalTable files on a rebuild.
set -euo pipefail
cd "$(dirname "$0")/.."
app="$HOME/Applications/LocalTable.app"
bridge="$HOME/Library/Application Scripts/com.microsoft.Excel/LocalTable.applescript"
addin="$HOME/Library/Group Containers/UBF8T346G9.Office/User Content.localized/Startup.localized/Excel/LocalTable.xlam"
if [[ "${1:-}" != "--built" ]]; then
    ./script/build_and_run.sh --build
    ./Excel/build_addin.py
fi
codesign --verify --strict dist/LocalTable.app
unzip -tq dist/LocalTable.xlam
osacompile -o .build/LocalTable.scpt Excel/LocalTable.applescript
mkdir -p "$(dirname "$app")" "$(dirname "$bridge")" "$(dirname "$addin")"
if [[ -e "$app" || -e "$bridge" || -e "$addin" ]]; then
    if [[ ! -d "$app" || -L "$app" || -L "$bridge" || -L "$addin" ||
          "$(/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$app/Contents/Info.plist")" != "local.gguidi.LocalTable" ]]; then
        echo 'Existing files at the install location. Check the paths before installing.' >&2
        exit 1
    fi
    backup="$(mktemp -d "$PWD/.build/previous.XXXXXXXX")"
    echo "Backing up existing LocalTable files to $backup"
    for path in "$app" "$bridge" "$addin"; do
        if [[ -e "$path" ]]; then mv "$path" "$backup/"; fi
    done
fi
ditto dist/LocalTable.app "$app"
install -m 600 Excel/LocalTable.applescript "$bridge"
install -m 600 dist/LocalTable.xlam "$addin"
codesign --verify --strict "$app"
cmp dist/LocalTable.app/Contents/MacOS/LocalTable "$app/Contents/MacOS/LocalTable"
cmp Excel/LocalTable.applescript "$bridge"
cmp dist/LocalTable.xlam "$addin"
printf 'Verified %s\n' "$app" "$bridge" "$addin"
