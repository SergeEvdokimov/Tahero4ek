__all__ = ["StaffMeApiTests"]

from django.contrib.auth.models import User
from django.test import override_settings, TestCase
from django.urls import reverse

import core.test_utils

_TEST_AUTH_BACKENDS = ["django.contrib.auth.backends.ModelBackend"]


@override_settings(AUTHENTICATION_BACKENDS=_TEST_AUTH_BACKENDS)
class StaffMeApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff_user = User.objects.create_user(
            username="smoke_staff",
            password="pass12345",
            is_staff=True,
        )
        cls.regular_user = User.objects.create_user(
            username="smoke_user",
            password="pass12345",
            is_staff=False,
        )

    def setUp(self):
        self.url = reverse("api:auth-me")

    def test_guest_gets_forbidden(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 403)

    def test_non_staff_gets_forbidden(self):
        self.client.login(username="smoke_user", password="pass12345")
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 403)

    def test_staff_without_otp_gets_forbidden(self):
        self.client.login(username="smoke_staff", password="pass12345")
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 403)

    def test_verified_staff_gets_profile(self):
        core.test_utils.otp_login_client(self.client, self.staff_user)
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "authenticated": True,
                "is_staff": True,
                "is_verified": True,
                "username": "smoke_staff",
            },
        )
