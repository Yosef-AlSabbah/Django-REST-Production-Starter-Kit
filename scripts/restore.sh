#!/bin/sh
# Replaces the database and the uploaded files with a backup made by backup.sh.
set -eu
cd "$(dirname "$0")/.."

compose="docker compose -f docker-compose.yml"
source=${1:?Usage: scripts/restore.sh backups/<time> --yes}
[ -s "$source/database.dump" ] && [ -s "$source/media.tar.gz" ] || {
    echo "$source is not a complete backup." >&2
    exit 1
}
[ "${2:-}" = "--yes" ] || {
    echo "This replaces the current data. Add --yes to continue." >&2
    exit 1
}

$compose stop web worker beat
# shellcheck disable=SC2016 # The variables belong to the container.
$compose exec -T db sh -c \
    'pg_restore --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
        --clean --if-exists --no-owner --single-transaction --exit-on-error' \
    < "$source/database.dump"
$compose run --rm --no-deps -T web sh -c \
    'find /app/media -mindepth 1 -delete && tar -C /app/media -xzf -' \
    < "$source/media.tar.gz"
# Applies migrations that are newer than the backup, then starts everything.
$compose up --detach --wait
echo "Restored $source."
