import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = (
        "Create an administrator from DJANGO_SUPERUSER_USERNAME, "
        "DJANGO_SUPERUSER_EMAIL and DJANGO_SUPERUSER_PASSWORD. Does nothing "
        "when they are unset or the user already exists."
    )

    def handle(self, *args, **options):
        names = ("USERNAME", "EMAIL", "PASSWORD")
        values = {
            name.lower(): os.environ.get(f"DJANGO_SUPERUSER_{name}", "")
            for name in names
        }
        if not any(values.values()):
            self.stdout.write("No administrator requested.")
            return
        if not all(values.values()):
            raise CommandError(
                "Set all of "
                + ", ".join(f"DJANGO_SUPERUSER_{name}" for name in names)
                + ", or none of them."
            )

        User = get_user_model()
        if User.objects.filter(username=values["username"]).exists():
            self.stdout.write("The administrator already exists.")
            return
        try:
            validate_password(values["password"])
        except ValidationError as error:
            raise CommandError(" ".join(error.messages)) from error
        User.objects.create_superuser(**values)
        self.stdout.write(self.style.SUCCESS("Administrator created."))
