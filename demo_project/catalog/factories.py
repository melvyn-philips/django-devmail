import factory
from django.conf import settings
from django.utils.text import slugify
from django.utils.translation import get_language, to_locale
from faker import Faker

from catalog.models import Category, Product
from catalog.providers import MusicProvider

factory.Faker.add_provider(MusicProvider)

_LOCALE = to_locale(get_language() or settings.LANGUAGE_CODE)
_faker = Faker(_LOCALE)
_faker.add_provider(MusicProvider)


class CategoryFactory(factory.django.DjangoModelFactory):
    """Factory for :class:`catalog.models.Category`."""

    class Meta:
        model = Category
        django_get_or_create = ("slug",)

    name = factory.Faker("music_instrument_category", locale=_LOCALE)
    slug = factory.LazyAttribute(lambda obj: slugify(obj.name))
    parent = None
    description = factory.Faker("paragraph", locale=_LOCALE)
    is_active = True


class ProductFactory(factory.django.DjangoModelFactory):
    """Factory for :class:`catalog.models.Product`."""

    class Meta:
        model = Product

    category = factory.SubFactory(CategoryFactory)
    name = factory.LazyAttribute(
        lambda obj: _faker.music_instrument(category=obj.category.name)
    )
    sku = factory.Sequence(lambda n: f"ACME-{n + 1:05d}")
    slug = factory.LazyAttribute(lambda obj: slugify(f"{obj.name}-{obj.sku}"))
    description = factory.Faker("paragraph", nb_sentences=2, locale=_LOCALE)
    price = factory.Faker("pydecimal", left_digits=3, right_digits=2, positive=True)
    stock = factory.Faker("random_int", min=0, max=100)
    is_active = True
