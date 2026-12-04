from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import PublicProduct


@receiver(post_save, sender=PublicProduct)
def make_shop_listing(sender, instance, created, raw, using, **kwargs):
    if raw:
        return
    from shop.models import Listing

    Listing.objects.using(using).get_or_create(
        product=instance, defaults={"price": instance.base_wholesale_price}
    )
