"""
Loads the bundled currency metadata (code -> name/symbol/flag/country) once
and exposes small helpers for templates, forms and views. Kept independent
of Django models so it can be imported cheaply from anywhere (including
accounts.forms) without circular-import headaches.
"""
import json
from functools import lru_cache

from django.conf import settings


@lru_cache(maxsize=1)
def load_currency_metadata():
    with open(settings.CURRENCY_METADATA_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def currency_choices():
    """Return (code, "CODE - Name") tuples sorted alphabetically, for form Selects."""
    meta = load_currency_metadata()
    return sorted(
        ((code, f"{code} - {info['name']}") for code, info in meta.items()),
        key=lambda pair: pair[0],
    )


def get_flag(code):
    return load_currency_metadata().get(code, {}).get("flag", "🏳️")


def get_name(code):
    return load_currency_metadata().get(code, {}).get("name", code)


def get_symbol(code):
    return load_currency_metadata().get(code, {}).get("symbol", code)


def enrich(code):
    """Return a small dict of display metadata for a currency code."""
    info = load_currency_metadata().get(code, {})
    return {
        "code": code,
        "name": info.get("name", code),
        "symbol": info.get("symbol", code),
        "flag": info.get("flag", "🏳️"),
        "country": info.get("country", ""),
    }
