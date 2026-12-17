from django.urls import path

from catalog.views import HomePageListView

app_name = "catalog"

urlpatterns = [
    path("", HomePageListView.as_view(), name="home"),
]
