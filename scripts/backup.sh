#!/bin/sh
# Writes the database and the uploaded files of the production stack to
# backups/<time>/. Runs on the server, next to docker-compose.yml.
set -eu
umask 077
cd "$(dirname "$0")/.."

compose="docker compose -f docker-compose.yml"
target="backups/$(date -u +%Y%m%dT%H%M%SZ)"
partial="$target.partial"
mkdir -p "$partial"

# shellcheck disable=SC2016 # The variables belong to the container.
$compose exec -T db sh -c \
    'pg_dump --username "$POSTGRES_USER" --format custom "$POSTGRES_DB"' \
    > "$partial/database.dump"
$compose exec -T web tar -C /app/media -czf - . > "$partial/media.tar.gz"

# The final name appears only when both files are complete.
mv "$partial" "$target"
echo "$target"
