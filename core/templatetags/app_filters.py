from django import template

register = template.Library()


@register.filter
def is_list(value):
    return isinstance(value, list)


@register.filter
def is_dict(value):
    return isinstance(value, dict)


@register.filter
def get_item(mapping, key):
    """Acessa dict[key] em templates."""
    if isinstance(mapping, dict):
        return mapping.get(key, "")
    return ""


@register.filter
def minus(a, b):
    """Subtração para templates: {{ x|minus:3 }}"""
    try:
        return int(a) - int(b)
    except (TypeError, ValueError):
        return ""


@register.filter
def label_key(key):
    """Converte snake_case para legível."""
    return str(key).replace("_", " ")
