import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APIClient

PASSWORD = "correct-horse-battery-staple"


@pytest.fixture(autouse=True)
def clear_cache():
    """Keep throttle counters from leaking between tests."""
    cache.clear()


@pytest.fixture
def user(db):
    return get_user_model().objects.create_user("user@example.com", PASSWORD)


@pytest.fixture
def api():
    """Client without credentials."""
    return APIClient()


@pytest.fixture
def user_api(user):
    """Client authenticated as ``user``."""
    client = APIClient()
    client.force_authenticate(user)
    return client
