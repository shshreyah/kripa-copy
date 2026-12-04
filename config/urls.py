"""Project-level URL routing for the factory IMS."""

from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

urlpatterns = [
    path("", include("website.urls")),
    path("shop/", include("shop.urls")),
    path("ims/", include("config.ims_urls")),
    path("admin/", admin.site.urls),
    path("accounts/login/", auth_views.LoginView.as_view(), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("", include("factory.urls")),
]
