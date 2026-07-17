"""
Thin client around free, keyless exchange-rate APIs.

Historically this pointed at exchangerate.host, which discontinued its
free tier (nearly every endpoint now 401s without a paid `access_key`),
so the app was silently falling back to demo data on every real request.
It now uses two providers that don't require signup or an API key:

- open.er-api.com  -> live/current rates and on-the-fly conversion
                      (https://www.exchangerate-api.com/docs/free)
- api.frankfurter.app -> historical / timeseries rates (ECB reference data)

Every method is cached with Django's cache framework (default: 5 minutes,
see EXCHANGE_RATE_CACHE_SECONDS) so page loads and the live ticker don't
hammer the third-party API. If a provider is unreachable, or returns a
currency pair it doesn't support, each method falls back to small bundled
demo figures so the project still runs end-to-end -- clearly marked via
the `is_live` flag returned alongside the data.
"""
import datetime as dt
import logging

import requests
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

DEMO_BASE_RATES_USD = {
    # Approximate illustrative rates, only used when the live API is
    # unavailable or doesn't cover a currency, so the UI never shows a
    # blank screen.
    "USD": 1.0, "EUR": 0.92, "GBP": 0.79, "JPY": 156.9, "AUD": 1.51,
    "CAD": 1.37, "CHF": 0.90, "CNY": 7.25, "HKD": 7.82, "NZD": 1.64,
    "SEK": 10.45, "NOK": 10.62, "DKK": 6.86, "SGD": 1.35, "INR": 83.5,
    "KRW": 1385.0, "MXN": 18.2, "BRL": 5.42, "ZAR": 18.1, "RUB": 89.0,
    "TRY": 32.7, "AED": 3.67, "SAR": 3.75, "PLN": 3.97, "THB": 36.4,
}

# Currencies covered by api.frankfurter.app (ECB reference rates). Anything
# outside this set falls back to the synthesized demo series for charts.
FRANKFURTER_CURRENCIES = {
    "AUD", "BGN", "BRL", "CAD", "CHF", "CNY", "CZK", "DKK", "EUR", "GBP",
    "HKD", "HUF", "IDR", "ILS", "INR", "ISK", "JPY", "KRW", "MXN", "MYR",
    "NOK", "NZD", "PHP", "PLN", "RON", "SEK", "SGD", "THB", "TRY", "USD",
    "ZAR",
}


class ExchangeRateAPIError(Exception):
    pass


def _get_json(url, params=None, cache_key=None, cache_seconds=None):
    cache_seconds = cache_seconds or settings.EXCHANGE_RATE_CACHE_SECONDS
    if cache_key:
        cached = cache.get(cache_key)
        if cached is not None:
            return cached

    try:
        response = requests.get(url, params=params, timeout=8)
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError) as exc:
        logger.warning("Exchange rate API call failed (%s): %s", url, exc)
        return None

    if cache_key:
        cache.set(cache_key, payload, cache_seconds)
    return payload


def get_symbols():
    """Return {code: name} for every currency we know about.

    This is served entirely from the bundled metadata file rather than a
    network call -- currency names/countries essentially never change, so
    there's no reason to depend on a third-party API (or its uptime) just
    to populate dropdowns.
    """
    from .currency_data import load_currency_metadata

    return {code: info["name"] for code, info in load_currency_metadata().items()}, True


def get_live_rates(base="USD", symbols=None):
    """Return (rates_dict, is_live). rates_dict maps CODE -> float rate vs base."""
    cache_key = f"fx:live:{base}:{','.join(sorted(symbols)) if symbols else 'all'}"
    payload = _get_json(
        f"{settings.EXCHANGE_API_BASE_URL.rstrip('/')}/{base}",
        cache_key=cache_key,
    )

    if payload and payload.get("result") == "success" and payload.get("rates"):
        rates = dict(payload["rates"])
        if symbols:
            rates = {code: rates[code] for code in symbols if code in rates}
        if rates:
            return rates, True

    # Offline / demo fallback: derive cross rates from the bundled USD table.
    demo = DEMO_BASE_RATES_USD
    base_rate = demo.get(base, 1.0)
    rates = {code: (rate / base_rate) for code, rate in demo.items()}
    if symbols:
        rates = {code: rates[code] for code in symbols if code in rates}
    return rates, False


def convert(from_code, to_code, amount):
    """Return (converted_amount, rate, is_live)."""
    rates, is_live = get_live_rates(base=from_code, symbols=[to_code])
    rate = rates.get(to_code)
    if rate is None:
        raise ExchangeRateAPIError(f"No rate available for {from_code} -> {to_code}")
    return float(amount) * rate, rate, is_live


def get_timeseries(base, target, days=30):
    """Return (list of {date, rate}, is_live) for the trailing `days` days."""
    end_date = dt.date.today()
    start_date = end_date - dt.timedelta(days=days)

    if base in FRANKFURTER_CURRENCIES and target in FRANKFURTER_CURRENCIES:
        cache_key = f"fx:timeseries:{base}:{target}:{days}"
        payload = _get_json(
            f"{settings.EXCHANGE_TIMESERIES_API_URL.rstrip('/')}/{start_date.isoformat()}..{end_date.isoformat()}",
            params={"from": base, "to": target},
            cache_key=cache_key,
            cache_seconds=60 * 60,
        )
        if payload and payload.get("rates"):
            series = [
                {"date": date, "rate": values.get(target)}
                for date, values in sorted(payload["rates"].items())
                if values.get(target) is not None
            ]
            if series:
                return series, True

    # Demo fallback: synthesize a gently fluctuating series around the
    # current (or demo) rate, for pairs/providers that aren't reachable.
    import math

    rates, _ = get_live_rates(base=base, symbols=[target])
    center = rates.get(target, 1.0)
    series = []
    for i in range(days, -1, -1):
        date = (end_date - dt.timedelta(days=i)).isoformat()
        wiggle = center * 0.015 * math.sin(i / 3.2)
        series.append({"date": date, "rate": round(center + wiggle, 6)})
    return series, False


def get_popular_pairs(base="USD"):
    """A curated shortlist of widely-tracked pairs against the given base currency."""
    popular_targets = ["EUR", "GBP", "JPY", "AUD", "CAD", "CHF", "CNY", "INR"]
    popular_targets = [c for c in popular_targets if c != base][:8]
    rates, is_live = get_live_rates(base=base, symbols=popular_targets)
    return rates, is_live, popular_targets
