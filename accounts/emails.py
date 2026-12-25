"""
Account emails, sent by the worker.

Sending in the background keeps responses fast when the mail server is slow, and
stops the response time from revealing whether an address has an account.
"""

from typing import Any

from djoser import email

from core.tasks import send_email


class QueuedEmail:
    """Render the message now and hand it to Celery instead of sending it."""

    def send(self, to: list[str], **kwargs: Any) -> None:
        self.render()
        send_email.delay(
            subject=self.subject,
            message=self.body,
            recipient_list=list(to),
            html_message=self.html,
        )


class ActivationEmail(QueuedEmail, email.ActivationEmail):
    pass


class PasswordResetEmail(QueuedEmail, email.PasswordResetEmail):
    pass


class PasswordChangedEmail(QueuedEmail, email.PasswordChangedConfirmationEmail):
    pass
