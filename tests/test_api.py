import pytest
from django.urls import reverse
from rest_framework.exceptions import Throttled

from core.exceptions import exception_handler


@pytest.mark.django_db
def test_errors_use_the_envelope_and_keep_the_challenge(api):
    response = api.get("/api/auth/users/me/")

    assert response.status_code == 401
    assert response.json()["success"] is False
    assert response["WWW-Authenticate"].startswith("Bearer")


def test_throttled_responses_keep_retry_after():
    response = exception_handler(Throttled(wait=30), {})

    assert response.status_code == 429
    assert response["Retry-After"] == "30"


@pytest.mark.django_db
def test_no_content_responses_have_no_body(api, user):
    response = api.post("/api/auth/users/reset_password/", {"email": user.email})

    assert response.status_code == 204
    assert response.content == b""


@pytest.mark.parametrize("name", ["schema", "swagger-ui", "redoc", "admin:login"])
@pytest.mark.django_db
def test_public_pages_render(client, name):
    assert client.get(reverse(name)).status_code == 200
