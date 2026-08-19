__all__ = ["ExperienceConfig"]

import django.apps


class ExperienceConfig(django.apps.AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "experience"
    verbose_name = verbose_name_plural = "опыт"

    def ready(self):
        import experience.signals  # noqa: F401
