from django import forms

from .currency_data import currency_choices
from .models import FavoritePair, RateAlert


class ConversionForm(forms.Form):
    amount = forms.DecimalField(
        max_digits=20,
        decimal_places=6,
        min_value=0,
        initial=1,
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "any", "inputmode": "decimal"}),
    )
    from_currency = forms.ChoiceField(
        choices=[], widget=forms.Select(attrs={"class": "form-control currency-select"})
    )
    to_currency = forms.ChoiceField(
        choices=[], widget=forms.Select(attrs={"class": "form-control currency-select"})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        choices = currency_choices()
        self.fields["from_currency"].choices = choices
        self.fields["to_currency"].choices = choices


class FavoritePairForm(forms.ModelForm):
    class Meta:
        model = FavoritePair
        fields = ["base_currency", "target_currency"]
        widgets = {
            "base_currency": forms.Select(attrs={"class": "form-control"}),
            "target_currency": forms.Select(attrs={"class": "form-control"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["base_currency"].choices = currency_choices()
        self.fields["target_currency"].choices = currency_choices()

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("base_currency") == cleaned.get("target_currency"):
            raise forms.ValidationError("Base and target currencies must be different.")
        return cleaned


class RateAlertForm(forms.ModelForm):
    class Meta:
        model = RateAlert
        fields = ["base_currency", "target_currency", "condition", "target_rate"]
        widgets = {
            "base_currency": forms.Select(attrs={"class": "form-control"}),
            "target_currency": forms.Select(attrs={"class": "form-control"}),
            "condition": forms.Select(attrs={"class": "form-control"}),
            "target_rate": forms.NumberInput(attrs={"class": "form-control", "step": "any"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["base_currency"].choices = currency_choices()
        self.fields["target_currency"].choices = currency_choices()

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("base_currency") == cleaned.get("target_currency"):
            raise forms.ValidationError("Base and target currencies must be different.")
        return cleaned
