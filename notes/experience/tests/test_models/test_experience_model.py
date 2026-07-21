__all__ = []

import datetime

import django.test

import experience.models


class ExperienceModelTests(django.test.TestCase):
    @classmethod
    def setUp(cls):
        cls.experience = experience.models.Experience.objects.create(
            title="Разработчик Python",
            company="Тестовая компания",
            start_date=datetime.date(2020, 1, 1),
            experience_type="work",
        )

    def test_experience_creation(self):
        self.assertEqual(self.experience.title, "Разработчик Python")

    def test_duration_display_currently_working(self):
        exp = experience.models.Experience.objects.create(
            title="Текущая работа",
            company="Компания",
            start_date=datetime.date(2022, 1, 1),
            currently_working=True,
        )
        self.assertIn("настоящее время", exp.duration_display)

    @classmethod
    def tearDown(cls):
        cls.experience.delete()
