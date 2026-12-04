from decimal import Decimal
from functools import wraps
from uuid import uuid4
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from website.models import PublicProduct
from website.pricing import MAX_QUANTITY, sample_cards

from .forms import CartForm, CheckoutForm, CustomerLoginForm, FeedbackForm, RegistrationForm, customer_username
from .models import MAX_PACKS, Listing, Order, OrderLine

CART_KEY = "kripa_shop_cart"
REFERENCE_KEY = "kripa_shop_reference"
BUY_NOW_KEY = "kripa_shop_buy_now"
BUY_NOW_REFERENCE_KEY = "kripa_shop_buy_now_reference"
MAX_CART_LINES = 50


def listings(*, include_unavailable=False):
    items = Listing.objects.filter(product__is_published=True)
    if not include_unavailable:
        items = items.filter(available=True)
    return items.select_related("product__finished_good").order_by(
        "-product__is_featured", "product__name", "pk"
    )


def customer_required(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            from django.contrib.auth.views import redirect_to_login

            return redirect_to_login(request.get_full_path(), reverse("shop:login"))
        if not request.user.get_username().startswith("shop:") or request.user.is_staff:
            raise PermissionDenied("Please use a customer account.")
        return view(request, *args, **kwargs)
    return wrapped


class CustomerLogin(LoginView):
    template_name = "shop/account.html"
    authentication_form = CustomerLoginForm
    next_page = "shop:orders"
    extra_context = {"heading": "Customer sign-in"}


@never_cache
@require_http_methods(["GET", "POST"])
def register(request):
    next_url = request.POST.get("next") or request.GET.get("next") or ""
    if not url_has_allowed_host_and_scheme(next_url, {request.get_host()}, require_https=request.is_secure()):
        next_url = ""
    form = RegistrationForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            with transaction.atomic():
                user = get_user_model().objects.create_user(
                    username=customer_username(data["email"]), email=data["email"],
                    first_name=data["name"], password=data["password"],
                )
        except IntegrityError:
            form.add_error("email", "An account already uses this email.")
        else:
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            return redirect(next_url or "shop:orders")
    return render(request, "shop/account.html", {
        "form": form, "heading": "Create a customer account", "registering": True, "next": next_url,
    })


@never_cache
@require_safe
def catalog(request):
    category = request.GET.get("category", "")
    if category not in PublicProduct.Category.values:
        category = ""
    search = request.GET.get("q", "").strip()[:120]
    preview = not PublicProduct.objects.exists()
    items = listings(include_unavailable=True)
    if category:
        items = items.filter(product__category=category)
    if search:
        items = items.filter(product__name__icontains=search)
    if preview:
        items = [
            product for product in sample_cards().values()
            if (not category or product["category"] == category)
            and (not search or search.casefold() in product["name"].casefold())
        ]

    page = Paginator(items, 36).get_page(request.GET.get("page"))
    cards = list(page) if preview else [
        {
            "id": str(item.product_id), "listing_id": item.pk, "name": item.product.name,
            "category": item.product.category, "category_label": item.product.get_category_display(),
            "catalog_image": item.product.catalog_image,
            "photo_url": item.product.photo_url or item.photo_url,
            "description": item.product.description or item.description,
            "gsm": item.product.gsm, "ruling": item.product.get_ruling_type_display(),
            "pages": item.product.page_options, "retail_price": item.effective_price,
            "units_per_pack": item.units_per_pack,
            "available": item.available, "is_sample": item.product.is_sample,
        }
        for item in page
    ]
    return render(request, "shop/catalog.html", {
        "page": page, "cards": cards, "preview": preview,
        "categories": PublicProduct.Category.choices, "category": category, "search": search,
        "max_packs": MAX_PACKS,
    })


@never_cache
@require_safe
def detail(request, pk):
    return render(request, "shop/detail.html", {
        "item": get_object_or_404(listings(include_unavailable=True), pk=pk),
        "max_packs": MAX_PACKS,
    })


def cart_rows(request, lock=False, *, cart_key=CART_KEY):
    stored = request.session.get(cart_key, {})
    query = listings().filter(pk__in=stored)
    if lock:
        # Select only the listing lock. Its stock relation is nullable.
        query = query.select_related("product__finished_good").select_for_update(of=("self", "product"))
    rows = []
    for listing in query:
        packs = stored[str(listing.pk)]
        rows.append({"item": listing, "packs": packs, "amount": listing.effective_price * packs})
    return rows, len(rows) != len(stored)


def subtotal(rows):
    return sum((row["amount"] for row in rows), Decimal("0.00"))


@never_cache
@require_safe
def cart(request):
    rows, unavailable = cart_rows(request)
    if unavailable:
        request.session[CART_KEY] = {str(row["item"].pk): row["packs"] for row in rows}
        request.session.pop(REFERENCE_KEY, None)
    return render(request, "shop/cart.html", {"rows": rows, "subtotal": subtotal(rows), "unavailable": unavailable, "recommendations": listings()[:3]})


@require_POST
def update_cart(request, pk):
    form = CartForm({"packs": 0} if "remove" in request.POST else request.POST)
    if not form.is_valid():
        return render(request, "shop/cart_error.html", {"form": form}, status=400)
    packs = form.cleaned_data["packs"]
    action = request.POST.get("action")
    if action in {"add", "buy", "quote"} and packs < 1:
        form.add_error("packs", "Enter a quantity of at least 1.")
        return render(request, "shop/cart_error.html", {"form": form}, status=400)
    if action == "quote":
        item = get_object_or_404(listings(include_unavailable=True), pk=pk)
        pieces = packs * item.units_per_pack
        if pieces > MAX_QUANTITY:
            form.add_error("packs", f"Choose a quantity of up to {MAX_QUANTITY:,} pieces per quote.")
            return render(request, "shop/cart_error.html", {"form": form}, status=400)
        params = urlencode({"product": item.product_id, "quantity": pieces})
        return redirect(f"{reverse('website:quote')}?{params}")
    key = str(pk)
    if action == "buy":
        get_object_or_404(listings(), pk=pk)
        request.session[BUY_NOW_KEY] = {key: packs}
        request.session.pop(BUY_NOW_REFERENCE_KEY, None)
        return redirect("shop:buy_now")

    stored = request.session.get(CART_KEY, {})
    if packs:
        get_object_or_404(listings(), pk=pk)
        if action == "add":
            packs += stored.get(key, 0)
        if packs > MAX_PACKS or (key not in stored and len(stored) >= MAX_CART_LINES):
            form.add_error("packs", f"Use at most {MAX_PACKS:,} packs per product and {MAX_CART_LINES} products per cart.")
            return render(request, "shop/cart_error.html", {"form": form}, status=400)
        stored[key] = packs
    else:
        stored.pop(key, None)
    request.session[CART_KEY] = stored
    request.session.pop(REFERENCE_KEY, None)
    return_to = request.POST.get("return_to", "")
    if action == "add":
        detail_url = reverse("shop:detail", args=[pk])
        if return_to == detail_url or return_to.split("?", 1)[0] == reverse("shop:catalog"):
            messages.success(request, "Added to your cart.", extra_tags="shop-cart")
            return redirect(return_to)
    return redirect("shop:cart")


@never_cache
@customer_required
@require_http_methods(["GET", "POST"])
def checkout(request, buy_now=False):
    cart_key = BUY_NOW_KEY if buy_now else CART_KEY
    reference_key = BUY_NOW_REFERENCE_KEY if buy_now else REFERENCE_KEY
    return_route = "shop:catalog" if buy_now else "shop:cart"
    is_post = request.method == "POST"
    if reference_key not in request.session:
        request.session[reference_key] = str(uuid4())
    reference = request.session[reference_key]
    with transaction.atomic():
        rows, unavailable = cart_rows(request, lock=is_post, cart_key=cart_key)
        total = subtotal(rows)
        form = CheckoutForm(request.POST if is_post else None, initial={
            "name": request.user.first_name, "reference": reference, "expected_subtotal": total,
        })
        if is_post and form.is_valid():
            data = form.cleaned_data
            existing = Order.objects.filter(reference=data["reference"], customer=request.user).first()
            if existing:
                return redirect("shop:order", pk=existing.pk)
            if not rows or unavailable or str(data["reference"]) != reference:
                return redirect(return_route)
            if data["expected_subtotal"] != total:
                form.add_error(None, "A product price changed. Review the updated subtotal and submit again.")
                data_with_new_subtotal = form.data.copy()
                data_with_new_subtotal["expected_subtotal"] = total
                form.data = data_with_new_subtotal
            else:
                order = form.save(commit=False)
                order.reference = data["reference"]
                order.customer = request.user
                order.email = request.user.email
                order.subtotal = total
                order.save()
                OrderLine.objects.bulk_create([
                    OrderLine(
                        order=order, listing=row["item"], product_name=row["item"].product.name,
                        ims_sku=row["item"].product.finished_good.sku if row["item"].product.finished_good else "",
                        packs=row["packs"], units_per_pack=row["item"].units_per_pack, price=row["item"].effective_price,
                    )
                    for row in rows
                ])
                request.session.pop(cart_key, None)
                request.session.pop(reference_key, None)
                return redirect("shop:order", pk=order.pk)
        if not rows or unavailable:
            return redirect(return_route)
    return render(request, "shop/checkout.html", {"form": form, "subtotal": total, "rows": rows, "buy_now": buy_now})


@never_cache
@customer_required
@require_safe
def orders(request):
    page = Paginator(Order.objects.filter(customer=request.user), 20).get_page(request.GET.get("page"))
    return render(request, "shop/orders.html", {"page": page, "recommendations": listings()[:3]})


@never_cache
@customer_required
@require_http_methods(["GET", "HEAD", "POST"])
def order_detail(request, pk):
    order = get_object_or_404(Order.objects.prefetch_related("lines"), pk=pk, customer=request.user)
    can_review = order.status == Order.Status.RECEIVED and order.feedback_at is None
    is_post = request.method == "POST"
    if is_post and not can_review:
        return redirect("shop:order", pk=pk)
    form = FeedbackForm(request.POST if is_post else None) if can_review else None
    if is_post and form.is_valid():
        Order.objects.filter(
            pk=pk, customer=request.user, status=Order.Status.RECEIVED, feedback_at__isnull=True,
        ).update(
            feedback_rating=form.cleaned_data["rating"], feedback_comment=form.cleaned_data["feedback"],
            feedback_at=timezone.now(),
        )
        return redirect("shop:order", pk=pk)
    return render(request, "shop/order.html", {"order": order, "feedback_form": form},
                  status=400 if is_post else 200)
