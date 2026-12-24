FROM python:3.13-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:$PATH"
WORKDIR /app

# Installs the locked dependencies. The environment lives outside /app so that
# mounting the source during development does not hide it.
FROM base AS builder
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_NO_CACHE=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never
RUN pip install --no-cache-dir uv==0.11.32
COPY pyproject.toml uv.lock ./
# Optional features to install, separated by spaces: metrics, s3, sentry
ARG EXTRAS=""
RUN uv sync --frozen --no-dev $(for name in $EXTRAS; do echo "--extra $name"; done)

FROM builder AS development
RUN uv sync --frozen --all-extras
COPY . .
EXPOSE 8000
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]

FROM base AS production
ENV DJANGO_SETTINGS_MODULE=core.settings.production
RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --no-create-home app \
    # Nothing is installed at run time, and pip bundles its own libraries.
    && pip uninstall --yes --root-user-action=ignore pip
COPY --from=builder /opt/venv /opt/venv
COPY . .
# Collecting static files needs settings that load, not real secrets. These
# values exist only while this instruction runs.
RUN SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(64))')" \
    POSTGRES_PASSWORD=unused-at-build-time \
    REDIS_PASSWORD=unused-at-build-time \
    ALLOWED_HOSTS=localhost \
    python manage.py collectstatic --noinput \
    && install -d -o app -g app /app/media
USER app
EXPOSE 8000
CMD ["gunicorn", "--config", "config/gunicorn.conf.py", "core.wsgi:application"]
