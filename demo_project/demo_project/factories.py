import factory
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils.translation import get_language, to_locale

User = get_user_model()
_LOCALE = to_locale(get_language() or settings.LANGUAGE_CODE)


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User

    username = factory.Faker('user_name', locale=_LOCALE)
    email = factory.Faker('email', locale=_LOCALE)
    first_name = factory.Faker('first_name', locale=_LOCALE)
    last_name = factory.Faker('last_name', locale=_LOCALE)
