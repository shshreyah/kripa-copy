from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator, URLValidator
from django.db import models

MAX_PACKS = 1000


class Listing(models.Model):
    product = models.OneToOneField("website.PublicProduct", on_delete=models.CASCADE)
    price = models.DecimalField(
        "price per pack (NPR)", max_digits=10, decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    units_per_pack = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1)])
    description = models.TextField(blank=True, max_length=2000)
    photo_url = models.URLField(
        blank=True, validators=[URLValidator(schemes=["https"])],
        help_text="Optional HTTPS link to your product photo.",
    )
    available = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(price__gt=0, units_per_pack__gt=0), name="shop_valid_pack")
        ]

    @property
    def effective_price(self):
        if self.product.retail_price is not None:
            return self.product.retail_price
        return self.price

    def __str__(self):
        return self.product.name


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Order placed"
        IN_PROCESS = "in_process", "In process"
        DISPATCHED = "dispatched", "Dispatched"
        RECEIVED = "received", "Received"
        CANCELLED = "cancelled", "Cancelled"

    TRACKING_STEPS = (Status.PENDING, Status.IN_PROCESS, Status.DISPATCHED, Status.RECEIVED)
    NEXT_STATUSES = {
        Status.PENDING: (Status.IN_PROCESS, Status.CANCELLED),
        Status.IN_PROCESS: (Status.DISPATCHED, Status.CANCELLED),
        Status.DISPATCHED: (Status.RECEIVED,),
    }

    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    reference = models.UUIDField(unique=True, editable=False)
    name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=30)
    district = models.CharField(max_length=100)
    address = models.TextField(max_length=500)
    notes = models.TextField(max_length=1000, blank=True)
    subtotal = models.DecimalField(max_digits=16, decimal_places=2)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    feedback_rating = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    feedback_comment = models.TextField(blank=True, max_length=1000)
    feedback_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-created_at", "-pk")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(feedback_rating__isnull=True) | models.Q(feedback_rating__range=(1, 5)),
                name="shop_feedback_rating_range",
            )
        ]

    @property
    def tracking_steps(self):
        if self.status == self.Status.CANCELLED:
            return ()
        current = self.TRACKING_STEPS.index(self.status)
        return [
            {"label": status.label, "current": index == current, "done": index < current}
            for index, status in enumerate(self.TRACKING_STEPS)
        ]

    def __str__(self):
        return f"KG-{self.pk}"


class OrderLine(models.Model):
    order = models.ForeignKey(Order, related_name="lines", on_delete=models.CASCADE)
    listing = models.ForeignKey(Listing, null=True, on_delete=models.SET_NULL)
    product_name = models.CharField(max_length=150)
    ims_sku = models.CharField(max_length=40, blank=True)
    packs = models.PositiveSmallIntegerField()
    units_per_pack = models.PositiveSmallIntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)

    @property
    def amount(self):
        return self.price * self.packs

    def __str__(self):
        return self.product_name
