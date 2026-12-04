from decimal import Decimal

from django.db import migrations

from website.starter_catalog_v1 import STARTER_PRODUCTS


def publish_starter_products(apps, schema_editor):
    Product = apps.get_model("website", "PublicProduct")
    Listing = apps.get_model("shop", "Listing")
    alias = schema_editor.connection.alias
    products = Product.objects.using(alias)
    listings = Listing.objects.using(alias)
    starter_keys = {row[0] for row in STARTER_PRODUCTS}
    # Restore missing shop entries for catalog rows imported outside Admin.
    unlisted = products.exclude(pk__in=listings.values("product_id"))
    listings.bulk_create(
        [Listing(product_id=pk, price=retail if retail is not None else wholesale)
         for pk, retail, wholesale in unlisted.values_list("pk", "retail_price", "base_wholesale_price")],
        ignore_conflicts=True,
    )
    existing = list(products.values_list("pk", "catalog_image", "finished_good__sku", "is_sample"))
    editable_catalog = any(
        not is_sample and not (key in starter_keys and (sku or "").startswith("DEMO-KG-"))
        for _, key, sku, is_sample in existing
    )
    for pk, key, sku, is_sample in existing:
        if not is_sample and key in starter_keys and (sku or "").startswith("DEMO-KG-"):
            products.filter(pk=pk).update(is_sample=True)
    if editable_catalog:
        return

    existing_keys = {item[1] for item in existing}
    for key, name, category, ruling, gsm, pages, retail_price, description in STARTER_PRODUCTS:
        if key in existing_keys:
            continue
        product = products.create(
            name=name, category=category, gsm=gsm, ruling_type=ruling,
            page_options=[pages] if pages is not None else [],
            description=description, catalog_image=key, retail_price=retail_price,
            base_wholesale_price=Decimal(retail_price) * Decimal("0.80"),
            is_sample=True, is_published=True, is_featured=key in {"single", "graph", "drawing", "ledger"},
        )
        listings.create(product=product, price=retail_price, units_per_pack=1, available=True)


class Migration(migrations.Migration):
    dependencies = [
        ("shop", "0003_backfill_catalog"),
        ("website", "0003_mark_sample_products"),
    ]
    operations = [migrations.RunPython(publish_starter_products, migrations.RunPython.noop)]
