"""Routes for one mounted mail root.

Mount with the ``root``, ``path`` and ``layout`` view arguments, where
``root`` is the project root and ``path`` the mail directory relative to it::

    path(
        "dev/mail/",
        include("devmail.urls"),
        {"root": BASE_DIR, "path": "var/mail", "layout": MaildirLayout.PER_USER},
    )

Mount several roots by giving each :func:`~django.urls.include` its own
instance namespace.
"""

from django.urls import path

from devmail import views

app_name = "devmail"

urlpatterns = [
    path("", views.OverviewView.as_view(), name="overview"),
    path("<str:mailbox>/", views.MailboxView.as_view(), name="mailbox"),
    path(
        "<str:mailbox>/actions/",
        views.MessageActionView.as_view(),
        name="message-action",
    ),
    path("<str:mailbox>/<str:key>/", views.MessageView.as_view(), name="message"),
]
