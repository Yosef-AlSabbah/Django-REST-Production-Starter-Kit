from typing import Any

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class LowercaseEmailField(models.EmailField):
    """
    Email address stored and compared in lowercase.

    Conversion also applies to lookups, so the unique constraint and login treat
    ``User@example.com`` and ``user@example.com`` as the same address.
    """

    def to_python(self, value: Any) -> Any:
        value = super().to_python(value)
        return value.lower() if isinstance(value, str) else value

    def get_prep_value(self, value: Any) -> Any:
        return self.to_python(super().get_prep_value(value))

    def pre_save(self, model_instance: models.Model, add: bool) -> Any:
        value = self.to_python(super().pre_save(model_instance, add))
        setattr(model_instance, self.attname, value)
        return value


class UserManager(BaseUserManager["User"]):
    def create_user(
        self, email: str, password: str | None = None, **fields: Any
    ) -> "User":
        if not email:
            raise ValueError("An email address is required.")
        user = self.model(email=email, **fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(
        self, email: str, password: str | None = None, **fields: Any
    ) -> "User":
        return self.create_user(
            email, password, **{**fields, "is_staff": True, "is_superuser": True}
        )


class User(AbstractUser):
    """
    Account identified by its email address.

    Add the fields your project needs here. Having an own model from the first
    migration makes that an ordinary change; replacing Django's model later is not.
    """

    username = None
    email = LowercaseEmailField(
        "email address",
        unique=True,
        error_messages={"unique": "A user with that email address already exists."},
    )
    awaiting_activation = models.BooleanField(
        default=False,
        help_text=(
            "The address has to be confirmed before the account becomes active. "
            "Clear this to keep the owner from activating the account by email."
        ),
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    def __str__(self) -> str:
        return self.email
