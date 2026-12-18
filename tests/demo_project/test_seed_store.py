"""Workflow tests for the ``seed_store`` management command."""

import re
from io import StringIO

import factory.random
import pytest
from catalog.models import Category, Product
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import Client

pytestmark = pytest.mark.django_db

User = get_user_model()
CREDENTIALS = re.compile(r"^(?P<username>\S+) / (?P<password>[A-Za-z0-9]{24})$", re.M)


def seed(*args: str) -> str:
    out = StringIO()
    call_command("seed_store", *args, stdout=out)
    return out.getvalue()


def seed_with_fixed_randomness(*args: str) -> str:
    factory.random.reseed_random(1234)
    return seed(*args)


def test_creates_requested_products_spread_over_categories() -> None:
    output = seed("--count", "17", "--categories", "3")

    names = re.findall(r"^(.+): (\d+) products$", output, re.M)
    assert len(names) == 3
    counts = {name: int(amount) for name, amount in names}
    assert sum(counts.values()) == 17
    assert all(amount >= 1 for amount in counts.values())
    for name, amount in counts.items():
        assert Product.objects.filter(category__name=name).count() == amount


def test_default_run_creates_no_users_and_prints_no_credentials() -> None:
    users_before = User.objects.count()

    output = seed()

    assert User.objects.count() == users_before
    assert not CREDENTIALS.search(output)


def test_repeated_runs_do_not_collide() -> None:
    seed("--count", "5", "--categories", "2")
    seed("--count", "5", "--categories", "2")

    assert Category.objects.count() >= 2


def test_created_users_are_printed_with_working_passwords(client: Client) -> None:
    output = seed("--count", "2", "--categories", "1", "--create-users", "2")

    credentials = CREDENTIALS.findall(output)
    assert len(credentials) == 2
    for username, password in credentials:
        assert User.objects.get(username=username).check_password(password)
        assert client.login(username=username, password=password)


def test_username_clash_is_retried_until_quota_is_met() -> None:
    first = seed_with_fixed_randomness(
        "--count", "1", "--categories", "1", "--create-users", "1"
    )
    first_username = CREDENTIALS.search(first)["username"]

    second = seed_with_fixed_randomness(
        "--count", "1", "--categories", "1", "--create-users", "1"
    )

    second_username = CREDENTIALS.search(second)["username"]
    assert second_username != first_username
    assert User.objects.filter(username=first_username).count() == 1
    assert User.objects.filter(username=second_username).count() == 1


def test_gives_up_when_attempts_are_exhausted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seed_with_fixed_randomness(
        "--count", "1", "--categories", "1", "--create-users", "1"
    )
    monkeypatch.setattr(
        "catalog.management.commands.seed_store.MAX_USER_ATTEMPTS", 1
    )

    with pytest.raises(CommandError, match="Only 0 of 1 users created"):
        seed_with_fixed_randomness(
            "--count", "1", "--categories", "1", "--create-users", "1"
        )


@pytest.mark.parametrize(
    "args",
    [
        ("--categories", "0"),
        ("--count", "2", "--categories", "3"),
        ("--categories", "999"),
        ("--create-users", "-1"),
    ],
)
def test_invalid_arguments_are_rejected_without_creating_anything(
    args: tuple[str, ...],
) -> None:
    with pytest.raises(CommandError):
        seed(*args)

    assert not Product.objects.exists()
