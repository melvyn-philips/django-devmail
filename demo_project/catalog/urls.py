from django.urls import path

from catalog.views import HomePageListView, StockSubscriptionView

app_name = "catalog"

urlpatterns = [
    path("", HomePageListView.as_view(), name="home"),
    path(
        "products/<slug:slug>/notify/",
        StockSubscriptionView.as_view(),
        name="notify",
    ),
]
