__all__ = ["celery_task_label"]

from django import template

import core.celery_panel

register = template.Library()


@register.filter
def celery_task_label(task_name):
    return core.celery_panel.task_display_name(task_name)
