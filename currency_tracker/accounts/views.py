from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from converter.models import ConversionHistory, FavoritePair, RateAlert

from .forms import EmailUpdateForm, ProfileForm, RegisterForm


def register_view(request):
    if request.user.is_authenticated:
        return redirect("converter:home")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Welcome aboard, {user.username}! Your account is ready.")
            return redirect("converter:home")
    else:
        form = RegisterForm()

    return render(request, "accounts/register.html", {"form": form})


@login_required
def profile_view(request):
    profile = request.user.profile

    if request.method == "POST":
        if "save_profile" in request.POST:
            profile_form = ProfileForm(request.POST, instance=profile)
            account_form = EmailUpdateForm(instance=request.user)
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, "Preferences updated.")
                return redirect("accounts:profile")
        else:
            account_form = EmailUpdateForm(request.POST, instance=request.user)
            profile_form = ProfileForm(instance=profile)
            if account_form.is_valid():
                account_form.save()
                messages.success(request, "Account details updated.")
                return redirect("accounts:profile")
    else:
        profile_form = ProfileForm(instance=profile)
        account_form = EmailUpdateForm(instance=request.user)

    context = {
        "profile_form": profile_form,
        "account_form": account_form,
        "recent_conversions": ConversionHistory.objects.filter(user=request.user)[:5],
        "favorites_count": FavoritePair.objects.filter(user=request.user).count(),
        "active_alerts_count": RateAlert.objects.filter(user=request.user, is_active=True).count(),
    }
    return render(request, "accounts/profile.html", context)
