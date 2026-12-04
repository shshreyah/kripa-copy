from django import template

from shop.views import CART_KEY

register = template.Library()


@register.simple_tag(takes_context=True)
def shop_context(context):
    request = context["request"]
    user = request.user
    return {
        "shop_cart_count": sum(request.session.get(CART_KEY, {}).values()),
        "shop_customer": user.is_authenticated and user.get_username().startswith("shop:") and not user.is_staff,
    }
