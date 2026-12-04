from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

app_name = "shop"

urlpatterns = [
    path("", views.catalog, name="catalog"),
    path("products/<int:pk>/", views.detail, name="detail"),
    path("cart/", views.cart, name="cart"),
    path("cart/<int:pk>/", views.update_cart, name="cart_update"),
    path("checkout/buy-now/", views.checkout, {"buy_now": True}, name="buy_now"),
    path("checkout/", views.checkout, name="checkout"),
    path("login/", views.CustomerLogin.as_view(), name="login"),
    path("register/", views.register, name="register"),
    path("logout/", LogoutView.as_view(next_page="shop:catalog"), name="logout"),
    path("orders/", views.orders, name="orders"),
    path("orders/<int:pk>/", views.order_detail, name="order"),
]
