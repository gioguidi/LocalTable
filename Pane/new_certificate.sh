#!/bin/bash
# Create a self-signed server certificate. Does not add it to any trust store.
set -euo pipefail
umask 077
cd "$1"
[[ ! -e localhost.key && ! -e localhost.pem && ! -e token ]] || { echo 'Identity already exists.' >&2; exit 1; }
openssl_bin=/opt/homebrew/bin/openssl
if [[ ! -x $openssl_bin ]]; then openssl_bin=/usr/bin/openssl; fi
"$openssl_bin" req -x509 -newkey rsa:2048 -sha256 -days 365 -nodes \
    -subj '/CN=LocalTable on localhost' -addext 'subjectAltName=DNS:localhost' \
    -addext 'basicConstraints=critical,CA:FALSE' -addext 'extendedKeyUsage=serverAuth' \
    -addext 'keyUsage=critical,digitalSignature,keyEncipherment' \
    -keyout localhost.key -out localhost.pem 2>make-cert.log || { cat make-cert.log >&2; exit 1; }
rm make-cert.log
"$openssl_bin" rand -hex 32 > token
security verify-cert -L -p ssl -n localhost -c localhost.pem -r localhost.pem
