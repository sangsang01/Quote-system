from django import template

register = template.Library()

@register.filter
def multiply(value, arg):
    """Multiplies the arg and the value"""
    return float(value) * float(arg)

@register.filter
def div(value, arg):
    """Divides the value by the arg"""
    return float(value) / float(arg)

@register.filter
def sum_attribute(queryset, attr_name):
    """Sum a particular attribute across all objects in a queryset"""
    total = 0
    for obj in queryset:
        total += float(getattr(obj, attr_name))
    return total

@register.filter
def calculate_total_commission(quotes):
    """Calculate the total commission for all quotes"""
    total = 0
    for quote in quotes:
        total += float(quote.amount) * float(quote.commission) / 100
    return total