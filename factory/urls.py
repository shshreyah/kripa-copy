from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("production/", views.production_list, name="production_list"),
    path("production/new/", views.production_create, name="production_create"),
    path("production/<int:pk>/", views.production_detail, name="production_detail"),
    path("sales/", views.sales_list, name="sales_list"),
    path("sales/new/", views.sale_create, name="sale_create"),
    path("sales/<int:pk>/", views.sale_detail, name="sale_detail"),
    path("sales/<int:pk>/print/", views.sale_print, name="sale_print"),
    path("sales/<int:pk>/pdf/", views.sale_pdf, name="sale_pdf"),
    path("receipts/", views.receipts, name="receipts"),
    path("receipts/new/", views.receipt_create, name="receipt_create"),
    path("reports/", views.reports, name="reports"),
]

for section in views.REGISTERS:
    slug = section.replace("_", "-")
    kwargs = {"section": section}
    urlpatterns += [
        path(f"{slug}/", views.register, kwargs, name=section),
        path(f"{slug}/new/", views.record_form, kwargs, name=f"{section}_create"),
        path(f"{slug}/<int:pk>/edit/", views.record_form, kwargs, name=f"{section}_edit"),
    ]
