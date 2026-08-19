__all__ = []

import datetime

import django.test

import experience.models
import experience.tests.factories as factories


class ExperienceModelTests(django.test.TestCase):
    def setUp(self):
        self.experience = factories.create_experience(
            title="Разработчик Python",
            company="Тестовая компания",
            start_date=datetime.date(2020, 1, 1),
            experience_type="work",
        )

    def test_experience_creation(self):
        self.assertEqual(self.experience.title, "Разработчик Python")
        self.assertEqual(
            str(self.experience),
            "Разработчик Python - Тестовая компания",
        )

    def test_get_absolute_url(self):
        self.assertEqual(
            self.experience.get_absolute_url(),
            f"/experience/{self.experience.pk}",
        )

    def test_duration_display_currently_working(self):
        exp = factories.create_experience(
            title="Текущая работа",
            company="Компания",
            start_date=datetime.date(2022, 1, 1),
            currently_working=True,
        )
        self.assertIn("настоящее время", exp.duration_display)

    def test_duration_display_same_month(self):
        exp = factories.create_experience(
            title="Short",
            company="Co",
            start_date=datetime.date(2021, 5, 1),
            end_date=datetime.date(2021, 5, 20),
        )
        self.assertEqual(exp.duration_display, "May 2021")

    def test_duration_display_range(self):
        exp = factories.create_experience(
            title="Range",
            company="Co",
            start_date=datetime.date(2020, 1, 1),
            end_date=datetime.date(2021, 6, 1),
        )
        self.assertEqual(exp.duration_display, "Jan 2020 - Jun 2021")

    def test_duration_display_start_only(self):
        exp = factories.create_experience(
            title="Open end",
            company="Co",
            start_date=datetime.date(2019, 3, 1),
            end_date=None,
            currently_working=False,
        )
        self.assertEqual(exp.duration_display, "Mar 2019")

    def test_document_and_skill_str(self):
        doc = experience.models.ExperienceDocument.objects.create(
            experience=self.experience,
            title="CV",
            document_file="experience_documents/cv.pdf",
        )
        skill = factories.create_skill("Python")
        self.assertEqual(str(doc), "CV - Разработчик Python")
        self.assertEqual(str(skill), "Python")
