from typing import Any

from django.views.generic import ListView

from catalog.models import Category, Product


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
        return context
