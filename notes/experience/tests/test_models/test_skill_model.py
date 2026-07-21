__all__ = []

import django.test

import experience.models
import experience.tests.factories


class SkillModelTests(django.test.TestCase):
    @classmethod
    def setUp(cls):
        cls.skill = experience.models.Skill.objects.create(name="Python")

    def test_skill_creation(self):
        self.assertEqual(self.skill.name, "Python")

    def test_skill_experience_relation(self):
        required_experience = experience.tests.factories.create_experience()
        required_experience.skills.add(self.skill)
        self.assertEqual(required_experience.skills.first(), self.skill)

    @classmethod
    def tearDown(cls):
        cls.skill.delete()
