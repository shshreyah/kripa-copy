from datetime import timedelta
from decimal import Decimal

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import F, Q, Sum
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_safe

from .forms import (
    BatchMaterialFormSet, BatchOutputFormSet, CustomerForm, FinishedGoodForm,
    MaterialReceiptForm, ProductionBatchForm, RawMaterialForm, SaleForm, SaleLineFormSet, SupplierForm,
)
from .models import (
    BatchOutput, Customer, FinishedGood, MaterialReceipt, ProductionBatch,
    RawMaterial, Sale, SaleLine, Supplier,
)
from .pdf import can_download_invoice, invoice_pdf
from .permissions import can_log_production, can_manage_ims, can_view_dashboard
from .reports import ReportPeriod, daily_report
from .services import post_material_receipt, post_production, post_sale

REGISTERS = {
    "raw_materials": (RawMaterial, RawMaterialForm, "Raw materials", "Raw material"),
    "finished_goods": (FinishedGood, FinishedGoodForm, "Product Stock", "Product stock item"),
    "suppliers": (Supplier, SupplierForm, "Suppliers", "Supplier"),
    "customers": (Customer, CustomerForm, "Customers", "Customer"),
}


@require_safe
def home(request):
    return render(request, "factory/home.html")


def _daily_counts(model, date_field, days):
    rows = (
        model.objects.filter(**{f"{date_field}__range": (days[0], days[-1])})
        .values(date_field).annotate(total=Sum("quantity")).order_by()
    )
    counts = {row[date_field]: row["total"] for row in rows}
    return [counts.get(day, 0) for day in days]


@login_required
@require_safe
def dashboard(request):
    if not can_view_dashboard(request.user):
        raise PermissionDenied

    today = timezone.localdate()
    days = [today - timedelta(days=offset) for offset in range(6, -1, -1)]
    production = _daily_counts(BatchOutput, "batch__production_date", days)
    is_admin = can_manage_ims(request.user)
    raw_alerts = RawMaterial.objects.filter(quantity__lte=F("reorder_level"))
    good_alerts = FinishedGood.objects.filter(quantity__lte=F("reorder_level"))
    sales = _daily_counts(SaleLine, "sale__sale_date", days) if is_admin else None
    maximum = max(production + (sales or []))
    target_step = max(1, (maximum + 3) // 4)
    magnitude = 10 ** (len(str(target_step)) - 1)
    increment = max(1, magnitude // 2)
    step = ((target_step + increment - 1) // increment) * increment
    chart_top = step * 4
    stock_alert_count = raw_alerts.count() + good_alerts.count()
    daily_activity = [
        {
            "day": day,
            "produced": produced,
            "sold": sales[index] if sales is not None else None,
            "produced_height": (produced * 100) // chart_top,
            "sold_height": (sales[index] * 100) // chart_top if sales is not None else 0,
        }
        for index, (day, produced) in enumerate(zip(days, production))
    ]
    context = {
        "today": today,
        "raw_count": RawMaterial.objects.count(),
        "finished_count": FinishedGood.objects.count(),
        "production_today": production[-1],
        "stock_alert_count": stock_alert_count,
        "raw_alerts": raw_alerts[:3],
        "finished_alerts": good_alerts[:3],
        "axis_ticks": range(chart_top, -1, -step),
        "daily_activity": daily_activity,
    }
    if request.user.has_perm("factory.view_productionbatch"):
        context["recent_batches"] = (
            ProductionBatch.objects.annotate(output_total=Sum("outputs__quantity", default=0))
            .prefetch_related("outputs__product")[:5]
        )
    if is_admin:
        context["sales_today"] = sales[-1]
        context["recent_sales"] = Sale.objects.select_related("customer").prefetch_related("lines")[:5]
        context["stock_value"] = sum(
            (quantity * cost
             for model in (RawMaterial, FinishedGood)
             for quantity, cost in model.objects.values_list("quantity", "unit_cost").iterator()),
            Decimal("0.00"),
        )
    return render(request, "factory/dashboard.html", context)


def _allow_inventory(user, model):
    return user.has_perm(f"factory.view_{model._meta.model_name}")


@login_required
@require_safe
def register(request, section):
    model, _, title, singular = REGISTERS[section]
    is_stock = model in (RawMaterial, FinishedGood)
    allowed = _allow_inventory(request.user, model) if is_stock else can_manage_ims(request.user)
    if not allowed:
        raise PermissionDenied

    search = request.GET.get("q", "").strip()[:120]
    status = request.GET.get("stock", "")
    items = model.objects.all()
    if is_stock:
        items = items.filter(Q(name__icontains=search) | Q(sku__icontains=search))
        if status == "low":
            items = items.filter(quantity__lte=F("reorder_level"))
        elif status == "out":
            items = items.filter(quantity=0)
        elif status == "available":
            items = items.filter(quantity__gt=F("reorder_level"))
    elif search:
        items = items.filter(Q(name__icontains=search) | Q(pan_vat_number__icontains=search))
    if model is RawMaterial:
        items = items.select_related("supplier")
    return render(request, "factory/register.html", {
        "title": title, "singular": singular, "section": section, "is_stock": is_stock,
        "query": search, "stock_filter": status,
        "page": Paginator(items, 25).get_page(request.GET.get("page")),
    })


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def record_form(request, section, pk=None):
    if not can_manage_ims(request.user):
        raise PermissionDenied

    model, form_class, _, singular = REGISTERS[section]
    is_stock = model in (RawMaterial, FinishedGood)
    is_post = request.method == "POST"
    with transaction.atomic():
        records = model.objects.select_for_update() if is_post else model.objects.all()
        record = get_object_or_404(records, pk=pk) if pk is not None else None
        form = form_class(request.POST if is_post else None, instance=record)
        if record is not None and is_stock:
            form.fields.pop("quantity")
            if model is RawMaterial:
                form.fields["unit"].disabled = True
            quantity_field = (
                forms.DecimalField(max_digits=12, decimal_places=3)
                if model is RawMaterial else forms.IntegerField()
            )
            quantity_field.required = False
            quantity_field.label = "Stock adjustment"
            quantity_field.help_text = "Enter a positive quantity to add stock or a negative quantity to subtract it."
            quantity_field.widget.attrs["class"] = "form-control"
            form.fields["stock_adjustment"] = quantity_field

        if is_post and form.is_valid():
            item = form.save(commit=False)
            adjustment = form.cleaned_data.get("stock_adjustment")
            if adjustment is not None:
                try:
                    field = model._meta.get_field("quantity")
                    item.quantity = field.clean(item.quantity + adjustment, item)
                except ValidationError as exc:
                    form.add_error("stock_adjustment", exc)
            if not form.errors:
                item.save()
                messages.success(request, f"{singular} saved.")
                return redirect(section)

    return render(request, "factory/record_form.html", {
        "title": f"{'Edit' if record else 'Add'} {singular.lower()}",
        "back_route": section, "form": form, "record": record, "is_stock": is_stock,
    })


@login_required
@permission_required("factory.view_productionbatch", raise_exception=True)
@require_safe
def production_list(request):
    records = ProductionBatch.objects.select_related("created_by")
    return render(request, "factory/transactions.html", {
        "is_production": True,
        "page": Paginator(records, 25).get_page(request.GET.get("page")),
    })


@login_required
@permission_required("factory.view_productionbatch", raise_exception=True)
@require_safe
def production_detail(request, pk):
    records = ProductionBatch.objects.select_related("created_by").prefetch_related(
        "materials__material", "outputs__product"
    )
    return render(request, "factory/production_detail.html", {
        "batch": get_object_or_404(records, pk=pk),
    })


@login_required
@require_safe
def sales_list(request):
    if not can_manage_ims(request.user):
        raise PermissionDenied
    records = Sale.objects.select_related("customer").prefetch_related("lines")
    return render(request, "factory/transactions.html", {
        "is_production": False,
        "page": Paginator(records, 25).get_page(request.GET.get("page")),
    })


@login_required
@require_safe
def sale_detail(request, pk):
    if not can_manage_ims(request.user):
        raise PermissionDenied
    sale = _invoice_sale(pk)
    return render(request, "factory/sale_detail.html", {
        "sale": sale, "download_available": can_download_invoice(sale),
    })


def _validate_post(form, *line_sets):
    header_valid = form.is_valid()
    line_results = [line_set.is_valid() for line_set in line_sets]
    return header_valid and all(line_results)


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def production_create(request):
    if not can_log_production(request.user):
        raise PermissionDenied

    data = request.POST if request.method == "POST" else None
    form = ProductionBatchForm(data)
    materials = BatchMaterialFormSet(data, prefix="materials")
    outputs = BatchOutputFormSet(data, prefix="outputs")
    if data is not None and _validate_post(form, materials, outputs):
        try:
            batch = post_production(
                user=request.user, **form.cleaned_data,
                materials=materials.cleaned_rows(), outputs=outputs.cleaned_rows(),
            )
        except ValidationError as exc:
            form.add_error(None, exc.messages)
        else:
            messages.success(request, "Production batch posted. Stock has been updated.")
            return redirect("production_detail", pk=batch.pk)

    return render(request, "factory/transaction_form.html", {
        "title": "Log production", "back_route": "production_list", "form": form,
        "sections": [("Materials used", materials), ("Products produced", outputs)],
        "submit_label": "Post production batch",
    })


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def sale_create(request):
    if not can_manage_ims(request.user):
        raise PermissionDenied

    data = request.POST if request.method == "POST" else None
    form = SaleForm(data)
    lines = SaleLineFormSet(data, prefix="lines")
    if data is not None and _validate_post(form, lines):
        try:
            sale = post_sale(user=request.user, **form.cleaned_data, lines=lines.cleaned_rows())
        except ValidationError as exc:
            form.add_error(None, exc.messages)
        else:
            messages.success(request, "Sale posted. Finished stock has been updated.")
            return redirect("sale_detail", pk=sale.pk)

    return render(request, "factory/transaction_form.html", {
        "title": "Create sale", "back_route": "sales_list", "form": form,
        "sections": [("Products sold", lines)], "submit_label": "Post sale",
    })


@login_required
@require_safe
def receipts(request):
    if not can_manage_ims(request.user):
        raise PermissionDenied
    records = MaterialReceipt.objects.select_related("supplier", "material")
    return render(request, "factory/receipts.html", {
        "page": Paginator(records, 25).get_page(request.GET.get("page")),
    })


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def receipt_create(request):
    if not can_manage_ims(request.user):
        raise PermissionDenied

    data = request.POST if request.method == "POST" else None
    form = MaterialReceiptForm(data)
    if data is not None and form.is_valid():
        try:
            post_material_receipt(user=request.user, data=form.cleaned_data)
        except ValidationError as exc:
            form.add_error(None, exc.messages)
        else:
            messages.success(request, "Material received. Raw stock has been updated.")
            return redirect("receipts")

    return render(request, "factory/record_form.html", {
        "title": "Receive materials", "back_route": "receipts", "form": form,
        "submit_label": "Post receipt",
    })


def _invoice_sale(pk):
    records = Sale.objects.select_related("customer").prefetch_related("lines__product")
    return get_object_or_404(records, pk=pk)


@login_required
@require_safe
def sale_print(request, pk):
    if not can_manage_ims(request.user):
        raise PermissionDenied
    return render(request, "factory/invoice_print.html", {"sale": _invoice_sale(pk)})


@login_required
@require_safe
def sale_pdf(request, pk):
    if not can_manage_ims(request.user):
        raise PermissionDenied
    sale = _invoice_sale(pk)
    if not can_download_invoice(sale):
        return redirect("sale_print", pk=sale.pk)
    return FileResponse(invoice_pdf(sale), as_attachment=True, filename=f"{sale.invoice_number}.pdf")


@login_required
@require_safe
def reports(request):
    if not can_manage_ims(request.user):
        raise PermissionDenied
    today = timezone.localdate()
    period = ReportPeriod(
        request.GET or {"start": today - timedelta(days=6), "end": today},
    )
    context = {"period": period}
    if period.is_valid():
        context["rows"], context["totals"] = daily_report(**period.cleaned_data)
    return render(request, "factory/reports.html", context)
