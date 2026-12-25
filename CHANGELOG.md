# Changelog

Notable changes to the template are recorded here, in the format of
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Entries marked **Security** are
worth applying to projects already made from the template.

## Unreleased

## 1.0.0 - 2026-12-25

### Security

- The production image no longer creates an administrator with a known password. If you
  deployed an earlier version, change the password of the `admin` user.
- Production refuses to start with missing or placeholder secrets, or with
  `ALLOWED_HOSTS=*`.
- `.env` is no longer copied into images. If you published an image built from an earlier
  version, replace every secret it contained.
- PostgreSQL and Redis are no longer published by the production stack.
- Only accounts that wait for their first confirmation, or for that of a new address, can
  be activated by email. An account that staff deactivated stays inactive.
- The user endpoints give access to one's own account only, also for staff. Other
  accounts are managed in the admin.
- The admin login and requests that ask for the current password have the same limit as
  other logins.
- The documentation pages load their scripts from the project itself.

### Added

- A deployment guide, and scripts for backups, restores and Let's Encrypt certificates
- A dev container
- JSON logs, and request ids that appear in responses, logs and tasks
- Optional error tracking, Prometheus metrics and S3-compatible storage
- `scripts/init_project.py`, which names a new project and removes template files
- An example app, `notes`
- A custom user model with email login, in place of Django's
- Versioned routes under `/api/v1/`
- Request limits, stricter for login, registration and password reset
- Optional confirmation of email addresses, and `FRONTEND_URL` for links in emails
- An OpenAPI schema that describes the response format
- HTTPS in nginx, with a self-signed certificate until one is provided
- A release service that runs migrations once per deployment
- A Celery scheduler, with tasks that clear expired sessions and tokens
- Liveness and readiness checks at `/health/live/` and `/health/ready/`
- Logout, by revoking a refresh token
- `make env`, which creates `.env` with random secrets
- A test suite, continuous integration, vulnerability scanning and pre-commit hooks
- CodeQL analysis, and a review of the dependencies a pull request adds
- Community files, a configuration reference and a guide to using the template

### Changed

- Authentication routes moved from `/api/auth/` to `/api/v1/auth/`.
- Account emails are sent by the worker.
- Changing a password ends every session of the user.
- Names are neutral and come from `PROJECT_NAME` and `PROJECT_SLUG`.
- Development and production are built from one `Dockerfile`.
- `POSTGRES_NAME` is now `POSTGRES_DB`.
- Access tokens last 15 minutes instead of 60.
- Dependencies are updated within the Django 5.2 LTS series.
- Images use Python 3.14 and PostgreSQL 18. PostgreSQL 18 does not read the data of an
  earlier version: make a backup first, and restore it into the new version.
- Ruff replaces Black, isort and flake8.

### Fixed

- Unexpected exceptions were turned into ordinary responses, which hid them from error
  tracking and from transaction rollback.
- Production could not connect to PostgreSQL because of an invalid isolation level.
- Copying `.env.example` to `.env` stopped the project from starting.
- No Celery task was registered.
- Password reset emails could not be sent.
- Users could not delete their account.
- `204` responses had a body, and errors lost their `WWW-Authenticate` and
  `Retry-After` headers.

### Removed

- The `/health/` route, tasks that did nothing, the unused uWSGI configuration, and
  unused dependencies
