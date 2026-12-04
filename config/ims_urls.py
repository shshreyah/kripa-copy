from django.contrib.auth import views as auth_views
from django.urls import path

from factory import views as factory_views
from shop import ims_views
from website import views as website_views

app_name = "ims"

urlpatterns = [
    path("login/", auth_views.LoginView.as_view(), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("dashboard/", factory_views.dashboard, name="dashboard"),
    path("orders/", ims_views.order_queue, name="website_orders"),
    path("orders/<int:pk>/", ims_views.order_detail, name="website_order"),
    path("inquiries/", website_views.inquiry_list, name="inquiries"),
]
