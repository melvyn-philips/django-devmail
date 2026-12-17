"""Read and maintain local Maildir folders for the development mail browser.

The store implements the small subset of the Maildir convention needed to
inspect mail delivered by local development backends: messages live in
``new/`` (never seen) or ``cur/`` (seen by a client), and the part of the file
name after the info separator carries flags such as ``S`` (seen).

:mod:`mailbox` is not used because its flag API leaves messages in ``new/``
and moving them to ``cur/`` would rewrite the message content.
"""
from __future__ import annotations


import email.policy
import os
from collections.abc import Collection
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC
from datetime import datetime
from email.headerregistry import DateHeader
from email.message import EmailMessage
from email.parser import BytesHeaderParser
from email.parser import BytesParser
from email.utils import getaddresses
from email.utils import parseaddr
from enum import StrEnum
from pathlib import Path
from typing import cast

from django.utils.text import slugify

#: Separator between unique name and info; ``:`` is not valid on Windows.
INFO_SEPARATOR = "!" if os.name == "nt" else ":"
FLAT_MAILBOX_NAME = "inbox"
_SEEN_FLAG = "S"
_FLAGS_PREFIX = "2,"


class MaildirLayout(StrEnum):
    """How mailboxes are arranged below the configured root directory."""

    #: The root itself is a single Maildir, exposed as :data:`FLAT_MAILBOX_NAME`.
    FLAT = "flat"
    #: Every child directory of the root is a Maildir, one per recipient.
    PER_USER = "per-user"


class MailboxNotFound(LookupError):
    """Raised when a mailbox name does not refer to a Maildir below the root."""


class MessageNotFound(LookupError):
    """Raised when a message key does not exist in the mailbox."""


@dataclass(frozen=True)
class MailboxSummary:
    name: str
    #: The recipient address the mailbox was delivered for, or ``name`` when no
    #: message reveals it (the directory name is a lossy slug of the address).
    address: str
    unread_count: int
    total_count: int


@dataclass(frozen=True)
class MessageSummary:
    key: str
    subject: str
    sender_name: str
    sender_address: str
    to: str
    date: datetime
    unread: bool


@dataclass(frozen=True)
class MessageDetail:
    summary: MessageSummary
    cc: str
    html: str | None
    text: str | None


@dataclass(frozen=True)
class _Entry:
    """A message file and the Maildir state encoded in its location and name."""

    path: Path
    key: str
    flags: str

    @classmethod
    def from_path(cls, path: Path) -> _Entry:
        key, _separator, info = path.name.partition(INFO_SEPARATOR)
        flags = (
            info.removeprefix(_FLAGS_PREFIX) if info.startswith(_FLAGS_PREFIX) else ""
        )
        return cls(path=path, key=key, flags=flags)

    @property
    def unread(self) -> bool:
        return self.path.parent.name == "new" or _SEEN_FLAG not in self.flags


class _Maildir:
    """A single Maildir directory with ``new/`` and ``cur/`` subdirectories."""

    def __init__(self, path: Path) -> None:
        self.path = path

    @staticmethod
    def is_maildir(path: Path) -> bool:
        return all((path / subdir).is_dir() for subdir in ("new", "cur", "tmp"))

    def entries(self) -> Iterator[_Entry]:
        for subdir in ("new", "cur"):
            for path in (self.path / subdir).iterdir():
                if path.is_file() and not path.name.startswith("."):
                    yield _Entry.from_path(path)

    def entry(self, key: str) -> _Entry:
        for entry in self.entries():
            if entry.key == key:
                return entry
        raise MessageNotFound(key)

    def set_flags(self, entry: _Entry, flags: str) -> None:
        """Move ``entry`` to ``cur/`` with exactly ``flags``, as Maildir clients do."""
        info = _FLAGS_PREFIX + "".join(sorted(set(flags)))
        target = self.path / "cur" / f"{entry.key}{INFO_SEPARATOR}{info}"
        if target != entry.path:
            entry.path.rename(target)


class MailStore:
    """Service for browsing and cleaning up Maildirs below a root directory.

    Mailbox names and message keys arrive from URLs. They are only ever matched
    against names found by listing the root, so they cannot address files
    outside it.
    """

    def __init__(self, root: Path, layout: MaildirLayout) -> None:
        self.root = root
        self.layout = layout

    def mailboxes(self) -> list[MailboxSummary]:
        """Summarise every mailbox; a missing root simply has no mailboxes."""
        summaries = []
        for name, maildir in self._maildirs():
            entries = list(maildir.entries())
            summaries.append(
                MailboxSummary(
                    name=name,
                    address=self._address(name, entries),
                    unread_count=sum(entry.unread for entry in entries),
                    total_count=len(entries),
                )
            )
        return summaries

    def keys(self, mailbox: str) -> list[str]:
        return [entry.key for entry in self._maildir(mailbox).entries()]

    def summaries(self, mailbox: str) -> list[MessageSummary]:
        """Return message summaries, newest first, parsing headers only."""
        summaries = [
            self._summarise(entry, self._read_headers(entry.path))
            for entry in self._maildir(mailbox).entries()
        ]
        return sorted(summaries, key=lambda summary: summary.date, reverse=True)

    def message(self, mailbox: str, key: str) -> MessageDetail:
        """Parse a full message, preferring its HTML body over plain text."""
        entry = self._maildir(mailbox).entry(key)
        with entry.path.open("rb") as message_file:
            message = cast(
                EmailMessage,
                BytesParser(policy=email.policy.default).parse(message_file),
            )
        html_part = message.get_body(preferencelist=("html",))
        text_part = message.get_body(preferencelist=("plain",))
        return MessageDetail(
            summary=self._summarise(entry, message),
            cc=str(message.get("Cc", "")),
            html=html_part.get_content() if html_part is not None else None,
            text=text_part.get_content() if text_part is not None else None,
        )

    def mark_read(self, mailbox: str, keys: Collection[str]) -> None:
        maildir = self._maildir(mailbox)
        for entry in self._selected(maildir, keys):
            maildir.set_flags(entry, entry.flags + _SEEN_FLAG)

    def mark_unread(self, mailbox: str, keys: Collection[str]) -> None:
        maildir = self._maildir(mailbox)
        for entry in self._selected(maildir, keys):
            maildir.set_flags(entry, entry.flags.replace(_SEEN_FLAG, ""))

    def delete(self, mailbox: str, keys: Collection[str]) -> None:
        for entry in self._selected(self._maildir(mailbox), keys):
            entry.path.unlink(missing_ok=True)

    def _maildirs(self) -> Iterator[tuple[str, _Maildir]]:
        if not self.root.is_dir():
            return
        if self.layout is MaildirLayout.FLAT:
            if _Maildir.is_maildir(self.root):
                yield FLAT_MAILBOX_NAME, _Maildir(self.root)
            return
        for path in sorted(self.root.iterdir()):
            if _Maildir.is_maildir(path):
                yield path.name, _Maildir(path)

    def _maildir(self, mailbox: str) -> _Maildir:
        for name, maildir in self._maildirs():
            if name == mailbox:
                return maildir
        raise MailboxNotFound(mailbox)

    def _address(self, name: str, entries: list[_Entry]) -> str:
        """Recover the recipient address whose slug is the per-user mailbox name."""
        if self.layout is MaildirLayout.PER_USER:
            for entry in entries:
                headers = self._read_headers(entry.path)
                recipients = getaddresses(
                    [str(headers.get("To", "")), str(headers.get("Cc", ""))]
                )
                for _display_name, address in recipients:
                    if address and slugify(address) == name:
                        return address
        return name

    @staticmethod
    def _selected(maildir: _Maildir, keys: Collection[str]) -> list[_Entry]:
        return [entry for entry in maildir.entries() if entry.key in keys]

    @staticmethod
    def _read_headers(path: Path) -> EmailMessage:
        with path.open("rb") as message_file:
            return cast(
                EmailMessage,
                BytesHeaderParser(policy=email.policy.default).parse(message_file),
            )

    @staticmethod
    def _summarise(entry: _Entry, message: EmailMessage) -> MessageSummary:
        sender_name, sender_address = parseaddr(str(message.get("From", "")))
        return MessageSummary(
            key=entry.key,
            subject=str(message.get("Subject", "")),
            sender_name=sender_name or sender_address,
            sender_address=sender_address,
            to=str(message.get("To", "")),
            date=_message_date(entry.path, message),
            unread=entry.unread,
        )


def _message_date(path: Path, message: EmailMessage) -> datetime:
    """Use the ``Date`` header, falling back to delivery time when unusable."""
    date_header = message.get("Date")
    header_date = date_header.datetime if isinstance(date_header, DateHeader) else None
    if header_date is None:
        return datetime.fromtimestamp(path.stat().st_mtime, tz=UTC)
    if header_date.tzinfo is None:
        return header_date.replace(tzinfo=UTC)
    return header_date
