# Django REST Production Starter Kit

[![CI](https://github.com/Yosef-AlSabbah/Django-REST-Production-Starter-Kit/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/Yosef-AlSabbah/Django-REST-Production-Starter-Kit/actions/workflows/ci.yml)
[![Python 3.13+](https://img.shields.io/badge/python-3.13%2B-blue)](pyproject.toml)
[![Django 5.2 LTS](https://img.shields.io/badge/django-5.2%20LTS-0c4b33)](https://docs.djangoproject.com/en/5.2/)
[![License: MIT](https://img.shields.io/badge/license-MIT-lightgrey)](LICENSE)

A project template for REST APIs built with Django REST Framework, PostgreSQL,
Redis, Celery and nginx. It starts with one command, and its production settings
refuse to run with unsafe values.

## What you get

| Area | Included |
| --- | --- |
| API | Django 5.2 LTS, Django REST Framework, versioned routes, request limits, one response format for results and errors, and an OpenAPI schema that describes it |
| Example | A small notes app with tests that shows ownership, filtering, search, pagination and a background task; one option removes it |
| Accounts | Custom user model with email login, JWT access and refresh tokens with rotation and logout, registration, optional email confirmation, password reset |
| Background work | Celery worker and scheduler, with working maintenance tasks |
| Configuration | Typed environment variables; production reports every missing or placeholder secret and stops |
| Containers | One multi-stage image, unprivileged user, HTTPS in nginx, migrations run once per deployment |
| Operations | Separate liveness and readiness checks, JSON logs with a request id that follows a request into its tasks |
| Optional | [Error tracking, Prometheus metrics and S3-compatible storage](docs/optional-features.md), installed only when used |
| Quality | pytest, Ruff, pre-commit, and CI that starts both stacks and scans the image |

Consider something else if you need server-rendered pages, a front end in the same
repository, or a Kubernetes setup. This template covers none of them.

## Quick start

You need Docker with the Compose plugin, and Make.

```bash
make up
```

This builds the image, starts PostgreSQL, Redis, the API and a worker, and applies
the migrations. No configuration is needed for development. Then create an
administrator:

```bash
make superuser
```

| Address | Content |
| --- | --- |
| <http://localhost:8000/api/docs/> | Swagger UI |
| <http://localhost:8000/api/redoc/> | ReDoc |
| <http://localhost:8000/admin/> | Admin site |

Python code reloads when it changes, in the API and in the worker. Emails are
printed in the logs (`make logs`). The repository also opens as a dev container in
editors that support it.

## After "Use this template"

1. Create your repository with
   [Use this template](https://github.com/Yosef-AlSabbah/Django-REST-Production-Starter-Kit/generate)
   and clone it.
2. Name your project:

   ```bash
   python3 scripts/init_project.py "Order Service" --remove-example
   ```

   This sets the name everywhere and replaces the files that describe the template.
   Leave out `--remove-example` to keep the notes app as a reference. See
   [Using the template](docs/using-the-template.md) for the details.
3. Review the changes with `git diff`, add your license, and commit.
4. Run `make up` and `make test`.

## Project layout

```text
accounts/             User model, login, registration and password reset
core/                 Project package
  settings/           base, development, test and production settings
    config.py         Environment variables and production safety checks
  health.py           Liveness and readiness checks
  observability.py    Request ids and structured logs
  tasks.py            Shared Celery tasks
  urls.py             Routes
config/               gunicorn and nginx configuration
notes/                Example app
scripts/              Project name, release, certificate and backup scripts
tests/                Test suite
docs/                 Guides
Dockerfile            Development and production images
docker-compose.dev.yml
docker-compose.yml    Production stack
```

## Configuration

Settings come from environment variables, or from `.env` in production. The most
important ones are below; [docs/configuration.md](docs/configuration.md) lists all.

| Variable | Purpose | Default |
| --- | --- | --- |
| `PROJECT_NAME` | Name shown in the API documentation and admin | `Django REST Starter` |
| `PROJECT_SLUG` | Prefix for containers, volumes and cache keys | `django-rest-starter` |
| `SECRET_KEY` | Signs sessions and tokens | None; required |
| `ALLOWED_HOSTS` | Hosts the API serves | None; required |
| `CORS_ALLOWED_ORIGINS` | Browser applications allowed to call the API | None |
| `POSTGRES_PASSWORD` | Database password | None; required |
| `REDIS_PASSWORD` | Redis password | None; required |
| `EMAIL_HOST` | SMTP server | `localhost` |
| `FRONTEND_URL` | Front end that emails link to | Host of the request |

## API

| Route | Purpose |
| --- | --- |
| `POST /api/v1/auth/users/` | Register |
| `GET`, `PATCH`, `DELETE /api/v1/auth/users/me/` | Read, change or delete the own account |
| `POST /api/v1/auth/token/` | Log in |
| `POST /api/v1/auth/token/refresh/` | Get new tokens |
| `POST /api/v1/auth/token/blacklist/` | Log out |
| `POST /api/v1/auth/users/reset_password/` | Request a password reset |
| `GET /api/schema/` | OpenAPI schema |

Every response has the same shape. Lists add `meta.pagination`, and errors add
`errors` where there are details:

```json
{"success": true, "message": "Operation successful", "data": {}}
```

## Adding an app

1. Create it: `docker compose -f docker-compose.dev.yml exec web python manage.py startapp orders`
2. Add `"orders"` to `LOCAL_APPS` in `core/settings/base.py`.
3. Write the models, serializers and views, then add the routes to `v1` in `core/urls.py`.
4. Run `make migrations` and `make migrate`.
5. Add tests under `tests/` and run `make test`.

The `notes` app shows each of these steps. Celery finds tasks in `orders/tasks.py` by
itself.

## Commands

Run `make` to list all commands.

| Command | Action |
| --- | --- |
| `make up` / `make down` | Start or stop the development stack |
| `make logs` / `make shell` | Follow the logs, or open a shell in the API container |
| `make migrations` / `make migrate` | Create or apply migrations |
| `make superuser` | Create an administrator |
| `make test` | Run the tests |
| `make lint` / `make format` | Check or fix the style |
| `make schema` | Write the OpenAPI schema to `openapi.yml` |
| `make env` | Create `.env` with random secrets |
| `make prod-up` / `make prod-down` | Start or stop the production stack |
| `make backup` | Back up the production database and uploads |

## Testing

`make test` runs pytest in the development container against PostgreSQL. Redis and
Celery are replaced with in-process versions. For one test, or for coverage:

```bash
docker compose -f docker-compose.dev.yml exec web pytest tests/test_auth.py --cov
```

## Deployment

```bash
make env
```

Edit `.env`: set `ALLOWED_HOSTS`, `FRONTEND_URL` and the email server. Then:

```bash
make prod-up
```

The stack answers on ports 80 and 443, with a self-signed certificate until you provide
one. The [deployment guide](docs/deployment.md) covers free certificates from Let's
Encrypt, updates, backups, other proxies and other platforms.

## Security notes

- Production does not start with missing, short or placeholder secrets, or with
  `ALLOWED_HOSTS=*`.
- No administrator is created unless you set `DJANGO_SUPERUSER_EMAIL` and
  `DJANGO_SUPERUSER_PASSWORD`.
- Registration is open to everyone. Set `REQUIRE_EMAIL_ACTIVATION=True` to have
  addresses confirmed, or restrict `user_create` in the `PERMISSIONS` of djoser.
- Login, registration and password reset are limited to 10 attempts per minute and
  client address.
- An access token works until it expires, 15 minutes by default, even after logout.
  Logout revokes the refresh token. Changing the password ends every session.
- HTTPS is enforced. HSTS starts at one hour; raise `SECURE_HSTS_SECONDS` once you
  are sure that everything works over HTTPS.
- If another proxy sits in front of nginx, make sure `X-Forwarded-Proto` still
  reflects the client's connection.

Report vulnerabilities as described in [SECURITY.md](SECURITY.md).

## Roadmap

- Static type checking with django-stubs
- Two-factor authentication
- Updates without interrupted requests on a single server
- A Kubernetes example

## Contributing

Contributions are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) explains the setup and
the checks; [SUPPORT.md](SUPPORT.md) says where to ask questions.

## License

[MIT](LICENSE). Projects made from this template can use any license, provided the
copyright notice is kept with the parts that come from it.
