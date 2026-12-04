import re

from django import forms

from .models import WholesaleInquiry
from .pricing import MAX_QUANTITY, MIN_QUANTITY, estimate


class InquiryForm(forms.ModelForm):
    submission_id = forms.UUIDField(widget=forms.HiddenInput)
    requested_product = forms.CharField(required=False, max_length=40, widget=forms.HiddenInput)
    requested_quantity = forms.IntegerField(
        label="Quantity (pieces)", required=False, min_value=1, max_value=MAX_QUANTITY,
    )
    product_key = forms.CharField(required=False, max_length=40, widget=forms.HiddenInput)
    gsm = forms.IntegerField(required=False, min_value=60, max_value=100, widget=forms.HiddenInput)
    pages = forms.IntegerField(required=False, min_value=1, max_value=1000, widget=forms.HiddenInput)
    logo = forms.BooleanField(required=False, widget=forms.HiddenInput)
    quantity = forms.IntegerField(
        required=False, min_value=MIN_QUANTITY, max_value=MAX_QUANTITY, widget=forms.HiddenInput
    )
    estimate_unit = forms.IntegerField(required=False, min_value=1, widget=forms.HiddenInput)
    estimate_total = forms.IntegerField(required=False, min_value=1, widget=forms.HiddenInput)

    class Meta:
        model = WholesaleInquiry
        fields = ("contact_name", "organization", "phone", "district", "order_details")
        labels = {"contact_name": "Full Name", "order_details": "Order Details"}
        widgets = {
            "contact_name": forms.TextInput(attrs={"autocomplete": "name"}),
            "organization": forms.TextInput(attrs={"autocomplete": "organization"}),
            "phone": forms.TextInput(attrs={"type": "tel", "autocomplete": "tel"}),
            "district": forms.TextInput(attrs={"autocomplete": "address-level2"}),
            "order_details": forms.Textarea(attrs={
                "rows": 4, "placeholder": "Tell us about the products, quantities or delivery date you need.",
            }),
        }

    def __init__(self, *args, catalog, **kwargs):
        super().__init__(*args, **kwargs)
        self.catalog = catalog
        self.quote_product = None
        self.quote_amounts = None

    def clean_phone(self):
        phone = self.cleaned_data["phone"]
        digits = sum(character.isascii() and character.isdigit() for character in phone)
        if not re.fullmatch(r"\+?[0-9 ()-]+", phone) or not 7 <= digits <= 15:
            raise forms.ValidationError("Enter a phone number with 7 to 15 digits.")
        return phone

    def clean(self):
        data = super().clean()
        key = data.get("product_key")
        if not key:
            return data
        product = self.catalog.get(key)
        if (
            not product
            or data.get("gsm") not in product["paper_options"]
            or data.get("pages") not in product["pages"]
            or data.get("quantity") is None
        ):
            raise forms.ValidationError("This estimate is no longer available. Recalculate it or clear it.")
        amounts = estimate(product, data["gsm"], data["pages"], data["logo"], data["quantity"])
        if (data.get("estimate_unit"), data.get("estimate_total")) != (amounts[0], amounts[2]):
            raise forms.ValidationError("The estimate has changed. Refresh the page to update the price.")
        self.quote_product = product
        self.quote_amounts = amounts
        return data
