from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from converter.currency_data import currency_choices

from .models import Profile


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    base_currency = forms.ChoiceField(choices=currency_choices(), initial="USD")

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2", "base_currency"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            profile = user.profile
            profile.base_currency = self.cleaned_data["base_currency"]
            profile.save()
        return user


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["base_currency", "theme", "notify_by_email"]
        widgets = {
            "base_currency": forms.Select(attrs={"class": "form-control"}),
            "theme": forms.Select(attrs={"class": "form-control"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["base_currency"].choices = currency_choices()


class EmailUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["email", "first_name", "last_name"]
        widgets = {
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
        }
