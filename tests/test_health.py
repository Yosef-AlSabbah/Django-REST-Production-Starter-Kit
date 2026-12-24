import pytest
from django.db import OperationalError
from django.test import Client

from core import health


def test_liveness_does_not_touch_the_database(client):
    # Without the django_db mark, any query fails the test.
    assert client.get("/health/live/").json() == {"status": "ok"}


@pytest.mark.django_db
def test_readiness_reports_each_service(client):
    response = client.get("/health/ready/")

    assert response.status_code == 200
    assert response.json()["checks"] == {"database": "ok", "cache": "ok"}


@pytest.mark.django_db
def test_readiness_fails_without_leaking_details(client, monkeypatch):
    def fail():
        raise OperationalError("password authentication failed")

    monkeypatch.setitem(health.CHECKS, "database", fail)

    response = client.get("/health/ready/")

    assert response.status_code == 503
    assert response.json()["checks"]["database"] == "unavailable"
    assert b"password" not in response.content


def test_probes_ignore_host_validation_and_the_https_redirect(settings):
    settings.SECURE_SSL_REDIRECT = True

    assert Client(HTTP_HOST="10.0.0.7").get("/health/live/").status_code == 200
