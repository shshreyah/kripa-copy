from django.db import migrations


def ensure_listings(apps, schema_editor):
    alias = schema_editor.connection.alias
    product = apps.get_model("website", "PublicProduct")
    listing = apps.get_model("shop", "Listing")
    unlisted = product.objects.using(alias).exclude(pk__in=listing.objects.using(alias).values("product_id"))
    listing.objects.using(alias).bulk_create(
        [listing(product_id=pk, price=price) for pk, price in unlisted.values_list("pk", "base_wholesale_price")],
        ignore_conflicts=True,
    )


class Migration(migrations.Migration):
    dependencies = [
        ("website", "0002_shared_catalog"),
        ("shop", "0002_order_tracking"),
    ]
    operations = [migrations.RunPython(ensure_listings, migrations.RunPython.noop)]
