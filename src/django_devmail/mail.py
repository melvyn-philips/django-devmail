"""Local per-recipient Maildir email backend for hosts without outbound SMTP."""

import email.policy
import os
import tempfile
import time
from collections.abc import Sequence
from email.headerregistry import AddressHeader
from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.mail import EmailMessage
from django.core.mail import InvalidMailer
from django.core.mail.backends.base import BaseEmailBackend
from django.utils.encoding import force_str
from django.utils.text import slugify

_MAILDIR_POLICY = email.policy.default.clone(
    cte_type="8bit",
    max_line_length=0,
    utf8=True,
)
_MAILDIR_SUBDIRS = ("tmp", "new", "cur")


class MaildirEmailBackend(BaseEmailBackend):
    """Write outgoing emails into per-recipient Maildirs under ``file_path``.

    Each recipient receives an independent Maildir rooted at
    ``<file_path>/<slugify(addr_spec)>/{tmp,new,cur}`` so developers and
    operators on hosts without SMTP can inspect and grep messages directly.
    Messages are serialized with unwrapped 8-bit UTF-8 so confirmation and
    password-reset URLs are never split across lines, and delivered atomically
    via a temporary file in ``tmp/`` renamed into ``new/``.
    """

    alias: str | None

    def __init__(
        self,
        fail_silently: bool = False,
        file_path: os.PathLike[str] | str | None = None,
        *,
        alias: str | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(alias=alias, **kwargs)
        self.fail_silently = fail_silently
        self.file_path = self._resolve_root_path(file_path)

    def send_messages(self, email_messages: Sequence[EmailMessage]) -> int:
        """Deliver ``email_messages`` to recipient Maildirs and return sent count."""
        sent_count = 0
        for email_message in email_messages:
            if self._send_message(email_message):
                sent_count += 1
        return sent_count

    def _send_message(self, email_message: EmailMessage) -> bool:
        raw_recipients = email_message.recipients()
        if not raw_recipients:
            return False

        recipient_slugs = list(
            dict.fromkeys(self._recipient_slug(address) for address in raw_recipients)
        )
        payload = email_message.message(policy=_MAILDIR_POLICY).as_bytes()
        try:
            for recipient_slug in recipient_slugs:
                self._deliver(self.file_path / recipient_slug, payload)
        except OSError:
            if not self.fail_silently:
                raise
            return False
        return True

    @staticmethod
    def _recipient_slug(address: str) -> str:
        text = force_str(address)
        parsed = AddressHeader.value_parser(text)
        defects = {str(defect) for defect in parsed.all_defects}
        defects.discard("addr-spec local part with no domain")
        defects.discard("local-part contains non-ASCII characters)")
        if defects:
            joined = "; ".join(sorted(defects))
            raise ValueError(f"Invalid recipient address {text!r}: {joined}")

        mailboxes = parsed.all_mailboxes
        if len(mailboxes) != 1:
            raise ValueError(
                f"Invalid recipient address {text!r}: must be a single address"
            )

        slug = slugify(mailboxes[0].addr_spec)
        if not slug:
            raise ValueError(
                f"Recipient address {text!r} produces an empty Maildir slug"
            )
        return slug

    @staticmethod
    def _deliver(maildir_root: Path, payload: bytes) -> None:
        for subdir in _MAILDIR_SUBDIRS:
            (maildir_root / subdir).mkdir(parents=True, exist_ok=True)
        tmp_dir = maildir_root / "tmp"
        new_dir = maildir_root / "new"
        tmp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="wb",
                dir=tmp_dir,
                prefix=f"{time.time_ns()}.",
                delete=False,
            ) as tmp_file:
                tmp_path = Path(tmp_file.name)
                tmp_file.write(payload)
                tmp_file.flush()
            tmp_path.rename(new_dir / tmp_path.name)
        except BaseException:
            if tmp_path is not None:
                tmp_path.unlink(missing_ok=True)
            raise

    def _resolve_root_path(self, file_path: os.PathLike[str] | str | None) -> Path:
        configured = (
            file_path
            if file_path is not None
            else (
                getattr(settings, "EMAIL_FILE_PATH", None)
                if self.alias is None
                else None
            )
        )
        if configured is None:
            if self.alias is not None:
                raise InvalidMailer(
                    "OPTIONS must define 'file_path'.",
                    alias=self.alias,
                )
            raise ImproperlyConfigured(
                "The EMAIL_FILE_PATH setting or file_path argument must be set "
                "to use MaildirEmailBackend."
            )

        resolved = Path(configured).resolve()
        try:
            resolved.mkdir(parents=True, exist_ok=True)
        except FileExistsError as err:
            raise self._config_error(
                f"'file_path' is not a directory: {resolved}"
            ) from err
        except OSError as err:
            raise self._config_error(
                f"Could not create 'file_path': {resolved} ({err})"
            ) from err

        if not resolved.is_dir():
            raise self._config_error(f"'file_path' is not a directory: {resolved}")
        if not os.access(resolved, os.W_OK):
            raise self._config_error(f"'file_path' is not writable: {resolved}")
        return resolved

    def _config_error(self, message: str) -> ImproperlyConfigured:
        if self.alias is not None:
            return InvalidMailer(message, alias=self.alias)
        return ImproperlyConfigured(message)
