from uuid import uuid4

from django.contrib.auth.decorators import login_required, permission_required
from django.core.paginator import Paginator
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods, require_safe

from .contact import company_contact
from .forms import InquiryForm
from .models import PublicProduct, WholesaleInquiry
from .pricing import MAX_QUANTITY, get_catalog, quote_summary


@require_safe
def home_view(request):
    catalog = get_catalog()
    return render(request, "website/home.html", {
        "contact": company_contact(),
        "highlights": [product for product in catalog.values() if product["featured"]][:4] or list(catalog.values())[:4],
    })


@require_safe
def products_view(request):
    catalog = get_catalog()
    category = request.GET.get("category", "")
    if category not in PublicProduct.Category.values:
        category = ""
    return render(request, "website/products.html", {
        "products": [item for item in catalog.values() if not category or item["category"] == category],
        "categories": PublicProduct.Category.choices,
        "category": category,
        "sample_catalog": bool(catalog) and all(key.startswith("sample-") for key in catalog),
    })


@require_safe
def about_view(request):
    return render(request, "website/about.html")


@require_safe
def contact_view(request):
    return render(request, "website/contact.html", {
        "contact": company_contact(),
    })


@never_cache
@csrf_protect
@require_http_methods(["GET", "HEAD", "POST"])
def quote_view(request):
    catalog = get_catalog()
    ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"
    is_post = request.method == "POST"
    product = catalog.get(request.GET.get("product"))
    initial = {"submission_id": uuid4()}
    if product:
        initial["requested_product"] = product["id"]
        initial["order_details"] = f"Product: {product['name']}"
    quantity = request.GET.get("quantity", "")
    if quantity.isascii() and quantity.isdigit() and len(quantity) <= 7 and 1 <= int(quantity) <= MAX_QUANTITY:
        initial["requested_quantity"] = int(quantity)
    form = InquiryForm(
        request.POST if is_post else None, catalog=catalog,
        initial=initial,
    )
    if is_post and form.is_valid():
        data = form.cleaned_data
        inquiry = form.save(commit=False)
        key = data["requested_product"]
        inquiry.estimated_quantity = data["requested_quantity"]
        if form.quote_product:
            key = data["product_key"]
            inquiry.estimated_quantity = data["quantity"]
            inquiry.quote_summary = quote_summary(
                form.quote_product, data["gsm"], data["pages"], data["logo"],
                data["quantity"], form.quote_amounts,
            )
        fields = (*InquiryForm.Meta.fields, "product_id", "estimated_quantity", "quote_summary")
        with transaction.atomic():
            if key in catalog and key.isascii() and key.isdecimal():
                inquiry.product_id = (
                    PublicProduct.objects.select_for_update().filter(pk=int(key))
                    .values_list("pk", flat=True).first()
                )
            WholesaleInquiry.objects.get_or_create(
                submission_id=data["submission_id"],
                defaults={name: getattr(inquiry, name) for name in fields},
            )
        if ajax:
            return JsonResponse({
                "message": "Thank you. Your wholesale inquiry has been received.",
                "submission_id": uuid4(),
            })
        request.session["kripa_inquiry_received"] = True
        return redirect("website:quote")
    if is_post and ajax:
        return JsonResponse({"errors": form.errors.get_json_data()}, status=400)

    return render(request, "website/quote.html", {
        "form": form,
        "received": request.session.pop("kripa_inquiry_received", False) if not is_post else False,
    }, status=400 if is_post else 200)


@login_required
@permission_required("website.view_wholesaleinquiry", raise_exception=True)
@never_cache
@require_safe
def inquiry_list(request):
    status = request.GET.get("status", "")
    inquiries = WholesaleInquiry.objects.select_related("product__finished_good")
    if status in WholesaleInquiry.Status.values:
        inquiries = inquiries.filter(status=status)
    return render(request, "website/ims_inquiries.html", {
        "page": Paginator(inquiries, 20).get_page(request.GET.get("page")),
        "status": status,
        "statuses": WholesaleInquiry.Status.choices,
    })
