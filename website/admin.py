from django.contrib import admin

from .models import PublicProduct, WholesaleInquiry


@admin.register(PublicProduct)
class PublicProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "gsm", "retail_price", "base_wholesale_price", "is_published", "is_sample", "is_featured")
    list_filter = ("category", "is_published", "is_sample", "is_featured")
    search_fields = ("name", "finished_good__sku")
    raw_id_fields = ("finished_good",)


@admin.register(WholesaleInquiry)
class WholesaleInquiryAdmin(admin.ModelAdmin):
    list_display = ("organization", "contact_name", "phone", "district", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("organization", "contact_name", "phone", "district")
    readonly_fields = (
        "contact_name", "organization", "phone", "district", "order_details",
        "estimated_quantity", "product", "quote_summary", "created_at",
    )

    def has_add_permission(self, request):
        return False
