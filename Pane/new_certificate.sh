#!/bin/bash
# Used only in the installer's private staging directory, before registration.
set -euo pipefail
umask 077
[[ ! -L "$1" ]] || exit 1
cd "$1"
for f in localhost.key localhost.pem token .localhost.sha256; do
    [[ ! -e "$f" && ! -L "$f" ]] || { echo 'Identity already exists.' >&2; exit 1; }
done
scratch="$(mktemp -d .identity.XXXXXXXX)"
trap 'rm -rf "$scratch"' EXIT
openssl_bin=/usr/bin/openssl
"$openssl_bin" req -x509 -newkey rsa:2048 -sha256 -days 365 -nodes \
    -subj '/CN=LocalTable on localhost' -addext 'subjectAltName=DNS:localhost' \
    -addext 'basicConstraints=critical,CA:FALSE' -addext 'extendedKeyUsage=serverAuth' \
    -addext 'keyUsage=critical,digitalSignature,keyEncipherment' \
    -keyout "$scratch/localhost.key" -out "$scratch/localhost.pem" 2>"$scratch/make-cert.log" || {
        cat "$scratch/make-cert.log" >&2
        exit 1
    }
"$openssl_bin" rand -hex 32 > "$scratch/token"
if ! /usr/bin/security verify-cert -L -p ssl -n localhost -c "$scratch/localhost.pem" \
    -r "$scratch/localhost.pem" >"$scratch/verify.log" 2>&1; then
    cat "$scratch/verify.log" >&2
    echo "macOS could not verify the new localhost certificate. No identity was installed." >&2
    exit 1
fi
mv "$scratch/localhost.key" "$scratch/localhost.pem" "$scratch/token" .
