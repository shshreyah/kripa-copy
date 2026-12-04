"""Post production batches and sales with their associated stock changes."""

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from .models import (
    BatchMaterial,
    BatchOutput,
    Customer,
    FinishedGood,
    MaterialReceipt,
    ProductionBatch,
    RawMaterial,
    Sale,
    SaleLine,
)
from .permissions import can_log_production, can_manage_ims


def _lock_stock(model, rows, item_field):
    if not rows:
        raise ValidationError("Enter at least one line item.")

    item_ids = [row[item_field].pk for row in rows]
    if len(item_ids) != len(set(item_ids)):
        raise ValidationError("Use one line per stock item.")

    # Acquire locks in a consistent order when transactions touch the same items.
    locked = {
        item.pk: item
        for item in model.objects.select_for_update().filter(pk__in=item_ids).order_by("pk")
    }
    if len(locked) != len(item_ids):
        raise ValidationError("A stock item is no longer available. Reload the form.")
    return locked


def _check_available(item, quantity):
    if quantity > item.quantity:
        unit = item.get_unit_display() if isinstance(item, RawMaterial) else "pieces"
        raise ValidationError(
            f"{item.name} has {item.quantity} {unit} in stock. "
            f"This record requires {quantity} {unit}."
        )


@transaction.atomic
def post_production(*, user, production_date, notes, materials, outputs):
    """Post a batch using material stock units and output quantities in pieces."""
    if not can_log_production(user):
        raise PermissionDenied

    materials = list(materials)
    outputs = list(outputs)
    raw_stock = _lock_stock(RawMaterial, materials, "material")
    finished_stock = _lock_stock(FinishedGood, outputs, "product")
    batch = ProductionBatch(
        created_by=user, production_date=production_date, notes=notes,
    )
    batch.full_clean()
    batch.save()

    for row in materials:
        stock = raw_stock[row["material"].pk]
        if stock.unit != row["material"].unit:
            raise ValidationError(f"The stock unit for {stock.name} changed. Reload the form.")
        line = BatchMaterial(batch=batch, material=stock, quantity=row["quantity"], unit=stock.unit)
        line.full_clean()
        _check_available(stock, line.quantity)
        stock.quantity -= line.quantity
        stock.save(update_fields=["quantity"])
        line.save()

    for row in outputs:
        stock = finished_stock[row["product"].pk]
        line = BatchOutput(batch=batch, product=stock, quantity=row["quantity"])
        line.full_clean()
        new_quantity = stock.quantity + line.quantity
        stock.quantity = FinishedGood._meta.get_field("quantity").clean(new_quantity, stock)
        stock.save(update_fields=["quantity"])
        line.save()

    return batch


@transaction.atomic
def post_sale(*, user, customer, sale_date, notes, lines):
    """Post an invoice with quantities and prices per piece."""
    if not can_manage_ims(user):
        raise PermissionDenied

    lines = list(lines)
    if not Customer.objects.select_for_update().filter(pk=customer.pk).exists():
        raise ValidationError("This customer is no longer available. Reload the form.")

    finished_stock = _lock_stock(FinishedGood, lines, "product")
    sale = Sale(created_by=user, customer=customer, sale_date=sale_date, notes=notes)
    sale.full_clean()
    sale.save()

    for row in lines:
        stock = finished_stock[row["product"].pk]
        unit_price = row.get("unit_price")
        if unit_price is None:
            unit_price = stock.selling_price
        line = SaleLine(sale=sale, product=stock, quantity=row["quantity"], unit_price=unit_price)
        line.full_clean()
        _check_available(stock, line.quantity)
        stock.quantity -= line.quantity
        stock.save(update_fields=["quantity"])
        line.save()

    return sale


@transaction.atomic
def post_material_receipt(*, user, data):
    if not can_manage_ims(user):
        raise PermissionDenied

    submitted = data["material"]
    stock = RawMaterial.objects.select_for_update().filter(pk=submitted.pk).first()
    if stock is None or stock.unit != submitted.unit:
        raise ValidationError("The material or its stock unit changed. Reload the form.")

    receipt = MaterialReceipt(**data, received_by=user, unit=stock.unit)
    receipt.material = stock
    receipt.full_clean()
    field = RawMaterial._meta.get_field("quantity")
    stock.quantity = field.clean(stock.quantity + receipt.quantity, stock)
    stock.save(update_fields=["quantity"])
    receipt.save()
    return receipt
