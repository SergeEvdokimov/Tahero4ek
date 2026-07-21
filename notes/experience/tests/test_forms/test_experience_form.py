__all__ = []

import django.test

import experience.forms
import experience.tests.factories


class ExperienceFormTests(django.test.TestCase):
    @classmethod
    def setUp(cls):
        cls.skill = experience.tests.factories.create_skill()

    def test_valid_experience_form(self):
        form_data = {
            "title": "Разработчик",
            "company": "Компания",
            "start_date": "2020-01-01",
            "experience_type": "work",
            "order": 0,
        }
        form = experience.forms.ExperienceForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_invalid_experience_form(self):
        form_data = {
            "company": "Компания",
            # title отсутствует
        }
        form = experience.forms.ExperienceForm(data=form_data)
        self.assertFalse(form.is_valid())
