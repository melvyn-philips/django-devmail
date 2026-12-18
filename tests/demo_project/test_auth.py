"""Authentication workflow tests for the demo project."""

import pytest
from django.test import Client
from django.urls import reverse

from demo_project.factories import UserFactory

pytestmark = pytest.mark.django_db


def test_anonymous_homepage_shows_login_link_and_modal(client: Client) -> None:
    response = client.get(reverse("catalog:home"))

    html = response.content.decode()
    assert response.status_code == 200
    assert reverse("customers:login") in html
    assert 'x-ref="loginModal"' in html
    assert reverse("customers:logout") not in html


def test_user_can_login_and_sees_initials_logout_button(client: Client) -> None:
    user = UserFactory(first_name="Jane", last_name="Smith")

    login_response = client.post(
        reverse("customers:login"),
        {"username": user.username, "password": user.raw_password},
    )

    assert login_response.status_code == 302
    assert login_response["Location"] == reverse("catalog:home")

    home_response = client.get(reverse("catalog:home"))
    html = home_response.content.decode()
    assert home_response.context["user"].is_authenticated
    assert 'id="account-menu-btn"' in html
    assert ">JS<" in html
    assert reverse("customers:logout") in html


def test_initials_fall_back_to_username_when_names_are_blank(client: Client) -> None:
    user = UserFactory(username="melvyn", first_name="", last_name="")
    client.force_login(user)

    response = client.get(reverse("catalog:home"))

    html = response.content.decode()
    assert ">ME<" in html


def test_invalid_login_renders_errors_on_login_page(client: Client) -> None:
    user = UserFactory()

    response = client.post(
        reverse("customers:login"),
        {"username": user.username, "password": "wrong-password"},
    )

    html = response.content.decode()
    assert response.status_code == 200
    assert not response.context["user"].is_authenticated
    assert "form-errors" in html


def test_user_can_logout_via_post(client: Client) -> None:
    user = UserFactory()
    client.force_login(user)

    logout_response = client.post(reverse("customers:logout"))

    assert logout_response.status_code == 302
    assert logout_response["Location"] == reverse("catalog:home")

    home_response = client.get(reverse("catalog:home"))
    assert not home_response.context["user"].is_authenticated
