"""Workflow tests for browsing and cleaning up development Maildirs."""

from datetime import UTC
from datetime import datetime
from email.message import EmailMessage
from email.utils import format_datetime
from pathlib import Path
from uuid import uuid4

import pytest
from django.test import Client
from django.urls import include
from django.urls import path
from pytest_django.fixtures import Settings

from django_devmail.store import INFO_SEPARATOR
from django_devmail.store import MaildirLayout

CONFIRM_URL = "https://example.test/accounts/confirm-email/abc123/"


class UrlConf:
    def __init__(self, urlpatterns: list[object]) -> None:
        self.urlpatterns = urlpatterns


def deliver(
    maildir: Path,
    *,
    subject: str,
    date: datetime,
    html: str | None = None,
    text: str | None = None,
    seen: bool = False,
) -> str:
    """Write a message the way a Maildir delivery agent or client would."""
    for subdir in ("tmp", "new", "cur"):
        (maildir / subdir).mkdir(parents=True, exist_ok=True)
    message = EmailMessage()
    message["From"] = "Devmail Sender <sender@example.test>"
    message["To"] = "grace.hopper@example.test"
    message["Subject"] = subject
    message["Date"] = format_datetime(date)
    if text is not None:
        message.set_content(text)
    if html is not None:
        if text is None:
            message.set_content(html, subtype="html")
        else:
            message.add_alternative(html, subtype="html")
    key = f"{int(date.timestamp())}.{uuid4().hex}"
    if seen:
        target = maildir / "cur" / f"{key}{INFO_SEPARATOR}2,S"
    else:
        target = maildir / "new" / key
    target.write_bytes(bytes(message))
    return key


def message_files(maildir: Path) -> dict[str, Path]:
    return {
        file.name.partition(INFO_SEPARATOR)[0]: file
        for subdir in ("new", "cur")
        for file in (maildir / subdir).iterdir()
    }


@pytest.fixture
def per_user_root(tmp_path: Path) -> Path:
    return tmp_path / "var" / "per-user"


@pytest.fixture
def flat_root(tmp_path: Path) -> Path:
    return tmp_path / "var" / "flat"


@pytest.fixture(autouse=True)
def mounted(settings: Settings, tmp_path: Path) -> None:
    settings.ROOT_URLCONF = UrlConf(
        [
            path(
                "per-user/",
                include("django_devmail.urls", namespace="per-user"),
                {
                    "root": tmp_path,
                    "path": "var/per-user",
                    "layout": MaildirLayout.PER_USER,
                },
            ),
            path(
                "flat/",
                include("django_devmail.urls", namespace="flat"),
                {"root": tmp_path, "path": "var/flat", "layout": MaildirLayout.FLAT},
            ),
        ]
    )


def test_missing_root_shows_empty_state(
    client: Client, per_user_root: Path, tmp_path: Path
) -> None:
    response = client.get("/per-user/")

    assert response.status_code == 200
    assert "No mail yet" in response.text
    assert ">var/per-user</code>" in response.text
    assert str(tmp_path) not in response.text
    assert "Per user" in response.text


def test_per_user_overview_opens_first_mailbox_and_lists_unread_counts(
    client: Client, per_user_root: Path
) -> None:
    now = datetime(2026, 12, 8, 12, tzinfo=UTC)
    deliver(per_user_root / "adalovelace", subject="Welcome", date=now, text="Hi")
    deliver(per_user_root / "gracehopper", subject="First", date=now, text="One")
    deliver(per_user_root / "gracehopper", subject="Second", date=now, text="Two")
    deliver(
        per_user_root / "gracehopper", subject="Seen", date=now, text="Three", seen=True
    )
    (per_user_root / "not-a-maildir").mkdir()

    response = client.get("/per-user/")
    assert response.status_code == 302
    assert response["Location"] == "/per-user/adalovelace/"

    response = client.get("/per-user/gracehopper/")
    assert response.status_code == 200
    mailboxes = {box.name: box for box in response.context["mailboxes"]}
    assert set(mailboxes) == {"adalovelace", "gracehopper"}
    assert mailboxes["gracehopper"].unread_count == 2
    assert mailboxes["gracehopper"].total_count == 3


def test_mailbox_lists_newest_first(client: Client, per_user_root: Path) -> None:
    maildir = per_user_root / "gracehopper"
    deliver(maildir, subject="Older", date=datetime(2026, 1, 1, tzinfo=UTC), text="")
    deliver(maildir, subject="Newer", date=datetime(2026, 6, 1, tzinfo=UTC), text="")

    response = client.get("/per-user/gracehopper/")

    subjects = [summary.subject for summary in response.context["page_obj"]]
    assert subjects == ["Newer", "Older"]


def test_mailboxes_are_labelled_with_recipient_address(
    client: Client, per_user_root: Path
) -> None:
    deliver(
        per_user_root / "gracehopperexampletest",
        subject="Hi",
        date=datetime(2026, 12, 8, tzinfo=UTC),
        text="Hi",
    )

    response = client.get("/per-user/gracehopperexampletest/")

    assert response.context["mailbox_address"] == "grace.hopper@example.test"
    assert ">grace.hopper@ex…</span>" in response.text
    assert (
        '<h1 class="mail-toolbar-title">grace.hopper@example.test</h1>'
        in response.text
    )


def test_opening_html_message_renders_it_with_clickable_links_and_marks_read(
    client: Client, per_user_root: Path
) -> None:
    maildir = per_user_root / "gracehopper"
    key = deliver(
        maildir,
        subject="Confirm your email",
        date=datetime(2026, 12, 8, tzinfo=UTC),
        text=f"Confirm: {CONFIRM_URL}",
        html=f'<html><head></head><body><a href="{CONFIRM_URL}">Confirm</a></body></html>',
    )

    response = client.get(f"/per-user/gracehopper/{key}/")

    assert response.status_code == 200
    assert "Confirm your email" in response.text
    assert "Devmail Sender" in response.text
    assert "srcdoc=" in response.text
    assert "&lt;base target=&quot;_blank&quot;&gt;" in response.text
    assert CONFIRM_URL in response.context["html"]
    seen_file = message_files(maildir)[key]
    assert seen_file.parent.name == "cur"
    assert seen_file.name == f"{key}{INFO_SEPARATOR}2,S"
    assert response.context["mailboxes"][0].unread_count == 0


def test_plain_text_message_is_shown_with_linked_urls(
    client: Client, flat_root: Path
) -> None:
    key = deliver(
        flat_root,
        subject="Reset",
        date=datetime(2026, 12, 8, tzinfo=UTC),
        text=f"Reset: {CONFIRM_URL}",
    )

    response = client.get(f"/flat/inbox/{key}/")

    assert response.status_code == 200
    assert "<iframe" not in response.text
    assert f'<a href="{CONFIRM_URL}"' in response.text


def test_batch_delete_removes_only_selected_messages(
    client: Client, per_user_root: Path
) -> None:
    maildir = per_user_root / "gracehopper"
    date = datetime(2026, 12, 8, tzinfo=UTC)
    first = deliver(maildir, subject="One", date=date, text="")
    second = deliver(maildir, subject="Two", date=date, text="", seen=True)
    kept = deliver(maildir, subject="Three", date=date, text="")

    response = client.post(
        "/per-user/gracehopper/actions/",
        {"action": "delete", "keys": [first, second], "page": 2},
    )

    assert response.status_code == 302
    assert response["Location"] == "/per-user/gracehopper/?page=2"
    assert set(message_files(maildir)) == {kept}


def test_batch_mark_unread_and_read(client: Client, per_user_root: Path) -> None:
    maildir = per_user_root / "gracehopper"
    date = datetime(2026, 12, 8, tzinfo=UTC)
    first = deliver(maildir, subject="One", date=date, text="", seen=True)
    second = deliver(maildir, subject="Two", date=date, text="")

    client.post(
        "/per-user/gracehopper/actions/",
        {"action": "mark-unread", "keys": [first]},
    )
    assert message_files(maildir)[first].name == f"{first}{INFO_SEPARATOR}2,"

    client.post(
        "/per-user/gracehopper/actions/",
        {"action": "mark-read", "keys": [first, second]},
    )
    files = message_files(maildir)
    assert {files[first].name, files[second].name} == {
        f"{first}{INFO_SEPARATOR}2,S",
        f"{second}{INFO_SEPARATOR}2,S",
    }


def test_stale_selection_is_rejected_without_touching_mail(
    client: Client, per_user_root: Path
) -> None:
    maildir = per_user_root / "gracehopper"
    key = deliver(
        maildir, subject="One", date=datetime(2026, 12, 8, tzinfo=UTC), text=""
    )

    response = client.post(
        "/per-user/gracehopper/actions/",
        {"action": "delete", "keys": [key, "vanished"]},
    )

    assert response.status_code == 400
    assert set(message_files(maildir)) == {key}


@pytest.mark.parametrize(
    "url",
    [
        "/per-user/nobody/",
        "/per-user/../",
        "/per-user/gracehopper/missing-key/",
        "/flat/gracehopper/",
    ],
)
def test_unknown_mailboxes_and_messages_are_not_found(
    client: Client, per_user_root: Path, flat_root: Path, url: str
) -> None:
    date = datetime(2026, 12, 8, tzinfo=UTC)
    deliver(per_user_root / "gracehopper", subject="One", date=date, text="")
    deliver(flat_root, subject="Flat", date=date, text="")

    assert client.get(url).status_code == 404


def test_mounts_link_within_their_own_namespace(
    client: Client, per_user_root: Path, flat_root: Path
) -> None:
    date = datetime(2026, 12, 8, tzinfo=UTC)
    deliver(per_user_root / "gracehopper", subject="Per user", date=date, text="")
    flat_key = deliver(flat_root, subject="Flat", date=date, text="")

    response = client.get("/flat/")
    assert response["Location"] == "/flat/inbox/"

    response = client.get("/flat/inbox/")
    assert f'href="/flat/inbox/{flat_key}/"' in response.text
    assert 'action="/flat/inbox/actions/"' in response.text
    assert "/per-user/" not in response.text
    assert "Flat" in response.text
