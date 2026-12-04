"""Daily production, sales, and receiving totals for a selected period."""

from datetime import timedelta
from decimal import Decimal

from django import forms
from django.db.models import Count, Sum

from .models import BatchOutput, MaterialReceipt, SaleLine, ZERO


class ReportPeriod(forms.Form):
    start = forms.DateField(
        label="From",
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date", "class": "form-control"}),
    )
    end = forms.DateField(
        label="To",
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date", "class": "form-control"}),
    )

    def clean(self):
        data = super().clean()
        start, end = data.get("start"), data.get("end")
        if start and end and not 0 <= (end - start).days <= 365:
            raise forms.ValidationError("Choose a date range from 1 to 366 days.")
        return data


def daily_report(start, end):
    production = dict(
        BatchOutput.objects.filter(batch__production_date__range=(start, end))
        .values("batch__production_date").annotate(total=Sum("quantity")).order_by()
        .values_list("batch__production_date", "total")
    )
    receipts = dict(
        MaterialReceipt.objects.filter(receipt_date__range=(start, end))
        .values("receipt_date").annotate(total=Count("pk")).order_by()
        .values_list("receipt_date", "total")
    )
    sales = {}
    for date, quantity, unit_price in (
        SaleLine.objects.filter(sale__sale_date__range=(start, end))
        .values_list("sale__sale_date", "quantity", "unit_price").iterator()
    ):
        pieces, amount = sales.get(date, (0, ZERO))
        sales[date] = (pieces + quantity, amount + quantity * unit_price)

    rows = []
    for offset in range((end - start).days + 1):
        day = start + timedelta(days=offset)
        sold, amount = sales.get(day, (0, ZERO))
        rows.append((day, production.get(day, 0), sold, amount, receipts.get(day, 0)))
    return rows, {
        "produced": sum(row[1] for row in rows),
        "sold": sum(row[2] for row in rows),
        "sales": sum((row[3] for row in rows), Decimal("0.00")),
        "receipts": sum(row[4] for row in rows),
    }
