from typing import Any

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.mail import EmailMultiAlternatives
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.template.loader import render_to_string
from django.utils.translation import gettext as _
from django.views import View
from django.views.generic import ListView

from catalog.models import Category, Product, StockSubscription


class HomePageListView(ListView):
    """Homepage listing of the featured nine active products."""

    model = Product
    template_name = "catalog/home.html"
    context_object_name = "products"
    queryset = Product.objects.filter(is_active=True).select_related("category")[:9]

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        context["top_categories"] = Category.objects.filter(
            parent__isnull=True,
            is_active=True,
        )
        context["dont_sell_below"] = 20
        context["subscribed_product_ids"] = self.subscribed_product_ids()
        return context

    def subscribed_product_ids(self) -> set[int]:
        user = self.request.user
        if not user.is_authenticated:
            return set()
        return set(
            StockSubscription.objects.filter(user=user).values_list(
                "product_id", flat=True
            )
        )


class StockSubscriptionView(LoginRequiredMixin, View):
    """Records a back-in-stock subscription and confirms it by email.

    The confirmation is the only mail sent: nothing is sent when the stock
    changes. Repeating the request for a subscribed product is a no-op.
    """

    http_method_names = ["post"]

    def post(self, request: HttpRequest, slug: str) -> HttpResponse:
        product = get_object_or_404(Product, slug=slug, is_active=True)
        user = request.user
        if not user.email:
            messages.error(request, _("Add an email address to your account first."))
            return redirect("catalog:home")

        _subscription, created = StockSubscription.objects.get_or_create(
            user=user,
            product=product,
        )
        if not created:
            return redirect("catalog:home")

        context = {"user": user, "product": product}
        message = EmailMultiAlternatives(
            subject=_("You're subscribed to stock updates for %(product)s")
            % {"product": product.name},
            body=render_to_string("catalog/email/stock_subscription.txt", context),
            to=[user.email],
        )
        message.attach_alternative(
            render_to_string("catalog/email/stock_subscription.html", context),
            "text/html",
        )
        message.send()

        messages.success(
            request,
            _("We'll let you know when %(product)s is back in stock.")
            % {"product": product.name},
        )
        return redirect("catalog:home")
