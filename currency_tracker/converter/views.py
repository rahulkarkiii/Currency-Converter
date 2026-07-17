import json
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import services
from .currency_data import enrich, load_currency_metadata
from .forms import ConversionForm, FavoritePairForm, RateAlertForm
from .models import ConversionHistory, FavoritePair, Notification, RateAlert


def _base_currency_for(request):
    if request.user.is_authenticated:
        return request.user.profile.base_currency
    return request.session.get("guest_base_currency", "USD")


def home_view(request):
    base = request.GET.get("base") or _base_currency_for(request)
    result = None
    rate = None
    is_live_conversion = True

    if request.method == "POST":
        form = ConversionForm(request.POST)
        if form.is_valid():
            amount = form.cleaned_data["amount"]
            from_currency = form.cleaned_data["from_currency"]
            to_currency = form.cleaned_data["to_currency"]
            try:
                result, rate, is_live_conversion = services.convert(from_currency, to_currency, amount)
                ConversionHistory.objects.create(
                    user=request.user if request.user.is_authenticated else None,
                    from_currency=from_currency,
                    to_currency=to_currency,
                    amount=amount,
                    rate=Decimal(str(rate)),
                    result=Decimal(str(result)),
                )
            except services.ExchangeRateAPIError as exc:
                messages.error(request, f"Conversion failed: {exc}")
            base = from_currency
    else:
        form = ConversionForm(initial={"from_currency": base, "to_currency": "EUR" if base != "EUR" else "USD"})

    popular_rates, popular_is_live, popular_targets = services.get_popular_pairs(base=base)
    popular_pairs = [
        {"currency": enrich(code), "rate": popular_rates.get(code)}
        for code in popular_targets
        if popular_rates.get(code) is not None
    ]

    favorites = []
    if request.user.is_authenticated:
        favorites = FavoritePair.objects.filter(user=request.user)[:6]

    context = {
        "form": form,
        "result": result,
        "rate": rate,
        "is_live_conversion": is_live_conversion,
        "base": base,
        "popular_pairs": popular_pairs,
        "popular_is_live": popular_is_live,
        "favorites": favorites,
        "all_currencies": [enrich(c) for c in sorted(load_currency_metadata().keys())],
    }
    return render(request, "converter/home.html", context)


@login_required
def history_view(request):
    conversions = ConversionHistory.objects.filter(user=request.user)[:100]
    return render(request, "converter/history.html", {"conversions": conversions})


@login_required
def favorites_view(request):
    if request.method == "POST":
        form = FavoritePairForm(request.POST)
        if form.is_valid():
            favorite, created = FavoritePair.objects.get_or_create(
                user=request.user,
                base_currency=form.cleaned_data["base_currency"],
                target_currency=form.cleaned_data["target_currency"],
            )
            if created:
                messages.success(request, f"Added {favorite.base_currency}/{favorite.target_currency} to favorites.")
            else:
                messages.info(request, "That pair is already in your favorites.")
            return redirect("converter:favorites")
    else:
        form = FavoritePairForm()

    favorites = FavoritePair.objects.filter(user=request.user)
    rates_by_pair = {}
    for fav in favorites:
        rates, is_live = services.get_live_rates(base=fav.base_currency, symbols=[fav.target_currency])
        rates_by_pair[fav.id] = {
            "rate": rates.get(fav.target_currency),
            "is_live": is_live,
            "base": enrich(fav.base_currency),
            "target": enrich(fav.target_currency),
        }

    return render(
        request,
        "converter/favorites.html",
        {"form": form, "favorites": favorites, "rates_by_pair": rates_by_pair},
    )


@login_required
@require_POST
def remove_favorite(request, pk):
    favorite = get_object_or_404(FavoritePair, pk=pk, user=request.user)
    favorite.delete()
    messages.success(request, "Removed from favorites.")
    return redirect("converter:favorites")


@login_required
def alerts_view(request):
    if request.method == "POST":
        form = RateAlertForm(request.POST)
        if form.is_valid():
            alert = form.save(commit=False)
            alert.user = request.user
            rates, _ = services.get_live_rates(base=alert.base_currency, symbols=[alert.target_currency])
            alert.last_checked_rate = rates.get(alert.target_currency)
            alert.save()
            messages.success(request, "Alert created — we'll let you know when it fires.")
            return redirect("converter:alerts")
    else:
        form = RateAlertForm()

    alerts = RateAlert.objects.filter(user=request.user)

    # Cheap on-demand check: refresh current rates and flip any that now qualify.
    for alert in alerts.filter(is_active=True):
        rates, _ = services.get_live_rates(base=alert.base_currency, symbols=[alert.target_currency])
        current_rate = rates.get(alert.target_currency)
        if current_rate is not None and alert.check_and_trigger(current_rate):
            Notification.objects.create(
                user=request.user,
                message=(
                    f"{alert.base_currency}/{alert.target_currency} just "
                    f"{'rose above' if alert.condition == 'above' else 'fell below'} "
                    f"{alert.target_rate} (now {current_rate:.4f})"
                ),
            )

    return render(request, "converter/alerts.html", {"form": form, "alerts": alerts})


@login_required
@require_POST
def remove_alert(request, pk):
    alert = get_object_or_404(RateAlert, pk=pk, user=request.user)
    alert.delete()
    messages.success(request, "Alert removed.")
    return redirect("converter:alerts")


@login_required
@require_POST
def mark_notifications_read(request):
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return redirect(request.META.get("HTTP_REFERER", "converter:home"))


def currency_detail_view(request, code):
    code = code.upper()
    target = request.GET.get("target", "EUR" if code != "EUR" else "USD")
    days = int(request.GET.get("days", 30))
    days = days if days in (7, 30, 90, 365) else 30

    series, is_live = services.get_timeseries(code, target, days=days)
    latest_rate = series[-1]["rate"] if series else None
    first_rate = series[0]["rate"] if series else None
    change_pct = None
    if latest_rate and first_rate:
        change_pct = ((latest_rate - first_rate) / first_rate) * 100

    context = {
        "code": code,
        "currency": enrich(code),
        "target": target,
        "target_currency": enrich(target),
        "days": days,
        "series_json": json.dumps(series),
        "latest_rate": latest_rate,
        "change_pct": change_pct,
        "is_live": is_live,
        "all_currencies": [enrich(c) for c in sorted(load_currency_metadata().keys())],
    }
    return render(request, "converter/currency_detail.html", context)


# ---------------------------------------------------------------------
# JSON API endpoints (used by the AJAX converter + Chart.js + live ticker)
# ---------------------------------------------------------------------

def api_convert(request):
    try:
        amount = Decimal(request.GET.get("amount", "1"))
        from_currency = request.GET.get("from", "USD").upper()
        to_currency = request.GET.get("to", "EUR").upper()
        result, rate, is_live = services.convert(from_currency, to_currency, amount)
        return JsonResponse({
            "success": True,
            "amount": str(amount),
            "from": from_currency,
            "to": to_currency,
            "rate": rate,
            "result": result,
            "is_live": is_live,
        })
    except (InvalidOperation, services.ExchangeRateAPIError) as exc:
        return JsonResponse({"success": False, "error": str(exc)}, status=400)


def api_live_rates(request):
    base = request.GET.get("base", "USD").upper()
    symbols = request.GET.get("symbols")
    symbols = symbols.split(",") if symbols else None
    rates, is_live = services.get_live_rates(base=base, symbols=symbols)
    return JsonResponse({"success": True, "base": base, "rates": rates, "is_live": is_live})


def api_timeseries(request):
    base = request.GET.get("base", "USD").upper()
    target = request.GET.get("target", "EUR").upper()
    days = int(request.GET.get("days", 30))
    series, is_live = services.get_timeseries(base, target, days=days)
    return JsonResponse({"success": True, "base": base, "target": target, "series": series, "is_live": is_live})


def api_search_currencies(request):
    query = request.GET.get("q", "").strip().lower()
    meta = load_currency_metadata()
    matches = [
        enrich(code)
        for code, info in meta.items()
        if query in code.lower() or query in info["name"].lower() or query in info["country"].lower()
    ]
    return JsonResponse({"results": matches[:20]})


@require_POST
def set_theme(request):
    theme = request.POST.get("theme", "dark")
    theme = theme if theme in ("dark", "light") else "dark"
    request.session["theme"] = theme
    if request.user.is_authenticated:
        request.user.profile.theme = theme
        request.user.profile.save(update_fields=["theme"])
    return JsonResponse({"success": True, "theme": theme})
