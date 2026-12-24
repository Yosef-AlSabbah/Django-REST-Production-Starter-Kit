"""Maintenance and delivery tasks shared by the whole project."""

import smtplib

from celery import shared_task
from django.core.mail import send_mail
from django.core.management import call_command


@shared_task(
    autoretry_for=(smtplib.SMTPException, OSError),
    retry_backoff=30,
    retry_backoff_max=600,
    max_retries=5,
)
def send_email(
    subject: str,
    message: str,
    recipient_list: list[str],
    from_email: str | None = None,
    html_message: str | None = None,
) -> int:
    """Send an email and return the number of messages delivered."""
    return send_mail(
        subject=subject,
        message=message,
        from_email=from_email,
        recipient_list=recipient_list,
        html_message=html_message,
    )


@shared_task
def clear_expired_sessions() -> None:
    """Delete expired sessions from the database."""
    call_command("clearsessions")


@shared_task
def flush_expired_tokens() -> None:
    """Delete refresh tokens that have expired from the blacklist tables."""
    call_command("flushexpiredtokens")
