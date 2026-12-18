"""Back-in-stock subscription confirmation workflow of the demo catalog."""

from collections.abc import Iterator
from typing import Any

import pytest
from catalog.factories import ProductFactory
from catalog.models import StockSubscription
from django.core import mail
from django.test import Client
from django.urls import reverse
from pytest_django.fixtures import Settings

from demo_project.factories import UserFactory

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def in_memory_mailer(settings: Settings) -> Iterator[None]:
    """Capture mail in memory instead of writing to the demo Maildir."""
    mailers: dict[str, Any] = {
        "default": {"BACKEND": "django.core.mail.backends.locmem.EmailBackend"},
    }
    settings.MAILERS = mailers
    mail.outbox.clear()
    yield


def test_logged_in_user_receives_subscription_confirmation(client: Client) -> None:
    user = UserFactory(email="jane@example.com")
    product = ProductFactory(name="Out of Stock Cello", stock=0)
    client.force_login(user)

    response = client.post(reverse("catalog:notify", args=[product.slug]))

    assert response.status_code == 302
    assert response["Location"] == reverse("catalog:home")
    [message] = [m for m in mail.outbox if m.to == ["jane@example.com"]]
    assert product.name in message.subject
    assert product.name in message.body
    html, mimetype = message.alternatives[0]  # type: ignore[attr-defined]
    assert mimetype == "text/html"
    assert 'class="acme-brand-mark"' in html
    assert "background-color:#228be6" in html
    assert "Music for Life" in html


def test_anonymous_user_cannot_subscribe(client: Client) -> None:
    product = ProductFactory(stock=0)

    response = client.post(reverse("catalog:notify", args=[product.slug]))

    assert response.status_code == 302
    assert response["Location"].startswith(reverse("customers:login"))
    assert mail.outbox == []


def test_user_without_email_gets_no_confirmation(client: Client) -> None:
    user = UserFactory(email="")
    product = ProductFactory(stock=0)
    client.force_login(user)

    client.post(reverse("catalog:notify", args=[product.slug]))

    assert mail.outbox == []


def test_inactive_product_cannot_be_subscribed_to(client: Client) -> None:
    user = UserFactory()
    product = ProductFactory(stock=0, is_active=False)
    client.force_login(user)

    response = client.post(reverse("catalog:notify", args=[product.slug]))

    assert response.status_code == 404
    assert mail.outbox == []


def test_notify_button_only_shown_to_logged_in_users(client: Client) -> None:
    product = ProductFactory(stock=0)
    notify_url = reverse("catalog:notify", args=[product.slug])

    assert notify_url not in client.get(reverse("catalog:home")).content.decode()

    client.force_login(UserFactory())
    assert notify_url in client.get(reverse("catalog:home")).content.decode()


def test_subscribed_product_shows_confirmation_instead_of_button(
    client: Client,
) -> None:
    user = UserFactory()
    product = ProductFactory(stock=0)
    client.force_login(user)
    notify_url = reverse("catalog:notify", args=[product.slug])

    client.post(notify_url)

    html = client.get(reverse("catalog:home")).content.decode()
    assert "You will be notified" in html
    assert notify_url not in html


def test_subscription_is_per_user(client: Client) -> None:
    subscriber, other = UserFactory(), UserFactory()
    product = ProductFactory(stock=0)
    client.force_login(subscriber)
    client.post(reverse("catalog:notify", args=[product.slug]))

    client.force_login(other)
    html = client.get(reverse("catalog:home")).content.decode()

    assert reverse("catalog:notify", args=[product.slug]) in html
    assert "You will be notified" not in html


def test_repeated_subscription_sends_one_confirmation(client: Client) -> None:
    user = UserFactory(email="repeat@example.com")
    product = ProductFactory(stock=0)
    client.force_login(user)
    notify_url = reverse("catalog:notify", args=[product.slug])

    client.post(notify_url)
    client.post(notify_url)

    assert len([m for m in mail.outbox if m.to == ["repeat@example.com"]]) == 1
    assert StockSubscription.objects.filter(user=user, product=product).count() == 1


def test_header_logo_renders_from_shared_fragment(client: Client) -> None:
    html = client.get(reverse("catalog:home")).content.decode()

    assert 'class="acme-brand-mark"' in html
    assert "background-color:#228be6" not in html
