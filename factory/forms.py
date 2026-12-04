"""Forms for inventory, business contacts, production batches, and sales."""

from django import forms
from django.core.exceptions import ValidationError
from django.forms import BaseFormSet, formset_factory

from .models import (
    MIN_QUANTITY,
    ZERO,
    Customer,
    FinishedGood,
    MaterialReceipt,
    ProductionBatch,
    RawMaterial,
    Sale,
    Supplier,
)

MAX_TRANSACTION_LINES = 100
MAX_PIECES = 2_147_483_647


class BootstrapFields:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if not widget.is_hidden:
                style = "form-select" if isinstance(widget, forms.Select) else "form-control"
                widget.attrs["class"] = f"{widget.attrs.get('class', '')} {style}".strip()


class SupplierForm(BootstrapFields, forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ("name", "contact_person", "phone", "email", "address", "pan_vat_number")
        widgets = {"address": forms.Textarea(attrs={"rows": 2})}


class CustomerForm(BootstrapFields, forms.ModelForm):
    class Meta:
        model = Customer
        fields = (
            "name", "customer_type", "contact_person", "phone", "email", "address",
            "pan_vat_number",
        )
        widgets = {"address": forms.Textarea(attrs={"rows": 2})}


class RawMaterialForm(BootstrapFields, forms.ModelForm):
    class Meta:
        model = RawMaterial
        fields = (
            "sku", "name", "category", "gsm", "size", "unit", "supplier", "quantity",
            "reorder_level", "unit_cost",
        )
        labels = {"quantity": "Stock in the selected unit"}


class FinishedGoodForm(BootstrapFields, forms.ModelForm):
    class Meta:
        model = FinishedGood
        fields = (
            "sku", "name", "category", "size", "ruling", "page_count", "quantity",
            "reorder_level", "unit_cost", "selling_price",
        )


class ProductionBatchForm(BootstrapFields, forms.ModelForm):
    class Meta:
        model = ProductionBatch
        fields = ("production_date", "notes")
        widgets = {
            "production_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }


class SaleForm(BootstrapFields, forms.ModelForm):
    class Meta:
        model = Sale
        fields = ("customer", "sale_date", "notes")
        widgets = {
            "sale_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }


class BatchMaterialForm(BootstrapFields, forms.Form):
    material = forms.ModelChoiceField(queryset=RawMaterial.objects.all())
    quantity = forms.DecimalField(
        min_value=MIN_QUANTITY, max_digits=12, decimal_places=3,
        label="Quantity in the material's stock unit",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["material"].label_from_instance = self.material_label

    @staticmethod
    def material_label(material):
        return f"{material} ({material.get_unit_display()})"


class ProductQuantityForm(BootstrapFields, forms.Form):
    product = forms.ModelChoiceField(queryset=FinishedGood.objects.all())
    quantity = forms.IntegerField(min_value=1, max_value=MAX_PIECES)
    pack_unit = forms.ChoiceField(
        label="Quantity unit", choices=(("pieces", "Pieces"), ("dozens", "Dozens")),
        initial="pieces",
    )

    def clean(self):
        data = super().clean()
        if "quantity" in data and "pack_unit" in data:
            quantity = data["quantity"]
            if data["pack_unit"] == "dozens":
                quantity *= 12
            if quantity > MAX_PIECES:
                self.add_error("quantity", "The converted quantity exceeds the stock limit.")
            else:
                data["quantity"] = quantity
        return data


class SaleLineForm(ProductQuantityForm):
    unit_price = forms.DecimalField(
        required=False, min_value=ZERO, max_digits=12, decimal_places=2,
        label="Unit price per piece (NPR)",
        help_text="Leave blank to use the product's current selling price.",
    )


class DistinctLineFormSet(BaseFormSet):
    item_field = "product"

    def clean(self):
        super().clean()
        seen = set()
        for form in self.forms:
            if form.cleaned_data.get("DELETE") or form.errors:
                continue
            item = form.cleaned_data.get(self.item_field)
            if item is not None:
                if item.pk in seen:
                    form.add_error(self.item_field, "Combine quantities into one line for this item.")
                seen.add(item.pk)

    def cleaned_rows(self):
        if not self.is_valid():
            raise ValidationError("Correct the line items before posting this record.")
        return [row for row in self.cleaned_data if row and not row.get("DELETE")]


class DistinctMaterialFormSet(DistinctLineFormSet):
    item_field = "material"


formset_options = {
    "extra": 1,
    "min_num": 1,
    "max_num": MAX_TRANSACTION_LINES,
    "absolute_max": MAX_TRANSACTION_LINES + 1,
    "validate_min": True,
    "validate_max": True,
    "can_delete": True,
}

BatchMaterialFormSet = formset_factory(
    BatchMaterialForm, formset=DistinctMaterialFormSet, **formset_options
)
BatchOutputFormSet = formset_factory(
    ProductQuantityForm, formset=DistinctLineFormSet, **formset_options
)
SaleLineFormSet = formset_factory(
    SaleLineForm, formset=DistinctLineFormSet, **formset_options
)


class MaterialReceiptForm(BootstrapFields, forms.ModelForm):
    class Meta:
        model = MaterialReceipt
        fields = ("material", "supplier", "receipt_date", "quantity", "unit_cost", "reference", "notes")
        widgets = {
            "receipt_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }
        labels = {"quantity": "Quantity in the material's stock unit"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["material"].label_from_instance = BatchMaterialForm.material_label
