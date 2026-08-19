__all__ = ["StaffAdminLoginViewTests"]

import unittest.mock

import django.contrib.auth.models
import django.forms
import django.http
import django.test
from django.test import override_settings, RequestFactory
from django_otp.plugins.otp_totp.models import TOTPDevice

import core.admin_intro
import core.forms
import core.views

_TEST_AUTH_BACKENDS = ["django.contrib.auth.backends.ModelBackend"]


@override_settings(AUTHENTICATION_BACKENDS=_TEST_AUTH_BACKENDS)
class StaffAdminLoginViewTests(django.test.TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff_user = django.contrib.auth.models.User.objects.create_user(
            username="staff_login_view",
            password="pass12345",
            is_staff=True,
            is_superuser=True,
        )
        cls.device = TOTPDevice.objects.create(
            user=cls.staff_user,
            name="default",
            confirmed=True,
        )

    def setUp(self):
        self.client = django.test.Client(HTTP_HOST="127.0.0.1")
        self.factory = RequestFactory()

    def _auth_step_post(self):
        return self.client.post(
            "/account/login/?next=/admin/",
            {
                "staff_admin_login_view-current_step": "auth",
                "auth-username": "staff_login_view",
                "auth-password": "pass12345",
            },
        )

    def test_failed_password_login_focuses_password_field(self):
        response = self.client.post(
            "/account/login/?next=/admin/",
            {
                "staff_admin_login_view-current_step": "auth",
                "auth-username": "staff_login_view",
                "auth-password": "wrong-password",
            },
        )
        self.assertEqual(response.status_code, 200)
        form = response.context["wizard"]["form"]
        self.assertNotIn("autofocus", form.fields["username"].widget.attrs)
        self.assertTrue(form.fields["password"].widget.attrs.get("autofocus"))
        body = response.content.decode("utf-8", errors="replace")
        self.assertIn("setSelectionRange", body)
        self.assertIn('input[name$="-password"]', body)

    def test_password_login_with_device_shows_token_step(self):
        response = self._auth_step_post()
        self.assertEqual(response.status_code, 200)
        body = response.content.decode("utf-8", errors="replace")
        self.assertIn("otp_token", body)
        self.assertIn("Код", body)
        form = response.context["wizard"]["form"]
        self.assertEqual(form.fields["otp_token"].label, "Код")

    def test_token_step_uses_staff_authentication_form(self):
        request = self.factory.get("/account/login/")
        request.user = self.staff_user
        request.session = self.client.session
        view_obj = core.views.StaffAdminLoginView()
        view_obj.setup(request)
        view_obj.storage = unittest.mock.MagicMock()
        view_obj.storage.data = {}
        view_obj.steps = unittest.mock.MagicMock(current=view_obj.TOKEN_STEP)
        view_obj.show_timeout_error = False
        view_obj.device_cache = self.device
        view_obj.get_user = unittest.mock.MagicMock(
            return_value=self.staff_user,
        )
        view_obj.initial_dict = {}
        view_obj.instance_dict = {}
        view_obj.condition_dict = {}
        view_obj.form_list = {
            view_obj.AUTH_STEP: django.forms.Form,
            view_obj.TOKEN_STEP: django.forms.Form,
            view_obj.BACKUP_STEP: django.forms.Form,
        }

        token_form = view_obj.get_form(step=view_obj.TOKEN_STEP)
        self.assertIsInstance(
            token_form,
            core.forms.StaffAuthenticationTokenForm,
        )
        self.assertEqual(token_form.fields["otp_token"].label, "Код")

    def test_backup_step_uses_staff_backup_form(self):
        form = core.forms.StaffBackupTokenForm(
            user=self.staff_user,
            initial_device=self.device,
        )
        self.assertEqual(form.fields["otp_token"].label, "Код")

        # Exercise StaffAdminLoginView BACKUP_STEP without full wizard storage.
        request = self.factory.get("/account/login/")
        request.user = self.staff_user
        request.session = self.client.session
        view_obj = core.views.StaffAdminLoginView()
        view_obj.setup(request)
        view_obj.storage = unittest.mock.MagicMock()
        view_obj.storage.data = {}
        view_obj.steps = unittest.mock.MagicMock(current=view_obj.BACKUP_STEP)
        view_obj.show_timeout_error = False
        view_obj.device_cache = self.device
        view_obj.get_user = unittest.mock.MagicMock(
            return_value=self.staff_user,
        )
        # as_view() normally fills these; direct instantiation leaves
        # them None.
        view_obj.initial_dict = {}
        view_obj.instance_dict = {}
        view_obj.condition_dict = {}
        view_obj.form_list = {
            view_obj.AUTH_STEP: django.forms.Form,
            view_obj.TOKEN_STEP: core.forms.StaffAuthenticationTokenForm,
            view_obj.BACKUP_STEP: django.forms.Form,
        }

        backup_form = view_obj.get_form(step=view_obj.BACKUP_STEP)
        self.assertIsInstance(backup_form, core.forms.StaffBackupTokenForm)
        self.assertEqual(backup_form.fields["otp_token"].label, "Код")

    def test_timeout_error_adds_russian_message(self):
        request = self.factory.get("/account/login/")
        request.user = django.contrib.auth.models.AnonymousUser()
        request.session = self.client.session
        view_obj = core.views.StaffAdminLoginView()
        view_obj.setup(request)
        view_obj.storage = unittest.mock.MagicMock()
        view_obj.steps = unittest.mock.MagicMock(current=view_obj.AUTH_STEP)
        view_obj.show_timeout_error = True
        view_obj.form_list = {view_obj.AUTH_STEP: django.forms.Form}

        mock_form = unittest.mock.MagicMock()
        mock_form.fields = {}
        mock_form.is_bound = False
        mock_form.cleaned_data = {}
        with unittest.mock.patch(
            "two_factor.views.LoginView.get_form",
            return_value=mock_form,
        ):
            form = view_obj.get_form(step=view_obj.AUTH_STEP)

        form.add_error.assert_called()
        self.assertIn("Сессия истекла", str(form.add_error.call_args.args[1]))

    def test_done_redirects_staff_without_device_to_setup(self):
        bare_staff = django.contrib.auth.models.User.objects.create_user(
            username="bare_staff_login",
            password="pass12345",
            is_staff=True,
        )
        request = self.factory.get("/account/login/?next=/admin/")
        request.user = bare_staff
        request.session = self.client.session
        view_obj = core.views.StaffAdminLoginView()
        view_obj.setup(request)
        view_obj.get_success_url = unittest.mock.MagicMock(
            return_value="/admin/",
        )

        with unittest.mock.patch(
            "two_factor.views.LoginView.done",
            return_value=django.http.HttpResponseRedirect("/admin/"),
        ):
            response = view_obj.done([])

        self.assertEqual(response.status_code, 302)
        self.assertIn("/account/two_factor/setup/", response.url)
        self.assertEqual(request.session.get("next"), "/admin/")

    def test_done_keeps_response_when_device_present(self):
        request = self.factory.get("/account/login/?next=/admin/")
        request.user = self.staff_user
        request.session = self.client.session
        view_obj = core.views.StaffAdminLoginView()
        view_obj.setup(request)
        view_obj.get_success_url = unittest.mock.MagicMock(
            return_value="/admin/",
        )
        expected = django.http.HttpResponseRedirect("/admin/")
        with unittest.mock.patch(
            "two_factor.views.LoginView.done",
            return_value=expected,
        ):
            response = view_obj.done([])

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith("/admin/welcome/"))
        self.assertIn("next=/admin/", response.url)
        self.assertTrue(
            request.session.get(core.admin_intro.ADMIN_INTRO_SESSION_KEY),
        )

    def test_done_skips_intro_for_non_admin_next_with_device(self):
        request = self.factory.get("/account/login/?next=/")
        request.user = self.staff_user
        request.session = self.client.session
        view_obj = core.views.StaffAdminLoginView()
        view_obj.setup(request)
        view_obj.get_success_url = unittest.mock.MagicMock(return_value="/")
        expected = django.http.HttpResponseRedirect("/")
        with unittest.mock.patch(
            "two_factor.views.LoginView.done",
            return_value=expected,
        ):
            response = view_obj.done([])

        self.assertIs(response, expected)
        self.assertNotIn(
            core.admin_intro.ADMIN_INTRO_SESSION_KEY,
            request.session,
        )

    def test_done_keeps_response_for_non_admin_next(self):
        bare_staff = django.contrib.auth.models.User.objects.create_user(
            username="bare_staff_home",
            password="pass12345",
            is_staff=True,
        )
        request = self.factory.get("/account/login/?next=/")
        request.user = bare_staff
        request.session = self.client.session
        view_obj = core.views.StaffAdminLoginView()
        view_obj.setup(request)
        view_obj.get_success_url = unittest.mock.MagicMock(return_value="/")
        expected = django.http.HttpResponseRedirect("/")
        with unittest.mock.patch(
            "two_factor.views.LoginView.done",
            return_value=expected,
        ):
            response = view_obj.done([])

        self.assertIs(response, expected)

    def test_done_keeps_response_for_anonymous(self):
        request = self.factory.get("/account/login/")
        request.user = django.contrib.auth.models.AnonymousUser()
        request.session = self.client.session
        view_obj = core.views.StaffAdminLoginView()
        view_obj.setup(request)
        expected = django.http.HttpResponseRedirect("/account/login/")
        with unittest.mock.patch(
            "two_factor.views.LoginView.done",
            return_value=expected,
        ):
            response = view_obj.done([])

        self.assertIs(response, expected)
