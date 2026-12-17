# django-devmail

`django-devmail` is intended for local Django development. Its email backend
writes outgoing messages to Maildir folders on disk, and its browser provides
a webmail-style interface for inspecting and managing those messages. It does
not send mail through SMTP.

## Requirements

- Python 3.13 or newer
- Django 6.1.4 or newer

## Install

Install the package from your project environment:

```shell
python -m pip install django-devmail
```

For development from a checkout, install the development dependencies with
[uv](https://docs.astral.sh/uv/):

```shell
uv sync --group dev
```

## Configure Django

Add the app to `INSTALLED_APPS` and configure the email backend in your
settings. Set the mail root to a writable directory; the backend creates it
when needed.

```python
INSTALLED_APPS = [
    # ...
    "django_devmail.apps.DjangoDevmailConfig",
]
```

### Django 6.1 and newer (`MAILERS`)

```python
MAILERS = {
    "default": {
        "BACKEND": "django_devmail.mail.MaildirEmailBackend",
        "OPTIONS": {
            "file_path": BASE_DIR / "var" / "mail",
        },
    },
}
```

### Django 6.0 and earlier (`EMAIL_BACKEND`)

```python
EMAIL_BACKEND = "django_devmail.mail.MaildirEmailBackend"
EMAIL_FILE_PATH = BASE_DIR / "var" / "mail"
```

Mount the mail browser in the project's URL configuration. The `path` argument
is relative to `root` and should refer to the same directory as `file_path`
(or `EMAIL_FILE_PATH`):

```python
from django.urls import include, path

from django_devmail.store import MaildirLayout

urlpatterns = [
    # ...
    path(
        "dev/mail/",
        include("django_devmail.urls"),
        {
            "root": BASE_DIR,
            "path": "var/mail",
            "layout": MaildirLayout.PER_USER,
        },
    ),
]
```

Run the development server and open `/dev/mail/`. The project must have Django
template loading and static-file handling configured normally.

## Mailbox layouts

`MaildirLayout.PER_USER` exposes one mailbox for each recipient directory
created by the backend. Each recipient's messages are stored under
`EMAIL_FILE_PATH/<recipient>/new/`.

`MaildirLayout.FLAT` exposes the configured root itself as a single mailbox
named `inbox`. Use this when the root already contains a Maildir with `tmp/`,
`new/`, and `cur/` subdirectories.

## Send and manage messages

Send mail using Django's regular email API:

```python
from django.core.mail import send_mail

send_mail(
    subject="Welcome",
    message="Your account is ready.",
    from_email="webmaster@example.com",
    recipient_list=["person@example.com"],
)
```

The browser displays messages newest first, paginates large mailboxes, marks a
message read when opened, and supports marking or deleting selected messages.

## Safety

Use this package only in development. Mail files may contain sensitive
information: keep the mail directory out of version control and do not expose
the browser to untrusted users.
