"""Integration tests for the Django Maildir email backend."""

from email import policy
from email.parser import BytesParser
from pathlib import Path

from django.core.mail import EmailMessage
from django.core.mail import EmailMultiAlternatives
from django.core.mail import send_mail
from pytest_django.fixtures import Settings


def configure_maildir(settings: Settings, tmp_path: Path) -> Path:
    mail_root = tmp_path / "mail"
    settings.EMAIL_BACKEND = "django_devmail.mail.MaildirEmailBackend"
    settings.EMAIL_FILE_PATH = mail_root
    return mail_root


def read_message(maildir: Path) -> bytes:
    messages = list((maildir / "new").iterdir())
    assert len(messages) == 1
    return messages[0].read_bytes()


def test_send_mail_delivers_message_to_each_recipient(
    settings: Settings, tmp_path: Path
) -> None:
    mail_root = configure_maildir(settings, tmp_path)

    sent = send_mail(
        subject="Welcome",
        message="Your account is ready.",
        from_email="sender@example.test",
        recipient_list=["Alice@example.com", "bob@example.test"],
    )

    assert sent == 1
    for mailbox in ("aliceexamplecom", "bobexampletest"):
        maildir = mail_root / mailbox
        assert all((maildir / subdir).is_dir() for subdir in ("tmp", "new", "cur"))
        delivered = BytesParser(policy=policy.default).parsebytes(read_message(maildir))
        assert delivered["Subject"] == "Welcome"
        assert delivered["From"] == "sender@example.test"
        assert delivered.get_body().get_content().strip() == "Your account is ready."


def test_send_mail_delivers_to_cc_and_bcc_recipients(
    settings: Settings, tmp_path: Path
) -> None:
    mail_root = configure_maildir(settings, tmp_path)
    message = EmailMessage(
        subject="Welcome",
        body="Your account is ready.",
        from_email="sender@example.test",
        to=["Alice@example.com"],
        cc=["bob@example.test"],
        bcc=["carol@example.org"],
    )

    assert message.send() == 1

    for mailbox in ("aliceexamplecom", "bobexampletest", "carolexampleorg"):
        delivered = BytesParser(policy=policy.default).parsebytes(
            read_message(mail_root / mailbox)
        )
        assert delivered["Subject"] == "Welcome"
        assert delivered.get_body().get_content().strip() == "Your account is ready."
        assert "Bcc" not in delivered


def test_django_mail_api_returns_zero_when_message_has_no_recipients(
    settings: Settings, tmp_path: Path
) -> None:
    configure_maildir(settings, tmp_path)
    message = EmailMessage(
        subject="No recipient",
        body="Nothing to deliver.",
        from_email="sender@example.test",
    )

    assert message.send() == 0


def test_delivery_preserves_utf8_and_long_urls(
    settings: Settings, tmp_path: Path
) -> None:
    mail_root = configure_maildir(settings, tmp_path)
    url = f"https://example.test/{'a' * 1200}"

    assert send_mail(
        subject="Confirmação",
        message=f"Confirmação: {url}",
        from_email="sender@example.test",
        recipient_list=["person@example.test"],
    ) == 1

    payload = read_message(mail_root / "personexampletest")
    assert "Confirmação".encode() in payload
    assert url.encode() in payload
    assert b"\n" + url.encode() not in payload


def test_email_multi_alternatives_are_delivered(
    settings: Settings, tmp_path: Path
) -> None:
    mail_root = configure_maildir(settings, tmp_path)
    message = EmailMultiAlternatives(
        subject="Welcome",
        body="Plain text",
        from_email="sender@example.test",
        to=["person@example.test"],
    )
    message.attach_alternative("<p>HTML</p>", "text/html")

    assert message.send() == 1

    delivered = BytesParser(policy=policy.default).parsebytes(
        read_message(mail_root / "personexampletest")
    )
    assert delivered.get_body(preferencelist=("plain",)).get_content().strip() == (
        "Plain text"
    )
    assert delivered.get_body(preferencelist=("html",)).get_content().strip() == (
        "<p>HTML</p>"
    )
