from datetime import timedelta

import pytest
from django.contrib.sessions.models import Session
from django.utils import timezone
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

from core import tasks
from core.celery import app


def test_scheduled_tasks_are_registered():
    app.loader.import_default_modules()

    for entry in app.conf.beat_schedule.values():
        assert entry["task"] in app.tasks


def test_send_email(mailoutbox):
    tasks.send_email.delay("Subject", "Body", ["user@example.com"])

    assert mailoutbox[0].to == ["user@example.com"]


@pytest.mark.django_db
def test_clear_expired_sessions():
    now = timezone.now()
    Session.objects.create(session_key="old", expire_date=now - timedelta(days=1))
    Session.objects.create(session_key="new", expire_date=now + timedelta(days=1))

    tasks.clear_expired_sessions.delay()

    assert list(Session.objects.values_list("pk", flat=True)) == ["new"]


@pytest.mark.django_db
def test_flush_expired_tokens(user):
    now = timezone.now()
    for jti, days in (("old", -1), ("new", 1)):
        OutstandingToken.objects.create(
            user=user, jti=jti, token=jti, expires_at=now + timedelta(days=days)
        )

    tasks.flush_expired_tokens.delay()

    assert list(OutstandingToken.objects.values_list("jti", flat=True)) == ["new"]
