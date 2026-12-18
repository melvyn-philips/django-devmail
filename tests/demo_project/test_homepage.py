"""Homepage behaviour of the demo catalog."""

import pytest
from catalog.factories import CategoryFactory, ProductFactory
from django.test import Client
from django.urls import reverse

pytestmark = pytest.mark.django_db

FALLBACK_IMAGE = "catalog/img/no-image.png"


def test_product_without_image_renders_fallback_on_homepage(client: Client) -> None:
    product = ProductFactory(name="Imageless Lute", picture=None)

    response = client.get(reverse("catalog:home"))

    html = response.content.decode()
    assert response.status_code == 200
    assert product.name in html
    assert FALLBACK_IMAGE in html


def test_homepage_renders_at_most_nine_products(client: Client) -> None:
    category = CategoryFactory()
    ProductFactory.create_batch(12, category=category)

    response = client.get(reverse("catalog:home"))

    assert len(response.context["products"]) == 9
    assert response.content.decode().count('class="product-card"') == 9


def test_inactive_products_are_not_listed(client: Client) -> None:
    hidden = ProductFactory(name="Hidden Theremin", is_active=False)
    shown = ProductFactory(name="Visible Cello", is_active=True)

    response = client.get(reverse("catalog:home"))

    html = response.content.decode()
    assert shown.name in html
    assert hidden.name not in html
