from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class Category(models.Model):
    """Product category supporting an optional parent for hierarchy."""

    name = models.CharField(_("name"), max_length=200)
    slug = models.SlugField(_("slug"), max_length=200, unique=True)
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="children",
        verbose_name=_("parent category"),
    )
    description = models.TextField(_("description"), blank=True)
    is_active = models.BooleanField(_("active"), default=True)
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("category")
        verbose_name_plural = _("categories")

    def __str__(self) -> str:
        return self.name


class Product(models.Model):
    """Sellable catalog item belonging to a :class:`Category`."""

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
        verbose_name=_("category"),
    )
    name = models.CharField(_("name"), max_length=255)
    slug = models.SlugField(_("slug"), max_length=255, unique=True)
    sku = models.CharField(_("SKU"), max_length=64, unique=True)
    description = models.TextField(_("description"), blank=True)
    price = models.DecimalField(
        _("price"),
        max_digits=10,
        decimal_places=2,
    )
    stock = models.PositiveIntegerField(_("stock"), default=0)
    picture_width = models.PositiveIntegerField(
        _("picture width"),
        null=True,
        blank=True,
        editable=False,
    )
    picture_height = models.PositiveIntegerField(
        _("picture height"),
        null=True,
        blank=True,
        editable=False,
    )
    picture = models.ImageField(
        _("picture"),
        upload_to="catalog/products/",
        width_field="picture_width",
        height_field="picture_height",
        null=True,
        blank=True,
    )
    is_active = models.BooleanField(_("active"), default=True)
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("product")
        verbose_name_plural = _("products")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(price__gte=Decimal("0.00")),
                name="catalog_product_price_non_negative",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class StockSubscription(models.Model):
    """A customer's request to be told when a :class:`Product` is back in stock.

    Records that the confirmation email was sent so the storefront can show the
    subscribed state instead of offering the subscription again.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="stock_subscriptions",
        verbose_name=_("user"),
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="stock_subscriptions",
        verbose_name=_("product"),
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)

    class Meta:
        verbose_name = _("stock subscription")
        verbose_name_plural = _("stock subscriptions")
        constraints = [
            models.UniqueConstraint(
                fields=["user", "product"],
                name="catalog_stocksubscription_unique_user_product",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.user} -> {self.product}"
