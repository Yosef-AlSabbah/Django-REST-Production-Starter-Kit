import json

import pytest
from django.test import Client, override_settings

from core.settings import config
from core.settings.config import OPTIONAL_FEATURES, Settings

from .test_config import SAFE, run_production

pytest.importorskip("prometheus_client")
pytest.importorskip("storages")
pytest.importorskip("sentry_sdk")


def evaluate(expression, **env):
    code = f"import django; django.setup(); {expression}"
    result = run_production("-c", code, **{**SAFE, **env})
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


def test_nothing_optional_is_loaded_by_default():
    modules = [module for _, module in OPTIONAL_FEATURES.values()]

    output = evaluate(f"import sys; print([m for m in {modules} if m in sys.modules])")

    assert output == "[]"


def test_a_missing_extra_is_reported(monkeypatch):
    monkeypatch.setattr(config, "find_spec", lambda name: None)

    problems = Settings(_env_file=None, METRICS_ENABLED=True).production_problems()

    assert any('"metrics" extra' in problem for problem in problems)


def test_uploads_go_to_s3_with_signed_addresses():
    url = evaluate(
        "from django.core.files.storage import default_storage as s;"
        "print(s.url('report.pdf'))",
        S3_BUCKET_NAME="uploads",
        S3_ENDPOINT_URL="https://s3.example.com",
        S3_ACCESS_KEY_ID="key",
        S3_SECRET_ACCESS_KEY="secret",
    )

    assert url.startswith("https://s3.example.com/uploads/report.pdf?")
    assert "Signature=" in url


REPORTED = """
import json, sentry_sdk
from unittest import mock

events = []
sentry_sdk.get_client().options["before_send"] = lambda e, h: events.append(e)
{code}
print(json.dumps(events, default=str))
"""


def reported_events(code):
    script = REPORTED.format(code=code)
    output = evaluate(
        f"exec({script!r})",
        ALLOWED_HOSTS="testserver",
        SENTRY_DSN="http://key@127.0.0.1:9/1",
        THROTTLE_ANON="",
        THROTTLE_USER="",
        THROTTLE_AUTH="",
    )
    return json.loads(output.splitlines()[-1]), output


def test_errors_are_reported_without_personal_data():
    # Through the WSGI application, where the SDK reads the request.
    events, output = reported_events("""
import io
from django.test import RequestFactory
from core.wsgi import application

environ = RequestFactory(headers={
    "X-Forwarded-Proto": "https", "X-Forwarded-For": "203.0.113.9",
    "X-Real-IP": "203.0.113.9", "Cookie": "a=cookie-value",
}).post(
    "/api/v1/auth/users/?ref=query-value",
    {"email": "person@example.com", "password": "body-value"},
    content_type="application/json",
).environ
with mock.patch("accounts.views.UserViewSet.create", side_effect=RuntimeError("bug")):
    list(application(environ, lambda *args: None))
""")

    assert events[0]["exception"]["values"][-1]["value"] == "bug"
    assert events[0]["request"]["method"] == "POST"
    for value in (
        "person@example.com",
        "body-value",
        "query-value",
        "cookie-value",
        "203.0.113.9",
    ):
        assert value not in output


def test_failed_tasks_are_reported_without_their_arguments():
    events, output = reported_events("""
from core.tasks import send_email

with mock.patch("core.tasks.send_mail", side_effect=RuntimeError("bug")):
    send_email.apply(args=("Subject", "secret-link", ["person@example.com"]))
""")

    assert events[0]["extra"]["celery-job"]["task_name"] == "core.tasks.send_email"
    assert "secret-link" not in output
    assert "person@example.com" not in output


@pytest.fixture
def metrics_client(settings):
    middleware = ["core.metrics.MetricsMiddleware", *settings.MIDDLEWARE]
    with override_settings(MIDDLEWARE=middleware):
        yield Client()


def test_metrics_count_requests_by_route(metrics_client):
    metrics_client.get("/api/")
    metrics_client.get("/api/v1/missing/1/")

    # Prometheus calls the container by its service name.
    text = metrics_client.get("/metrics", headers={"Host": "web:8000"}).text

    assert 'http_requests_total{method="GET",route="api/",status="200"}' in text
    assert "missing" not in text
