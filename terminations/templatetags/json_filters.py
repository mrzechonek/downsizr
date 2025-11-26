from django import template
import json

register = template.Library()


@register.filter
def pretty_json(value):
    """Format JSON data for display"""
    if isinstance(value, dict) or isinstance(value, list):
        return json.dumps(value, indent=2, ensure_ascii=False)
    return str(value)

