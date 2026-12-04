from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, URLValidator
from django.db import models


def validate_pages(value):
    if (
        not isinstance(value, list)
        or not value
        or any(type(page) is not int or not 1 <= page <= 1000 for page in value)
        or len(value) != len(set(value))
    ):
        raise ValidationError("Enter a list of distinct page counts, each from 1 to 1000.")


class PublicProduct(models.Model):
    class Category(models.TextChoices):
        SCHOOL = "school", "School Exercise Copies"
        REGISTER = "register", "Registers & Ledgers"
        SPIRAL = "spiral", "Spiral & Executive Notebooks"
        CUSTOM = "custom", "Custom Branded"
        STATIONERY = "stationery", "Ink & Stationery"

    class Ruling(models.TextChoices):
        SINGLE = "single", "Single Line"
        FOUR = "four", "Four Line"
        TWO = "two", "Two Line"
        GRAPH = "graph", "Graph"
        MATH = "math", "Math Box"
        NA = "na", "Not applicable"
        SQUARE = "square", "Square"
        PLAIN = "plain", "Plain"

    finished_good = models.ForeignKey(
        "factory.FinishedGood", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="public_listings",
        help_text="Optional corresponding IMS record. Public prices are set on this listing.",
    )
    name = models.CharField(max_length=150)
    category = models.CharField(max_length=12, choices=Category.choices)
    gsm = models.PositiveSmallIntegerField(
        "paper GSM", blank=True, null=True, validators=[MinValueValidator(60), MaxValueValidator(100)]
    )
    ruling_type = models.CharField(max_length=8, choices=Ruling.choices)
    page_options = models.JSONField(
        blank=True, default=list, validators=[validate_pages], help_text="Enter page counts as a JSON list, for example [80, 120, 160, 240]."
    )
    base_wholesale_price = models.DecimalField(
        "base wholesale price (NPR)", max_digits=9, decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        help_text="Reference unit price at the listed GSM and smallest page count.",
    )
    retail_price = models.DecimalField(
        "retail price per pack (NPR)", max_digits=9, decimal_places=2, blank=True, null=True,
        validators=[MinValueValidator(Decimal("0.01"))],
        help_text="Used in Products and Shop. Existing listings keep their price until this is set.",
    )
    description = models.TextField(blank=True, max_length=2000)
    photo_url = models.URLField(blank=True, validators=[URLValidator(schemes=["https"])])
    catalog_image = models.SlugField(blank=True, help_text="Bundled sample image name, if available.")
    is_sample = models.BooleanField(
        default=False, help_text="Show the sample price label until photos, stock and prices are confirmed."
    )
    is_featured = models.BooleanField(default=False)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ("-is_featured", "name", "pk")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(gsm__range=(60, 100)), name="website_product_gsm_range"
            ),
            models.CheckConstraint(
                condition=models.Q(base_wholesale_price__gt=0), name="website_product_positive_price"
            ),
        ]

    def __str__(self):
        return self.name


class WholesaleInquiry(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "New"
        CONTACTED = "contacted", "Contacted"
        CONVERTED = "converted", "Converted to Customer"

    submission_id = models.UUIDField(unique=True, editable=False)
    contact_name = models.CharField(max_length=120)
    organization = models.CharField("school / organization / store", max_length=150)
    phone = models.CharField(max_length=30)
    district = models.CharField("district / city", max_length=100)
    order_details = models.TextField(max_length=2500)
    estimated_quantity = models.PositiveIntegerField(null=True, blank=True)
    quote_summary = models.TextField(blank=True)
    product = models.ForeignKey(
        PublicProduct, on_delete=models.SET_NULL, null=True, blank=True, related_name="inquiries"
    )
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.NEW, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ("-created_at", "-pk")
        verbose_name_plural = "wholesale inquiries"

    def __str__(self):
        return f"{self.organization} ({self.get_status_display()})"
