from django import forms
from django.contrib.auth import get_user_model, password_validation
from django.contrib.auth.forms import AuthenticationForm

from website.forms import InquiryForm

from .models import MAX_PACKS, Order


def customer_username(email):
    return f"shop:{email.strip().lower()}"


class CustomerLoginForm(AuthenticationForm):
    username = forms.EmailField(label="Email", max_length=145, widget=forms.EmailInput(attrs={"autocomplete": "email"}))

    def clean_username(self):
        return customer_username(self.cleaned_data["username"])

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if user.is_staff or user.is_superuser:
            raise forms.ValidationError("Use the staff portal for staff accounts.")


class RegistrationForm(forms.Form):
    name = forms.CharField(max_length=120)
    email = forms.EmailField(max_length=145, widget=forms.EmailInput(attrs={"autocomplete": "email"}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}), strip=False)
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}), strip=False,
    )

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if get_user_model().objects.filter(username=customer_username(email)).exists():
            raise forms.ValidationError("An account already uses this email. Sign in to continue.")
        return email

    def clean(self):
        data = super().clean()
        password = data.get("password")
        if password and data.get("confirm_password") != password:
            self.add_error("confirm_password", "Enter the same password again.")
        if password:
            user = get_user_model()(email=data.get("email", ""), first_name=data.get("name", ""))
            try:
                password_validation.validate_password(password, user)
            except forms.ValidationError as error:
                self.add_error("password", error)
        return data


class CartForm(forms.Form):
    packs = forms.IntegerField(min_value=0, max_value=MAX_PACKS)


class CheckoutForm(forms.ModelForm):
    reference = forms.UUIDField(widget=forms.HiddenInput)
    expected_subtotal = forms.DecimalField(
        max_digits=16, decimal_places=2, min_value=0, widget=forms.HiddenInput,
    )

    class Meta:
        model = Order
        fields = ("name", "phone", "district", "address", "notes")
        widgets = {
            "phone": forms.TextInput(attrs={"type": "tel", "autocomplete": "tel"}),
            "district": forms.TextInput(attrs={"autocomplete": "address-level2"}),
            "address": forms.Textarea(attrs={"rows": 3, "autocomplete": "street-address"}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }

    clean_phone = InquiryForm.clean_phone


class StatusForm(forms.Form):
    status = forms.ChoiceField(label="Move order to")

    def __init__(self, *args, current_status, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["status"].choices = [("", "Select a status")] + [
            (status.value, status.label) for status in Order.NEXT_STATUSES.get(current_status, ())
        ]
        self.fields["status"].widget.attrs["class"] = "form-select"


class FeedbackForm(forms.Form):
    rating = forms.TypedChoiceField(
        choices=[("", "Choose a rating")] + [(value, f"{value} / 5") for value in range(1, 6)],
        coerce=int,
    )
    feedback = forms.CharField(required=False, max_length=1000, widget=forms.Textarea(attrs={"rows": 3}))
