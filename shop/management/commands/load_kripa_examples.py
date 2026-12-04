from datetime import timedelta
from decimal import Decimal
from secrets import token_urlsafe
from uuid import NAMESPACE_URL, uuid5

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from factory.models import Customer, FinishedGood, MaterialReceipt, ProductionBatch, RawMaterial, Sale, Supplier
from factory.services import post_material_receipt, post_production, post_sale
from shop.forms import customer_username
from shop.models import Listing, Order, OrderLine
from website.models import PublicProduct, WholesaleInquiry
from website.sample_catalog import CATALOG

SAMPLE_EMAIL = "buyer@kripa-demo.example"


RAW = (
    ("Maple Paper Supply", "Rina Demo", "Cream Writing Paper", "paper", 70, "A4", "ream", "280"),
    ("Lakeside Cover Supply", "Bikash Demo", "Grey Cover Board", "cover", None, "A3", "piece", "18"),
    ("Valley Binding Supply", "Asha Demo", "Binding Wire", "wire", None, "0.55 mm", "kg", "260"),
)

CUSTOMERS = (
    ("Demo Lakeside School", "Mina Demo", "school"),
    ("Demo Seti Stationery", "Raju Demo", "retailer"),
    ("Demo Gharipatan Office", "Nima Demo", "other"),
)


def sample_id(kind, number):
    return uuid5(NAMESPACE_URL, f"kripa-ims-demo.example/{kind}/{number}")


def add_catalog():
    products = {}
    for key, name, category, ruling, gsm, pages, price, description in CATALOG:
        stock, _ = FinishedGood.objects.get_or_create(sku=f"DEMO-KG-{key.upper()}", defaults={
            "name": f"{name} [Demo]",
            "category": {"school": "exercise_book", "register": "register"}.get(category, "stationery"),
            "size": "30 mL" if gsm is None else ("A4" if key in ("drawing", "spiral") else "175 × 235 mm"),
            "ruling": {"single": "single", "four": "four", "plain": "blank", "graph": "grid",
                       "square": "grid", "math": "grid", "na": "na"}.get(ruling, "other"),
            "page_count": pages, "quantity": 70, "reorder_level": 15,
            "unit_cost": Decimal(price) * Decimal(".60"), "selling_price": price,
        })
        product = PublicProduct.objects.filter(finished_good=stock).first()
        if product is None:
            product = PublicProduct.objects.filter(
                catalog_image=key, name=name, finished_good__isnull=True, is_sample=True,
            ).first()
            if product:
                product.finished_good = stock
                product.save(update_fields=["finished_good"])
        if product is None:
            product = PublicProduct.objects.create(
                finished_good=stock, name=name, category=category, ruling_type=ruling, gsm=gsm,
                page_options=[pages] if pages else [], base_wholesale_price=Decimal(price) * Decimal(".80"),
                retail_price=price, description=description, catalog_image=key,
                is_sample=True, is_featured=key in {"single", "four", "graph", "drawing"},
            )
        products[key] = (product, stock)
    return products


class Command(BaseCommand):
    help = "Load the Kripa sample catalog and three sample records per operational IMS section."

    def add_arguments(self, parser):
        parser.add_argument("--catalog-only", action="store_true", help="Skip sample transactions and the demo buyer.")

    @transaction.atomic
    def handle(self, *args, **options):
        admin = get_user_model().objects.filter(is_superuser=True, is_active=True).order_by("pk").first()
        if not options["catalog_only"] and admin is None:
            raise CommandError("Create or enable your IMS superuser first, or run with --catalog-only.")
        products = add_catalog()
        if options["catalog_only"]:
            self.stdout.write(self.style.SUCCESS("28 sample catalog products are available in Products and Shop."))
            return

        buyer, created = get_user_model().objects.get_or_create(
            username=customer_username(SAMPLE_EMAIL), defaults={"email": SAMPLE_EMAIL, "first_name": "Kripa Demo Buyer"},
        )
        if created:
            password = token_urlsafe(14)
            buyer.set_password(password)
            buyer.save(update_fields=["password"])
        today = timezone.localdate()

        for i, key in enumerate(("single", "four", "graph"), start=1):
            product, stock = products[key]
            day = today - timedelta(days=3 - i)
            supplier_name, supplier_contact, material_name, material_type, gsm, size, unit, cost = RAW[i - 1]
            supplier, _ = Supplier.objects.get_or_create(name=f"Demo {supplier_name}", defaults={
                "contact_person": supplier_contact, "phone": f"00000001{i:02}",
                "email": f"supplier{i}@kripa-demo.example", "address": "Majheripatan, Pokhara, Kaski",
                "pan_vat_number": f"00000010{i}",
            })
            material, _ = RawMaterial.objects.get_or_create(sku=f"DEMO-RM-{i:02}", defaults={
                "name": f"{material_name} [Demo]", "category": material_type, "gsm": gsm,
                "size": size, "unit": unit, "supplier": supplier, "quantity": Decimal("20"),
                "reorder_level": Decimal("5"), "unit_cost": Decimal(cost),
            })
            receipt_ref = f"DEMO-RECEIPT-{i:02}"
            if not MaterialReceipt.objects.filter(reference=receipt_ref).exists():
                post_material_receipt(user=admin, data={
                    "material": material, "supplier": supplier, "receipt_date": day,
                    "quantity": Decimal("10"), "unit_cost": Decimal(cost), "reference": receipt_ref,
                    "notes": "Demo delivery. Count verified on receipt.",
                })
            batch_note = f"[DEMO-BATCH-{i:02}] Paper checked, ruled, bound and counted."
            if not ProductionBatch.objects.filter(notes=batch_note).exists():
                post_production(user=admin, production_date=day, notes=batch_note,
                                materials=[{"material": material, "quantity": Decimal("2")}],
                                outputs=[{"product": stock, "quantity": 25}])
            customer_name, customer_contact, customer_type = CUSTOMERS[i - 1]
            customer, _ = Customer.objects.get_or_create(name=customer_name, defaults={
                "contact_person": customer_contact, "customer_type": customer_type,
                "phone": f"00000002{i:02}", "email": f"customer{i}@kripa-demo.example",
                "address": "Pokhara, Kaski, Nepal", "pan_vat_number": f"00000020{i}",
            })
            sale_note = f"[DEMO-SALE-{i:02}] Sample sale and invoice."
            if not Sale.objects.filter(notes=sale_note).exists():
                post_sale(user=admin, customer=customer, sale_date=day, notes=sale_note,
                          lines=[{"product": stock, "quantity": 5, "unit_price": stock.selling_price}])

            WholesaleInquiry.objects.get_or_create(submission_id=sample_id("quote", i), defaults={
                "contact_name": customer_contact, "organization": customer.name, "phone": customer.phone,
                "district": "Kaski", "order_details": f"Demo request for 60 units of {product.name} with delivery in Pokhara.",
                "estimated_quantity": 60, "quote_summary": f"Demo wholesale quote: NPR {product.base_wholesale_price * 60:.2f} before delivery.",
                "product": product, "status": ("new", "contacted", "converted")[i - 1],
            })
            listing = Listing.objects.get(product=product)
            order, new_order = Order.objects.get_or_create(reference=sample_id("order", i), defaults={
                "customer": buyer, "name": "Kripa Demo Buyer", "email": SAMPLE_EMAIL, "phone": "0000000501",
                "district": "Kaski", "address": "Majheripatan, Pokhara, Nepal",
                "notes": "Demo website order. Sample delivery instructions.",
                "subtotal": listing.effective_price * 3, "status": ("in_process", "dispatched", "received")[i - 1],
                "feedback_rating": 5 if i == 3 else None,
                "feedback_comment": "Demo feedback: books arrived in good condition." if i == 3 else "",
                "feedback_at": timezone.now() if i == 3 else None,
            })
            if new_order:
                OrderLine.objects.create(order=order, listing=listing, product_name=product.name,
                                         ims_sku=stock.sku, packs=3, units_per_pack=listing.units_per_pack,
                                         price=listing.effective_price)

        self.stdout.write(self.style.SUCCESS("Loaded 28 products and three examples per IMS section. Reports use the sample transactions."))
        self.stdout.write(f"Shop demo sign-in: {SAMPLE_EMAIL}")
        if created:
            self.stdout.write(f"Demo password (save it for local use): {password}")
        else:
            self.stdout.write("Use the demo password from the first run, or reset it through Django admin.")
