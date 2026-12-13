#!/bin/bash
# Install only after consenting to a per-user localhost certificate and login helper.
set -euo pipefail
umask 077
cd "$(dirname "$0")"
here="$PWD"
root="$HOME/Library/Application Support/LocalTable"
agent="$HOME/Library/LaunchAgents/local.gguidi.LocalTable.plist"
wef="$HOME/Library/Containers/com.microsoft.Excel/Data/Documents/wef/LocalTable.xml"
vba="$HOME/Library/Group Containers/UBF8T346G9.Office/User Content.localized/Startup.localized/Excel/LocalTable.xlam"
domain="gui/$(id -u)"
label="local.gguidi.LocalTable"
stage="$here/dist/pane/stage"
if [[ ! -f "$stage/server.py" || ! -x "$stage/bin/LocalTableOCR" || ! -s "$stage/public/office/index.js" ]]; then
    echo 'Missing files. Run ./Pane/stage.sh to prepare the offline installer.'
    exit 1
fi
# Verify the bundled native extensions before touching an existing install.
if ! /usr/bin/python3 -I -B "$stage/second_reader.py" --self-test; then
    echo 'The included reader needs Apple silicon and Apple Command Line Tools with Python 3.9.'
    exit 1
fi
if [[ -e "$root" && ! -f "$root/.localtable-install" ]]; then
    echo "Existing files at $root. Installation stopped."
    exit 1
fi
for item in "$wef" "$agent"; do
    if [[ -L "$item" ]] || { [[ -e "$item" ]] && ! cmp -s "$item" "$root/$(basename "$item")"; }; then
        echo "Existing file at $item. Installation stopped."
        exit 1
    fi
done
if ! launchctl print "$domain/$label" >/dev/null 2>&1 && lsof -nP -iTCP:43827 -sTCP:LISTEN >/dev/null 2>&1; then
    echo 'Another process is using the LocalTable port. Installation stopped.'
    exit 1
fi
mkdir -p "$root" "$(dirname "$agent")" "$(dirname "$wef")"
touch "$root/.localtable-install"
if [[ ! -e "$root/localhost.pem" ]]; then
    ./Pane/new_certificate.sh "$root"
fi
certificate="$root/localhost.pem"
if ! security verify-cert -L -p ssl -n localhost -c "$certificate" >/dev/null 2>&1; then
    echo 'Allow the macOS security prompt to trust the LocalTable certificate for localhost only.'
    security add-trusted-cert -r trustRoot -p ssl -s localhost -k "$HOME/Library/Keychains/login.keychain-db" "$certificate"
    # macOS can briefly return the pre-approval trust result while Keychain updates.
    for attempt in {1..20}; do
        if security verify-cert -L -p ssl -n localhost -c "$certificate" >/dev/null 2>&1; then break; fi
        sleep 0.5
    done
    security verify-cert -L -p ssl -n localhost -c "$certificate" >/dev/null
fi
if launchctl print "$domain/$label" >/dev/null 2>&1; then
    launchctl bootout "$domain/$label"
fi
ditto "$stage" "$root"
chmod 700 "$root"
chmod 600 "$root/localhost.key" "$root/token"
/usr/bin/python3 -I -B Pane/configure.py "$root"
install -m 600 "$root/$label.plist" "$agent"
launchctl bootstrap "$domain" "$agent"
install -m 600 "$root/LocalTable.xml" "$wef"
cmp "$root/LocalTable.xml" "$wef"
/usr/bin/python3 -I -B Pane/check_install.py "$root"
# The task pane supersedes the earlier ribbon macro. Preserve an unmodified fallback.
if [[ -f "$here/dist/LocalTable.xlam" && -f "$vba" && ! -L "$vba" ]] && cmp -s "$here/dist/LocalTable.xlam" "$vba"; then
    mv "$vba" "$root/LocalTable.fallback.xlam"
fi
echo "LocalTable is ready. Save your work, quit Excel, and reopen it. Choose Home > Add-ins > LocalTable once if needed."
