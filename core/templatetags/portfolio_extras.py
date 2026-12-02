import os

from django import template
from django.conf import settings

register = template.Library()


@register.filter
def skill_icon(category):
    return {'Frontend': 'code-slash', 'Database': 'database-fill', 'Design': 'palette-fill',
            'Backend': 'terminal-fill'}.get(category, 'cpu-fill')


@register.filter
def file_exists(fieldfile):
    """Hanesan file_exists() PHP: ficheiru upload iha duni iha disku?"""
    try:
        return bool(fieldfile) and os.path.exists(os.path.join(settings.MEDIA_ROOT, fieldfile.name))
    except Exception:
        return False


@register.filter
def split_lines(text):
    return [l.strip(" -•\t") for l in (text or '').splitlines() if l.strip(" -•\t")]


@register.filter
def ucfirst(text):
    text = str(text or '')
    return text[:1].upper() + text[1:]
