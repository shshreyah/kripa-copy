from django.contrib import admin

from .models import (
    CURRENCY_SYMBOL,
    BatchMaterial,
    BatchOutput,
    Customer,
    FinishedGood,
    MaterialReceipt,
    ProductionBatch,
    RawMaterial,
    Sale,
    SaleLine,
    Supplier,
)


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ("name", "contact_person", "phone", "pan_vat_number")
    search_fields = ("name", "contact_person", "phone", "email", "pan_vat_number")


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("name", "customer_type", "contact_person", "phone", "pan_vat_number")
    list_filter = ("customer_type",)
    search_fields = ("name", "contact_person", "phone", "email", "pan_vat_number")


class InventoryAdmin(admin.ModelAdmin):
    @admin.display(boolean=True, description="Low stock")
    def low_stock(self, obj):
        return obj.is_low_stock


@admin.register(RawMaterial)
class RawMaterialAdmin(InventoryAdmin):
    list_display = ("sku", "name", "category", "gsm", "size", "quantity", "unit", "low_stock")
    list_filter = ("category", "unit")
    list_select_related = ("supplier",)
    search_fields = ("sku", "name", "size", "supplier__name")


@admin.register(FinishedGood)
class FinishedGoodAdmin(InventoryAdmin):
    list_display = ("sku", "name", "size", "ruling", "page_count", "quantity", "low_stock")
    list_filter = ("category", "ruling")
    search_fields = ("sku", "name", "size")


class TransactionAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class TransactionInline(admin.TabularInline):
    extra = 0

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class BatchMaterialInline(TransactionInline):
    model = BatchMaterial
    fields = readonly_fields = ("material", "quantity", "unit")


class BatchOutputInline(TransactionInline):
    model = BatchOutput
    fields = readonly_fields = ("product", "quantity")


@admin.register(ProductionBatch)
class ProductionBatchAdmin(TransactionAdmin):
    list_display = ("id", "production_date", "created_by", "created_at")
    list_select_related = ("created_by",)
    date_hierarchy = "production_date"
    inlines = (BatchMaterialInline, BatchOutputInline)


class SaleLineInline(TransactionInline):
    model = SaleLine
    fields = readonly_fields = ("product", "quantity", "unit_price")


@admin.register(Sale)
class SaleAdmin(TransactionAdmin):
    list_display = ("invoice_number", "sale_date", "customer", "total_npr", "created_by")
    list_select_related = ("customer", "created_by")
    date_hierarchy = "sale_date"
    search_fields = ("customer__name",)
    inlines = (SaleLineInline,)

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("lines")

    @admin.display(description="Total (NPR)")
    def total_npr(self, obj):
        return f"{CURRENCY_SYMBOL} {obj.total:,.2f}"


@admin.register(MaterialReceipt)
class MaterialReceiptAdmin(TransactionAdmin):
    list_display = ("id", "receipt_date", "material", "supplier", "quantity", "unit", "unit_cost")
    list_select_related = ("material", "supplier")
    list_filter = ("unit",)
    search_fields = ("material__name", "supplier__name", "reference")
    date_hierarchy = "receipt_date"
