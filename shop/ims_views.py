from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe

from .forms import StatusForm
from .models import Order


@login_required
@permission_required("shop.view_order", raise_exception=True)
@never_cache
@require_safe
def order_queue(request):
    query = request.GET.get("q", "").strip()[:100]
    status = request.GET.get("status", "")
    orders = Order.objects.all()
    if status in Order.Status.values:
        orders = orders.filter(status=status)
    if query:
        lookup = Q(name__icontains=query) | Q(phone__icontains=query)
        order_number = query.upper().removeprefix("KG-")
        if order_number.isascii() and order_number.isdecimal() and len(order_number) <= 18:
            lookup |= Q(pk=int(order_number))
        orders = orders.filter(lookup)
    return render(request, "shop/ims_orders.html", {
        "page": Paginator(orders, 25).get_page(request.GET.get("page")),
        "statuses": Order.Status.choices, "status": status, "query": query,
        "new_count": Order.objects.filter(status=Order.Status.PENDING).count(),
    })


@login_required
@permission_required("shop.view_order", raise_exception=True)
@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def order_detail(request, pk):
    is_post = request.method == "POST"
    can_change = request.user.has_perm("shop.change_order")
    form = None
    if is_post:
        if not can_change:
            raise PermissionDenied
        with transaction.atomic():
            order = get_object_or_404(Order.objects.select_for_update().prefetch_related("lines"), pk=pk)
            form = StatusForm(request.POST, current_status=order.status)
            if form.is_valid():
                order.status = form.cleaned_data["status"]
                order.save(update_fields=["status"])
                messages.success(request, f"Order {order} updated to {order.get_status_display()}.")
                return redirect("ims:website_order", pk=pk)
    else:
        order = get_object_or_404(Order.objects.prefetch_related("lines"), pk=pk)
        if can_change and order.status in Order.NEXT_STATUSES:
            form = StatusForm(current_status=order.status)

    return render(request, "shop/ims_order.html", {"order": order, "form": form},
                  status=400 if is_post else 200)
