__all__ = []

import django.contrib.auth.models
import django.test
from django.urls import reverse

import experience.models
import experience.tests.factories


class ExperienceViewTests(django.test.TestCase):
    @classmethod
    def setUp(cls):
        cls.client = django.test.Client()
        cls.user = django.contrib.auth.models.User.objects.create_user(
            username="testuser",
            password="testpass123",
        )
        cls.experience = experience.tests.factories.create_experience()

    def test_experience_list_view(self):
        response = self.client.get(reverse("experience:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.experience.title)

    def test_experience_detail_view(self):
        response = self.client.get(
            reverse("experience:detail", kwargs={"pk": self.experience.pk}),
        )
        self.assertEqual(response.status_code, 200)

    @classmethod
    def tearDown(cls):
        cls.experience.delete()
        cls.user.delete()
