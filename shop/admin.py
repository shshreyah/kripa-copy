from django.contrib import admin

from .models import Listing, Order, OrderLine


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = ("product", "price", "units_per_pack", "available")
    list_filter = ("available", "product__category")
    search_fields = ("product__name", "product__finished_good__sku")
    raw_id_fields = ("product",)


class OrderLineInline(admin.TabularInline):
    model = OrderLine
    fields = ("product_name", "ims_sku", "packs", "units_per_pack", "price")
    readonly_fields = fields
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("__str__", "name", "district", "subtotal", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("name", "email", "phone", "lines__ims_sku")
    readonly_fields = ("customer", "reference", "name", "email", "phone", "district", "address", "notes", "subtotal", "status", "created_at", "feedback_rating", "feedback_comment", "feedback_at")
    inlines = (OrderLineInline,)

    def has_add_permission(self, request):
        return False
