from celery import shared_task
from django.contrib.auth import get_user_model

from core.tasks import send_email


@shared_task
def email_summary(user_id: int) -> None:
    """
    Tell a user how many notes they have.

    Tasks receive ids rather than objects, so that they work with current data. The
    text holds nothing a user wrote: addresses may be unconfirmed, and anyone could
    otherwise send messages of their own to strangers.
    """
    user = get_user_model().objects.filter(pk=user_id).first()
    if user is None:  # Deleted since the task was queued
        return
    total = user.notes.count()
    archived = user.notes.filter(is_archived=True).count()
    send_email.delay(
        "Your notes", f"Notes: {total}\nArchived: {archived}\n", [user.email]
    )
