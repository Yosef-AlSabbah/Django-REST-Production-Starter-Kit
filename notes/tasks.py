from celery import shared_task

from core.tasks import send_email

from .models import Note


@shared_task
def email_note(note_id: int) -> None:
    """
    Send a note to its owner.

    Tasks receive ids rather than objects, so that they work with current data.
    """
    note = Note.objects.select_related("owner").filter(pk=note_id).first()
    if note is None:  # Deleted since the task was queued
        return
    send_email.delay(note.title, note.body, [note.owner.email])
