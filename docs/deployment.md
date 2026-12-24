# Deployment

The production stack runs on any Linux server with Docker, Git and Make. Nothing in this
guide needs a paid service apart from the server and the domain.

## First deployment

1. Point the domain at the server, and open ports 80 and 443. Keep all other ports
   closed except SSH; the stack publishes no others.
2. Clone your repository and create the configuration:

   ```bash
   make env
   ```

3. Edit `.env`:

   ```dotenv
   ALLOWED_HOSTS=api.example.com
   FRONTEND_URL=https://example.com
   CORS_ALLOWED_ORIGINS=https://example.com
   EMAIL_HOST=smtp.example.com
   TLS_CERTIFICATES=./certificates
   ACME_WEBROOT=./acme
   ```

4. Start the stack. It uses a self-signed certificate at first:

   ```bash
   make prod-up
   ```

5. Get a certificate from Let's Encrypt:

   ```bash
   sudo scripts/issue_certificate.sh api.example.com
   ```

6. Create an administrator:

   ```bash
   docker compose exec web python manage.py createsuperuser
   ```

7. Check that `https://api.example.com/health/ready/` answers `{"status": "ok"}`.

Once everything works over HTTPS, raise `SECURE_HSTS_SECONDS` to `31536000`.

## Certificate renewal

Let's Encrypt certificates are short-lived. The script renews one only when it is close
to its end, so run it every day, for example from root's crontab:

```cron
23 4 * * * cd /srv/api && scripts/issue_certificate.sh api.example.com
```

To use a certificate from elsewhere, put `fullchain.pem` and `privkey.pem` in the
directory that `TLS_CERTIFICATES` names, and restart nginx.

## Updates

```bash
git pull
```

```bash
make prod-up
```

The `release` service applies migrations before the new version starts. Requests can
fail for a few seconds while containers are replaced. Make a backup first when a release
contains migrations.

To go back, check out the earlier commit and run `make prod-up` again. Migrations are
not reversed; restore a backup if the earlier version cannot work with the new tables.

## Backups

```bash
make backup
```

This writes the database and the uploaded files to `backups/<time>/`. Run it every day
from cron, copy the result to another machine, and delete old ones; the script does
neither. A backup contains personal data and password hashes, so protect it. `.env` is
not included: keep a copy of it in a password manager.

With S3 storage, uploads are not part of the backup. Use the versioning of the bucket.

To restore, replacing all current data:

```bash
scripts/restore.sh backups/20260101T040000Z --yes
```

Try a restore on another machine before you need one.

## Behind another proxy

If a load balancer or another web server already ends HTTPS, connect it to port 443 of
the stack, or replace the `nginx` service. Whatever stands directly in front of the
application must

- set `X-Forwarded-Proto` to the protocol the client used, replacing any received value;
- append the client address to `X-Forwarded-For`.

Set `TRUSTED_PROXY_COUNT` to the number of proxies, including nginx. The request limits
depend on it.

## Managed databases

Set `POSTGRES_HOST`, `POSTGRES_USER`, `POSTGRES_PASSWORD` and `POSTGRES_SSLMODE`, or
`REDIS_HOST`, `REDIS_PASSWORD` and `REDIS_SSL`. The bundled services still start; remove
them, and the references to them under `depends_on`, from `docker-compose.yml`.

## Other platforms

The image runs wherever containers do. It needs:

| Purpose | Command |
| --- | --- |
| Once per release, before the others | `sh scripts/release.sh` |
| API, on port 8000 | The default command |
| Worker | `celery -A core worker` |
| Scheduler, exactly one | `celery -A core beat --schedule=/tmp/celerybeat-schedule` |

Use `/health/live/` as the liveness check and `/health/ready/` as the readiness check.
Pass the configuration as environment variables. Use S3 storage unless all containers
share the `/app/media` volume.
