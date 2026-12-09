from collections.abc import Iterable
from typing import Any
from typing import cast

from django import forms
from django.db.models import TextChoices
from django.utils.translation import gettext_lazy as _


class MessageAction(TextChoices):
    MARK_READ = "mark-read", _("Mark read")
    MARK_UNREAD = "mark-unread", _("Mark unread")
    DELETE = "delete", _("Delete")


class MessageActionForm(forms.Form):
    """Validate a single or batch action against the messages in one mailbox.

    Only keys currently present in the mailbox are accepted, so a stale
    selection is rejected instead of silently acting on a different set.
    """

    action = forms.ChoiceField(choices=MessageAction.choices)
    keys = forms.MultipleChoiceField()
    page = forms.IntegerField(min_value=1, required=False)

    def __init__(self, *args: Any, keys: Iterable[str], **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        keys_field = cast("forms.MultipleChoiceField", self.fields["keys"])
        keys_field.choices = [(key, key) for key in keys]
