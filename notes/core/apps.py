__all__ = ["CoreConfig"]

import django.apps


class CoreConfig(django.apps.AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "core"

    def ready(self):
        import core.signals  # noqa: F401

        from django.contrib import admin
        from django_celery_results.models import GroupResult, TaskResult
        from dj_control_room_base.models import BasePanelPlaceholder

        import dj_control_room_base.admin  # noqa: F401
        import django_celery_results.admin  # noqa: F401

        # One Celery entry in the sidebar: DJ Celery Panel.
        # The control-room stub is a duplicate; Task results live
        # in the panel's Tasks tab.
        for model in (BasePanelPlaceholder, TaskResult, GroupResult):
            if admin.site.is_registered(model):
                admin.site.unregister(model)
