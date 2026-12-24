#!/bin/sh
# Creates a self-signed certificate when no certificate has been provided, so
# that the production stack can be tried locally over HTTPS.
set -eu

directory=${1:-/certificates}

if [ -s "$directory/fullchain.pem" ] && [ -s "$directory/privkey.pem" ]; then
    echo "Using the certificate in $directory."
    exit 0
fi

openssl req -x509 -newkey rsa:2048 -nodes -days 365 \
    -subj "/CN=localhost" \
    -addext "subjectAltName=DNS:localhost,IP:127.0.0.1" \
    -keyout "$directory/privkey.pem" \
    -out "$directory/fullchain.pem" 2>/dev/null
echo "Created a self-signed certificate. Replace it before serving real traffic."
