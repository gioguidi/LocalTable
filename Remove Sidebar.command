#!/bin/bash
# Remove only this install's launch agent, manifest, and user-scoped certificate.
set -euo pipefail
root="$HOME/Library/Application Support/LocalTable"
agent="$HOME/Library/LaunchAgents/local.gguidi.LocalTable.plist"
wef="$HOME/Library/Containers/com.microsoft.Excel/Data/Documents/wef/LocalTable.xml"
service="gui/$(id -u)/local.gguidi.LocalTable"
[[ -f "$root/.localtable-install" && ! -L "$root" ]] || { echo 'No LocalTable sidebar installation found.'; exit 0; }
for item in "$wef" "$agent"; do
    if [[ -e "$item" ]] && ! cmp -s "$item" "$root/$(basename "$item")"; then
        echo "Unexpected changes to $item. Stopping."
        exit 1
    fi
done
if launchctl print "$service" >/dev/null 2>&1; then launchctl bootout "$service"; fi
if [[ -f "$root/localhost.pem" ]]; then
    digest="$(/usr/bin/openssl x509 -in "$root/localhost.pem" -noout -fingerprint -sha256 | cut -d= -f2 | tr -d ':')"
    if security find-certificate -a -Z -c 'LocalTable on localhost' "$HOME/Library/Keychains/login.keychain-db" | grep -F "$digest" >/dev/null; then
        security delete-certificate -t -Z "$digest" "$HOME/Library/Keychains/login.keychain-db"
    fi
fi
archive="$HOME/.Trash/LocalTable-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$archive"
if [[ -e "$wef" ]]; then mv "$wef" "$archive/"; fi
if [[ -e "$agent" ]]; then mv "$agent" "$archive/"; fi
mv "$root" "$archive/support"
echo "Removed LocalTable's sidebar. Restart Excel to refresh the ribbon."
