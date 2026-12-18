import secrets
import string
from typing import cast

import factory
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import UserManager
from django.utils.translation import get_language, to_locale

User = get_user_model()
_LOCALE = to_locale(get_language() or settings.LANGUAGE_CODE)
_PASSWORD_ALPHABET = string.ascii_letters + string.digits
_PASSWORD_LENGTH = 24


def generate_password() -> str:
    """Return a random alphanumeric password usable for logging in."""
    return "".join(secrets.choice(_PASSWORD_ALPHABET) for _ in range(_PASSWORD_LENGTH))


class UserFactory(factory.django.DjangoModelFactory):
    """Factory for users with a hashed, known password.

    The plain-text password is kept on the created instance as
    ``raw_password`` so callers can report it.
    """

    class Meta:
        model = User

    username = factory.Faker('user_name', locale=_LOCALE)
    email = factory.Faker('email', locale=_LOCALE)
    first_name = factory.Faker('first_name', locale=_LOCALE)
    last_name = factory.Faker('last_name', locale=_LOCALE)
    password = factory.LazyFunction(generate_password)

    @classmethod
    def _create(cls, model_class: type[User], *args, **kwargs):  # type: ignore[method-overriding]
        raw_password = kwargs["password"]
        manager = cast(UserManager, model_class._default_manager)
        user = manager.create_user(*args, **kwargs)
        user.raw_password = raw_password
        return user
