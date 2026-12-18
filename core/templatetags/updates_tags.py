from django import template

from core.updates import get_update

register = template.Library()


@register.simple_tag
def update_info():
    return get_update()