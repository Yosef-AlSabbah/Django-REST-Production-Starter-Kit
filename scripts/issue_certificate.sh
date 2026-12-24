#!/bin/sh
# Gets or renews a free certificate from Let's Encrypt and reloads nginx. The stack
# must be running, and port 80 of the domain must reach it.
set -eu
umask 077
cd "$(dirname "$0")/.."

domain=${1:?Usage: scripts/issue_certificate.sh api.example.com}
compose="docker compose -f docker-compose.yml"
mkdir -p letsencrypt
mkdir -p -m 755 acme

docker run --rm \
    --volume "$PWD/letsencrypt:/etc/letsencrypt" \
    --volume "$PWD/acme:/var/www/acme" \
    certbot/certbot certonly --webroot --webroot-path /var/www/acme \
    --domain "$domain" --cert-name "$domain" \
    --non-interactive --agree-tos --register-unsafely-without-email \
    --keep-until-expiring

# Copied rather than linked: the original files are links that lead outside the
# directory that nginx can see.
docker run --rm \
    --volume "$PWD/letsencrypt:/source:ro" \
    --volume "$PWD/certificates:/certificates" \
    --entrypoint sh certbot/certbot -c \
    "cp -L /source/live/$domain/fullchain.pem /source/live/$domain/privkey.pem /certificates/"

$compose exec nginx nginx -t
$compose exec nginx nginx -s reload
