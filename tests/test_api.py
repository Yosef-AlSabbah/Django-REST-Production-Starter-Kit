import re

import pytest
from django.core.signals import got_request_exception
from django.urls import reverse
from drf_spectacular.drainage import GENERATOR_STATS
from drf_spectacular.generators import SchemaGenerator
from drf_spectacular.validation import validate_schema
from rest_framework.exceptions import Throttled

from core.exceptions import exception_handler


@pytest.mark.django_db
def test_errors_use_the_envelope_and_keep_the_challenge(api):
    response = api.get("/api/v1/auth/users/me/")

    assert response.status_code == 401
    assert response.json()["success"] is False
    assert response["WWW-Authenticate"].startswith("Bearer")


def test_throttled_responses_keep_retry_after():
    response = exception_handler(Throttled(wait=30), {})

    assert response.status_code == 429
    assert response["Retry-After"] == "30"


@pytest.mark.django_db
def test_no_content_responses_have_no_body(api, user):
    response = api.post("/api/v1/auth/users/reset_password/", {"email": user.email})

    assert response.status_code == 204
    assert response.content == b""


def test_unexpected_errors_reach_django(client, monkeypatch):
    def fail(*args, **kwargs):
        raise RuntimeError("internal detail")

    reported = []
    receiver = lambda sender, **kwargs: reported.append(sender)  # noqa: E731
    got_request_exception.connect(receiver)
    monkeypatch.setattr("core.views.reverse", fail)
    client.raise_request_exception = False

    response = client.get("/api/")

    assert reported
    assert response.status_code == 500
    assert response.json()["message"] == "Internal server error"


def test_unknown_api_addresses_answer_in_json(client):
    response = client.get("/api/v1/missing/")

    assert response.status_code == 404
    assert response.json() == {"success": False, "message": "Not found", "data": {}}


@pytest.mark.django_db
@pytest.mark.parametrize(
    "name", ["api-root", "schema", "swagger-ui", "redoc", "admin:login"]
)
def test_public_pages_render(client, name):
    assert client.get(reverse(name)).status_code == 200


def test_schema_is_valid_and_complete():
    GENERATOR_STATS.reset()

    schema = SchemaGenerator(api_version="v1").get_schema(public=True)

    validate_schema(schema)
    assert not GENERATOR_STATS, "drf-spectacular reported warnings"
    assert "/api/v1/auth/token/" in schema["paths"]


def test_schema_describes_the_envelope():
    schema = SchemaGenerator(api_version="v1").get_schema(public=True)

    responses = schema["paths"]["/api/v1/auth/users/me/"]["get"]["responses"]
    success = responses["200"]["content"]["application/json"]["schema"]

    assert set(success["properties"]) == {"success", "message", "data"}
    assert "default" in responses


@pytest.mark.parametrize("path", ["/api/docs/", "/api/redoc/"])
def test_documentation_pages_load_no_external_scripts(client, path):
    page = client.get(path).text

    assert "/static/drf_spectacular_sidecar/" in page
    assert not re.search(r'<script[^>]+src="(?:https?:)?//', page)
