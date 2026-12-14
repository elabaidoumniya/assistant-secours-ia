#!/bin/sh
# Certificat auto-signé pour le développement.
# Usage : sh proxy/generate-certs.sh [IP_locale_du_PC]
set -e
DIR="$(dirname "$0")/certs"
mkdir -p "$DIR"
SAN="DNS:localhost,IP:127.0.0.1"
[ -n "$1" ] && SAN="$SAN,IP:$1"
openssl req -x509 -newkey rsa:2048 -nodes -days 365 \
  -keyout "$DIR/server.key" -out "$DIR/server.crt" \
  -subj "/CN=localhost" -addext "subjectAltName=$SAN"