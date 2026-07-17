from django import template

from converter.currency_data import get_flag, get_name, get_symbol

register = template.Library()


@register.filter
def flag(code):
    return get_flag((code or "").upper())


@register.filter
def currency_name(code):
    return get_name((code or "").upper())


@register.filter
def currency_symbol(code):
    return get_symbol((code or "").upper())


@register.filter
def dictkey(d, key):
    try:
        return d.get(key)
    except AttributeError:
        return None
