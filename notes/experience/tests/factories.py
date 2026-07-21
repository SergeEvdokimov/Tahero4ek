__all__ = []

import datetime

import django.contrib.auth.models

import experience.models


def create_user():
    return django.contrib.auth.models.User.objects.create_user(
        username="testuser",
        password="testpass123",
    )


def create_skill(name="Python"):
    return experience.models.Skill.objects.create(name=name)


def create_experience(**kwargs):
    defaults = {
        "title": "Тестовый опыт",
        "company": "Тестовая компания",
        "start_date": datetime.date(2020, 1, 1),
        "experience_type": "work",
        "is_active": True,
    }
    defaults.update(kwargs)
    return experience.models.Experience.objects.create(**defaults)
