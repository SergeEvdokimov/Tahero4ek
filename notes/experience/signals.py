__all__ = [
    "invalidate_experience_list_on_skills_m2m",
    "invalidate_experience_list_on_write",
]

import django.db.models.signals
import django.dispatch

import experience.cache
import experience.models


@django.dispatch.receiver(
    django.db.models.signals.post_save,
    sender=experience.models.Experience,
)
@django.dispatch.receiver(
    django.db.models.signals.post_delete,
    sender=experience.models.Experience,
)
@django.dispatch.receiver(
    django.db.models.signals.post_save,
    sender=experience.models.ExperienceDocument,
)
@django.dispatch.receiver(
    django.db.models.signals.post_delete,
    sender=experience.models.ExperienceDocument,
)
@django.dispatch.receiver(
    django.db.models.signals.post_save,
    sender=experience.models.Skill,
)
@django.dispatch.receiver(
    django.db.models.signals.post_delete,
    sender=experience.models.Skill,
)
def invalidate_experience_list_on_write(**kwargs):
    experience.cache.invalidate_experience_list_cache()


@django.dispatch.receiver(
    django.db.models.signals.m2m_changed,
    sender=experience.models.Skill.experiences.through,
)
def invalidate_experience_list_on_skills_m2m(**kwargs):
    if kwargs.get("action") in {
        "post_add",
        "post_remove",
        "post_clear",
    }:
        experience.cache.invalidate_experience_list_cache()
