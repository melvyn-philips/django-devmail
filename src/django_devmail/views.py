import re
from functools import cached_property
from pathlib import Path
from pathlib import PurePath
from typing import Any

from django.core.exceptions import ImproperlyConfigured
from django.core.paginator import Paginator
from django.http import Http404
from django.http import HttpRequest
from django.http import HttpResponse
from django.http import HttpResponseBadRequest
from django.http.response import HttpResponseBase
from django.shortcuts import redirect
from django.urls import reverse
from django.views.generic import TemplateView
from django.views.generic import View
from django.views.generic.base import ContextMixin

from .forms import MessageAction
from .forms import MessageActionForm
from .store import MailboxNotFound
from .store import MaildirLayout
from .store import MailStore
from .store import MessageNotFound

MESSAGES_PER_PAGE = 50
_HEAD_START_TAG = re.compile(r"<head\b[^>]*>", re.IGNORECASE)
_BASE_TARGET = '<base target="_blank">'


class MailStoreMixin(ContextMixin, View):
    """Bind a view to the mail directory and layout given as URL mount arguments.

    The mail directory is ``path`` below the project ``root``. Only the
    relative ``path`` is shown, so pages do not disclose the local file system
    layout of the developer's machine.
    """

    def dispatch(
        self, request: HttpRequest, *args: Any, **kwargs: Any
    ) -> HttpResponseBase:
        try:
            return super().dispatch(request, *args, **kwargs)
        except (MailboxNotFound, MessageNotFound) as exc:
            raise Http404 from exc

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        mailboxes = self.store.mailboxes()
        context.update(
            {
                "path": self.mail_path.as_posix(),
                "layout": self.store.layout,
                "mailboxes": mailboxes,
                "mailbox_address": next(
                    (
                        box.address
                        for box in mailboxes
                        if box.name == self.kwargs.get("mailbox")
                    ),
                    "",
                ),
            }
        )
        return context

    @cached_property
    def mail_path(self) -> PurePath:
        mail_path = PurePath(self.kwargs["path"])
        if mail_path.is_absolute():
            msg = f"devmail path must be relative to the project root: {mail_path}"
            raise ImproperlyConfigured(msg)
        return mail_path

    @cached_property
    def store(self) -> MailStore:
        return MailStore(
            Path(self.kwargs["root"]) / self.mail_path,
            MaildirLayout(self.kwargs["layout"]),
        )

    def reverse(self, viewname: str, **kwargs: str) -> str:
        """Reverse within the instance namespace this view was mounted under."""
        assert self.request.resolver_match is not None
        return reverse(
            f"devmail:{viewname}",
            kwargs=kwargs,
            current_app=self.request.resolver_match.namespace,
        )


class OverviewView(MailStoreMixin, TemplateView):
    """Open the first mailbox, or explain that no mail has been delivered yet."""

    template_name = "devmail/overview.html"

    def get(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        mailboxes = self.store.mailboxes()
        if mailboxes:
            return redirect(self.reverse("mailbox", mailbox=mailboxes[0].name))
        return super().get(request, *args, **kwargs)


class MailboxView(MailStoreMixin, TemplateView):
    template_name = "devmail/mailbox.html"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        summaries = self.store.summaries(self.kwargs["mailbox"])
        paginator = Paginator(summaries, MESSAGES_PER_PAGE)
        context["page_obj"] = paginator.get_page(self.request.GET.get("page"))
        context["actions"] = MessageAction
        return context


class MessageView(MailStoreMixin, TemplateView):
    """Show one message and mark it read, as opening it in a mail client would."""

    template_name = "devmail/message.html"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        mailbox = self.kwargs["mailbox"]
        message = self.store.message(mailbox, self.kwargs["key"])
        self.store.mark_read(mailbox, [message.summary.key])
        context = super().get_context_data(**kwargs)
        context["message"] = message
        context["html"] = (
            open_links_in_new_tab(message.html) if message.html is not None else None
        )
        context["actions"] = MessageAction
        return context


class MessageActionView(MailStoreMixin, View):
    """Apply a single or batch action and return to the mailbox listing."""

    http_method_names = ("post",)

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        mailbox = self.kwargs["mailbox"]
        form = MessageActionForm(request.POST, keys=self.store.keys(mailbox))
        if not form.is_valid():
            return HttpResponseBadRequest(form.errors.as_text())

        keys: list[str] = form.cleaned_data["keys"]
        match MessageAction(form.cleaned_data["action"]):
            case MessageAction.MARK_READ:
                self.store.mark_read(mailbox, keys)
            case MessageAction.MARK_UNREAD:
                self.store.mark_unread(mailbox, keys)
            case MessageAction.DELETE:
                self.store.delete(mailbox, keys)

        url = self.reverse("mailbox", mailbox=mailbox)
        page: int | None = form.cleaned_data["page"]
        return redirect(f"{url}?page={page}" if page else url)


def open_links_in_new_tab(html: str) -> str:
    """Make links leave the sandboxed preview frame instead of loading inside it.

    Confirmation and password reset links are the main reason to open these
    messages, so they must be clickable from the preview.
    """
    html, count = _HEAD_START_TAG.subn(
        lambda match: match.group(0) + _BASE_TARGET, html, count=1
    )
    return html if count else _BASE_TARGET + html
