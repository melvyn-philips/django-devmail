from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class DjangoDevmailConfig(AppConfig):
    name = "django_devmail"
    verbose_name = _("Development mail browser")
