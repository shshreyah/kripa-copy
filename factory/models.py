from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

ZERO = Decimal("0.00")
MIN_QUANTITY = Decimal("0.001")
CURRENCY_CODE = "NPR"
CURRENCY_SYMBOL = "Rs."


class BusinessContact(models.Model):
    name = models.CharField(max_length=150)
    contact_person = models.CharField(max_length=120, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    pan_vat_number = models.CharField("PAN/VAT number", max_length=30, blank=True)

    class Meta:
        abstract = True
        ordering = ["name", "pk"]

    def __str__(self):
        return self.name


class Supplier(BusinessContact):
    pass


class Customer(BusinessContact):
    class CustomerType(models.TextChoices):
        WHOLESALER = "wholesaler", "Wholesaler"
        RETAILER = "retailer", "Stationery shop"
        SCHOOL = "school", "School"
        OTHER = "other", "Other business"

    customer_type = models.CharField(
        max_length=12, choices=CustomerType.choices, default=CustomerType.WHOLESALER
    )


class RawMaterial(models.Model):
    class Category(models.TextChoices):
        PAPER = "paper", "Paper"
        COVER = "cover", "Cardboard or cover"
        WIRE = "wire", "Binding wire"
        GLUE = "glue", "Glue"
        INK = "ink", "Ink"
        OTHER = "other", "Other"

    class Unit(models.TextChoices):
        KG = "kg", "Kilograms"
        REAM = "ream", "Reams"
        ROLL = "roll", "Rolls"
        BOX = "box", "Boxes"
        PIECE = "piece", "Pieces"
        LITRE = "litre", "Litres"

    sku = models.CharField("SKU", max_length=40, unique=True)
    name = models.CharField(max_length=150)
    category = models.CharField(max_length=10, choices=Category.choices)
    gsm = models.PositiveSmallIntegerField(
        "GSM", null=True, blank=True, validators=[MinValueValidator(1)]
    )
    size = models.CharField(max_length=60, blank=True)
    unit = models.CharField(max_length=10, choices=Unit.choices)
    supplier = models.ForeignKey(
        Supplier, on_delete=models.PROTECT, related_name="materials", null=True, blank=True
    )
    quantity = models.DecimalField(
        max_digits=12, decimal_places=3, default=ZERO, validators=[MinValueValidator(ZERO)]
    )
    reorder_level = models.DecimalField(
        max_digits=12, decimal_places=3, default=ZERO, validators=[MinValueValidator(ZERO)]
    )
    unit_cost = models.DecimalField(
        "unit cost (NPR)", max_digits=12, decimal_places=2,
        default=ZERO, validators=[MinValueValidator(ZERO)],
    )

    class Meta:
        ordering = ["name", "sku"]
        constraints = [
            models.CheckConstraint(condition=models.Q(quantity__gte=0), name="raw_quantity_gte_0"),
            models.CheckConstraint(condition=models.Q(reorder_level__gte=0), name="raw_reorder_gte_0"),
            models.CheckConstraint(condition=models.Q(unit_cost__gte=0), name="raw_cost_gte_0"),
            models.CheckConstraint(
                condition=models.Q(gsm__isnull=True) | models.Q(gsm__gt=0), name="raw_gsm_gt_0"
            ),
        ]

    def __str__(self):
        return f"{self.sku} · {self.name}"

    @property
    def is_low_stock(self):
        return self.quantity <= self.reorder_level


class FinishedGood(models.Model):
    class Category(models.TextChoices):
        EXERCISE_BOOK = "exercise_book", "Exercise book"
        REGISTER = "register", "Register"
        STATIONERY = "stationery", "Other stationery"

    class Ruling(models.TextChoices):
        SINGLE = "single", "Single line"
        FOUR = "four", "Four line"
        BLANK = "blank", "Blank"
        GRID = "grid", "Grid"
        OTHER = "other", "Other"
        NOT_APPLICABLE = "na", "Not applicable"

    sku = models.CharField("SKU", max_length=40, unique=True)
    name = models.CharField(max_length=150)
    category = models.CharField(max_length=15, choices=Category.choices)
    size = models.CharField(max_length=60, blank=True)
    ruling = models.CharField(max_length=8, choices=Ruling.choices, default=Ruling.NOT_APPLICABLE)
    page_count = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1)]
    )
    quantity = models.PositiveIntegerField("stock (pieces)", default=0)
    reorder_level = models.PositiveIntegerField("reorder level (pieces)", default=0)
    unit_cost = models.DecimalField(
        "unit cost (NPR)", max_digits=12, decimal_places=2,
        default=ZERO, validators=[MinValueValidator(ZERO)],
    )
    selling_price = models.DecimalField(
        "selling price per piece (NPR)", max_digits=12, decimal_places=2,
        default=ZERO, validators=[MinValueValidator(ZERO)],
    )

    class Meta:
        ordering = ["name", "sku"]
        constraints = [
            models.CheckConstraint(condition=models.Q(unit_cost__gte=0), name="goods_cost_gte_0"),
            models.CheckConstraint(condition=models.Q(selling_price__gte=0), name="goods_price_gte_0"),
            models.CheckConstraint(
                condition=models.Q(page_count__isnull=True) | models.Q(page_count__gt=0),
                name="goods_pages_gt_0",
            ),
        ]

    def __str__(self):
        return f"{self.sku} · {self.name}"

    @property
    def is_low_stock(self):
        return self.quantity <= self.reorder_level


class ProductionBatch(models.Model):
    production_date = models.DateField(default=timezone.localdate, db_index=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="production_batches"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-production_date", "-pk"]
        verbose_name_plural = "production batches"

    def __str__(self):
        return f"Batch {self.pk}" if self.pk else "New batch"


class BatchMaterial(models.Model):
    batch = models.ForeignKey(ProductionBatch, on_delete=models.CASCADE, related_name="materials")
    material = models.ForeignKey(RawMaterial, on_delete=models.PROTECT)
    quantity = models.DecimalField(
        max_digits=12, decimal_places=3, validators=[MinValueValidator(MIN_QUANTITY)]
    )
    unit = models.CharField(max_length=10, choices=RawMaterial.Unit.choices)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name="batch_material_qty_gt_0"),
            models.UniqueConstraint(fields=["batch", "material"], name="batch_material_once"),
        ]

    def __str__(self):
        return f"{self.material} · {self.quantity} {self.get_unit_display()}"


class BatchOutput(models.Model):
    batch = models.ForeignKey(ProductionBatch, on_delete=models.CASCADE, related_name="outputs")
    product = models.ForeignKey(FinishedGood, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField("quantity (pieces)", validators=[MinValueValidator(1)])

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name="batch_output_qty_gt_0"),
            models.UniqueConstraint(fields=["batch", "product"], name="batch_product_once"),
        ]

    def __str__(self):
        return f"{self.product} · {self.quantity} pcs"


class Sale(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="sales")
    sale_date = models.DateField(default=timezone.localdate, db_index=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="factory_sales"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-sale_date", "-pk"]

    def __str__(self):
        return self.invoice_number or "New sale"

    @property
    def invoice_number(self):
        return f"INV-{self.pk:06d}" if self.pk else ""

    @property
    def total(self):
        return sum((line.line_total for line in self.lines.all()), ZERO) if self.pk else ZERO


class SaleLine(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey(FinishedGood, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField("quantity (pieces)", validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(
        "unit price (NPR)", max_digits=12, decimal_places=2, validators=[MinValueValidator(ZERO)]
    )

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name="sale_line_qty_gt_0"),
            models.CheckConstraint(condition=models.Q(unit_price__gte=0), name="sale_price_gte_0"),
            models.UniqueConstraint(fields=["sale", "product"], name="sale_product_once"),
        ]

    def __str__(self):
        return f"{self.product} · {self.quantity} pcs"

    @property
    def line_total(self):
        return self.quantity * self.unit_price


class MaterialReceipt(models.Model):
    material = models.ForeignKey(RawMaterial, on_delete=models.PROTECT, related_name="receipts")
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="receipts")
    receipt_date = models.DateField(default=timezone.localdate, db_index=True)
    unit = models.CharField(max_length=10, choices=RawMaterial.Unit.choices)
    quantity = models.DecimalField(
        max_digits=12, decimal_places=3, validators=[MinValueValidator(MIN_QUANTITY)]
    )
    unit_cost = models.DecimalField(
        "cost per stock unit (NPR)", max_digits=12, decimal_places=2,
        validators=[MinValueValidator(ZERO)],
    )
    reference = models.CharField("supplier reference", max_length=80, blank=True)
    notes = models.TextField(blank=True)
    received_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-receipt_date", "-pk"]
        constraints = [
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name="receipt_qty_gt_0"),
            models.CheckConstraint(condition=models.Q(unit_cost__gte=0), name="receipt_cost_gte_0"),
        ]

    def __str__(self):
        return f"REC-{self.pk:06d}" if self.pk else "New receipt"

    @property
    def total(self):
        return (self.quantity * self.unit_cost).quantize(Decimal("0.01"))
