#!/bin/sh
# Prepares a release: runs once per deployment, before the application starts.
set -eu

python manage.py migrate --noinput
python manage.py ensure_superuser
