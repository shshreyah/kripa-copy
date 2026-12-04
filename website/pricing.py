"""Public catalog and estimate rules. Monetary amounts use integer paisa."""

from decimal import Decimal

from .models import PublicProduct
from .sample_catalog import CATALOG

MIN_QUANTITY = 500
SLIDER_MAXIMUM = 50_000
MAX_QUANTITY = 1_000_000
PAPER_OPTIONS = (60, 70, 80)
PAGES = (80, 120, 160, 240)
DISCOUNT_TIERS = ((50_000, 14), (10_000, 10), (5_000, 7), (2_000, 4), (500, 0))

RULES = {
    "discountTiers": DISCOUNT_TIERS,
    "gsmPaisa": 35,
    "pagePaisa": 20,
    "logoPaisa": 450,
}

def sample_cards():
    return {
        f"sample-{key}": product_card(
            f"sample-{key}", name, category, gsm, ruling, [pages] if pages else [], price * 80,
            featured=key in {"single", "graph", "four", "drawing"},
        ) | {
            "catalog_image": key, "photo_url": "", "description": description,
            "retail_price": Decimal(price), "units_per_pack": 1,
        }
        for key, name, category, ruling, gsm, pages, price, description in CATALOG
    }


def product_card(key, name, category, gsm, ruling, pages, price, featured=False):
    return {
        "id": str(key),
        "name": name,
        "category": category,
        "category_label": PublicProduct.Category(category).label,
        "gsm": gsm,
        "ruling": PublicProduct.Ruling(ruling).label,
        "pages": sorted(pages),
        "paper_options": sorted(set(PAPER_OPTIONS) | ({gsm} if gsm is not None else set())),
        "base_paisa": price,
        "featured": featured,
    }


def get_catalog():
    products = list(PublicProduct.objects.filter(is_published=True).select_related("listing"))
    if products or PublicProduct.objects.exists():
        return {
            str(product.pk): product_card(
                product.pk, product.name, product.category, product.gsm, product.ruling_type,
                product.page_options, int(product.base_wholesale_price * 100), product.is_featured,
            ) | {
                "photo_url": product.photo_url or (product.listing.photo_url if hasattr(product, "listing") else ""),
                "catalog_image": product.catalog_image,
                "retail_price": product.listing.effective_price if hasattr(product, "listing") else product.retail_price,
                "description": product.description,
                "units_per_pack": product.listing.units_per_pack if hasattr(product, "listing") else 1,
            }
            for product in products
        }
    return sample_cards()


def estimate(product, gsm, pages, logo, quantity):
    discount = next(percent for minimum, percent in DISCOUNT_TIERS if quantity >= minimum)
    subtotal = (
        product["base_paisa"]
        + max(0, gsm - (product["gsm"] or gsm)) * RULES["gsmPaisa"]
        + (pages - product["pages"][0]) * RULES["pagePaisa"]
        + int(logo) * RULES["logoPaisa"]
    )
    unit = (subtotal * (100 - discount) + 50) // 100
    return unit, discount, unit * quantity


def money(paisa):
    return f"NPR {paisa // 100:,}.{paisa % 100:02d}"


def quote_summary(product, gsm, pages, logo, quantity, amounts):
    unit, discount, total = amounts
    return "\n".join((
        product["name"],
        f"{gsm} GSM · {pages} pages · {product['ruling']} · Cover logo: {'Yes' if logo else 'No'}",
        f"{quantity:,} units · {discount}% volume discount",
        f"{money(unit)} per unit · {money(total)} estimated total",
        "Excludes applicable taxes and delivery.",
    ))
