__all__ = ["AdminWelcomeTests", "AdminIntroHelpersTests"]

import django.contrib.auth.models
import django.http
import django.test
from django.urls import reverse

import core.admin_intro
import core.test_utils


class AdminIntroHelpersTests(django.test.SimpleTestCase):
    def test_allowed_next_rejects_external(self):
        self.assertEqual(
            core.admin_intro.admin_intro_allowed_next(
                "https://evil.example/admin",
            ),
            "/admin/",
        )
        self.assertEqual(
            core.admin_intro.admin_intro_allowed_next("//evil.example"),
            "/admin/",
        )
        self.assertEqual(
            core.admin_intro.admin_intro_allowed_next("/admin/auth/user/"),
            "/admin/auth/user/",
        )

    def test_pop_consumes_flag(self):
        request = django.test.RequestFactory().get("/admin/welcome/")
        session = {core.admin_intro.ADMIN_INTRO_SESSION_KEY: True}
        request.session = session

        self.assertTrue(core.admin_intro.pop_admin_intro(request))
        self.assertFalse(core.admin_intro.pop_admin_intro(request))


class AdminWelcomeTests(django.test.TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff_user = django.contrib.auth.models.User.objects.create_user(
            username="welcome_staff",
            password="pass12345",
            is_staff=True,
        )

    def test_welcome_redirects_without_flag(self):
        core.test_utils.otp_login_client(self.client, self.staff_user)
        response = self.client.get(reverse("admin_welcome"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/admin/")

    def test_welcome_renders_with_flag(self):
        core.test_utils.otp_login_client(self.client, self.staff_user)
        session = self.client.session
        session[core.admin_intro.ADMIN_INTRO_SESSION_KEY] = True
        session.save()

        response = self.client.get(
            reverse("admin_welcome") + "?next=/admin/",
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "intro.mp4")
        self.assertNotIn(
            core.admin_intro.ADMIN_INTRO_SESSION_KEY,
            self.client.session,
        )
