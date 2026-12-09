from django import template
from django.template.defaultfilters import floatformat

register = template.Library()


@register.filter
def money(value):
    """Shows an amount in euros with two decimals and the thousand separator of the active language."""
    if value is None or value == "":
        return "–"
    return f"€{floatformat(value, '2g')}"
