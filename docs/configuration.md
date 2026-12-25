# Configuration

Values are read from environment variables. In production they can also be in `.env`,
which `make env` creates. Environment variables take precedence. The development stack
sets its own values and ignores `.env`.

Lists accept comma-separated text (`a.example.com,b.example.com`) or JSON.

## Project

| Variable | Purpose | Default |
| --- | --- | --- |
| `PROJECT_NAME` | Name shown in the API documentation and admin | `Django REST Starter` |
| `PROJECT_SLUG` | Prefix for containers, volumes, images and cache keys | `django-rest-starter` |

## Django

| Variable | Purpose | Default |
| --- | --- | --- |
| `SECRET_KEY` | Signs sessions and tokens; at least 50 characters | Required |
| `ALLOWED_HOSTS` | Hosts the API serves; `*` is refused | Required |
| `CSRF_TRUSTED_ORIGINS` | Origins, with scheme, that may submit admin forms from another host | Empty |
| `LOG_LEVEL` | `DEBUG`, `INFO`, `WARNING`, `ERROR` or `CRITICAL` | `INFO` |
| `LOG_FORMAT` | `json`, or `console` for reading by eye | `json` |
| `MAX_UPLOAD_SIZE` | Largest request body in bytes | `10485760` (10 MB) |

## HTTPS

| Variable | Purpose | Default |
| --- | --- | --- |
| `SECURE_SSL_REDIRECT` | Redirect HTTP requests to HTTPS | `True` |
| `SECURE_HSTS_SECONDS` | How long browsers insist on HTTPS | `3600` |
| `SECURE_HSTS_INCLUDE_SUBDOMAINS` | Apply that to every subdomain | `False` |
| `SECURE_HSTS_PRELOAD` | Allow inclusion in browser preload lists | `False` |

## CORS

| Variable | Purpose | Default |
| --- | --- | --- |
| `CORS_ALLOWED_ORIGINS` | Browser applications allowed to call the API | Empty |
| `CORS_ALLOW_CREDENTIALS` | Accept cookies from them; not needed for tokens | `False` |

## Request limits

Limits are written as a number and `sec`, `min`, `hour` or `day`, such as `60/min`. An
empty value removes the limit.

| Variable | Purpose | Default |
| --- | --- | --- |
| `THROTTLE_ANON` | Requests without a login, per client address | `60/min` |
| `THROTTLE_USER` | Requests of one user | `600/min` |
| `THROTTLE_AUTH` | Login (the admin included), registration and password reset, per client address; and requests that ask for the current password, per account | `10/min` |
| `TRUSTED_PROXY_COUNT` | Proxies in front of the application, counting nginx. The client address is taken from `X-Forwarded-For` accordingly, so a wrong value lets clients avoid the limits | `1` |

## Accounts

| Variable | Purpose | Default |
| --- | --- | --- |
| `FRONTEND_URL` | Address of the front end that emails link to. Its pages `/password-reset/<uid>/<token>` and, if activation is on, `/activate/<uid>/<token>` send those values to the API | Host of the request |
| `REQUIRE_EMAIL_ACTIVATION` | New users must confirm their address before they can log in | `False` |

## PostgreSQL

| Variable | Purpose | Default |
| --- | --- | --- |
| `POSTGRES_DB` | Database name | `app` |
| `POSTGRES_USER` | User name | `app` |
| `POSTGRES_PASSWORD` | Password; at least 12 characters | Required |
| `POSTGRES_HOST` | Server | `db` in the containers, otherwise `localhost` |
| `POSTGRES_PORT` | Port | `5432` |
| `POSTGRES_SSLMODE` | libpq SSL mode; use `verify-full` or `require` for a remote server | `prefer` |

## Redis

| Variable | Purpose | Default |
| --- | --- | --- |
| `REDIS_HOST` | Server | `redis` in the containers, otherwise `localhost` |
| `REDIS_PORT` | Port | `6379` |
| `REDIS_PASSWORD` | Password; at least 12 characters | Required |
| `REDIS_SSL` | Connect with TLS | `False` |
| `CACHE_DB_INDEX` | Database for the cache | `0` |
| `CELERY_BROKER_DB_INDEX` | Database for queued tasks | `1` |
| `CELERY_RESULT_BACKEND_DB_INDEX` | Database for task results | `2` |

## Optional features

See [Optional features](optional-features.md) for how to turn them on.

| Variable | Purpose | Default |
| --- | --- | --- |
| `S3_BUCKET_NAME` | Bucket for uploads; turns on S3 storage | Empty |
| `S3_ENDPOINT_URL` | Address of the service, for services other than AWS | Empty |
| `S3_REGION_NAME` | Region | Empty |
| `S3_ACCESS_KEY_ID` | Access key | Empty |
| `S3_SECRET_ACCESS_KEY` | Secret key | Empty |
| `SENTRY_DSN` | Project address; turns on error tracking | Empty |
| `SENTRY_ENVIRONMENT` | Environment shown with each error | `production` |
| `SENTRY_TRACES_SAMPLE_RATE` | Share of requests traced, from 0 to 1 | `0` |
| `METRICS_ENABLED` | Offer Prometheus metrics at `/metrics` | `False` |

## Email

| Variable | Purpose | Default |
| --- | --- | --- |
| `EMAIL_BACKEND` | Django email backend | SMTP |
| `EMAIL_HOST` | SMTP server | `localhost` |
| `EMAIL_PORT` | Port | `587` |
| `EMAIL_USE_TLS` | Use STARTTLS | `True` |
| `EMAIL_HOST_USER` | User name | Empty |
| `EMAIL_HOST_PASSWORD` | Password | Empty |
| `DEFAULT_FROM_EMAIL` | Sender address | `noreply@example.com` |

## Containers

These are read by Docker Compose and gunicorn, not by Django.

| Variable | Purpose | Default |
| --- | --- | --- |
| `DJANGO_SUPERUSER_EMAIL`, `DJANGO_SUPERUSER_PASSWORD` | Administrator created at the next start; set both or neither | Unset |
| `HTTP_PORT`, `HTTPS_PORT` | Published ports. The redirect to HTTPS assumes port 443 | `80`, `443` |
| `TLS_CERTIFICATES` | Directory with `fullchain.pem` and `privkey.pem` | Self-signed |
| `ACME_WEBROOT` | Directory for HTTP-01 challenges | Empty volume |
| `EXTRAS` | Optional features built into the image, separated by spaces: `metrics`, `s3`, `sentry` | Empty |
| `IMAGE_TAG` | Tag of the application image | `latest` |
| `WEB_CONCURRENCY`, `WEB_THREADS` | gunicorn processes, and threads in each | `2`, `4` |
| `WEB_TIMEOUT` | Seconds before a stuck gunicorn worker is restarted | `30` |
| `DEV_WEB_PORT`, `DEV_POSTGRES_PORT`, `DEV_REDIS_PORT` | Published development ports | `8000`, `5433`, `6380` |
