__all__ = ["summ", "map_attr", "reversed_list"]
from django import template

register = template.Library()


@register.filter
def summ(values):
    """Суммирует значения в списке"""
    return sum(values)


@register.filter
def map_attr(queryset, attr):
    """Возвращает список значений атрибута"""
    return [getattr(obj, attr) for obj in queryset if hasattr(obj, attr)]


@register.filter
def reversed_list(value):
    """Возвращает перевернутый список"""
    return reversed(value)
