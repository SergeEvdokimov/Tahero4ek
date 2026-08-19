__all__ = [
    "LocalizeOtpFormTests",
    "PrepareLoginFieldFocusTests",
    "StaffAuthenticationTokenFormTests",
    "StaffBackupTokenFormTests",
]

import unittest.mock

import django.contrib.auth.forms
import django.contrib.auth.models
import django.forms
import django.test
from django_otp.plugins.otp_totp.models import TOTPDevice

import core.forms


class _DummyOtpForm(django.forms.Form):
    otp_error_messages = {"invalid_token": "old"}
    otp_token = django.forms.CharField(required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["otp_token"].widget.attrs["autofocus"] = "autofocus"


class LocalizeOtpFormTests(django.test.SimpleTestCase):
    def test_localize_applies_russian_copy_and_widget_attrs(self):
        form = _DummyOtpForm()
        core.forms.localize_otp_form(form)

        self.assertEqual(form.fields["otp_token"].label, "Код")
        self.assertIn("token_required", form.otp_error_messages)
        self.assertEqual(
            form.otp_error_messages["invalid_token"],
            core.forms.RU_OTP_ERROR_MESSAGES["invalid_token"],
        )
        self.assertEqual(
            form.fields["otp_token"].widget.attrs["inputmode"],
            "numeric",
        )
        self.assertEqual(
            form.fields["otp_token"].widget.attrs["autofocus"],
            "autofocus",
        )

    def test_localize_removes_autofocus_when_bound(self):
        form = _DummyOtpForm(data={"otp_token": "123456"})
        core.forms.localize_otp_form(form)
        self.assertNotIn("autofocus", form.fields["otp_token"].widget.attrs)

    def test_localize_skips_missing_otp_token_field(self):
        form = django.forms.Form()
        form.otp_error_messages = {}
        core.forms.localize_otp_form(form)
        self.assertIn("invalid_token", form.otp_error_messages)

    def test_localize_without_otp_error_messages_attr(self):
        form = django.forms.Form()
        form.fields["otp_token"] = django.forms.CharField()
        core.forms.localize_otp_form(form)
        self.assertEqual(form.fields["otp_token"].label, "Код")


class PrepareLoginFieldFocusTests(django.test.SimpleTestCase):
    def test_unbound_keeps_username_autofocus(self):
        form = django.contrib.auth.forms.AuthenticationForm()
        core.forms.prepare_login_field_focus(form)
        self.assertTrue(form.fields["username"].widget.attrs.get("autofocus"))
        self.assertNotIn("autofocus", form.fields["password"].widget.attrs)

    def test_bound_moves_autofocus_to_password(self):
        form = django.contrib.auth.forms.AuthenticationForm(
            data={"username": "staff", "password": "wrong"},
        )
        core.forms.prepare_login_field_focus(form)
        self.assertNotIn("autofocus", form.fields["username"].widget.attrs)
        self.assertTrue(form.fields["password"].widget.attrs.get("autofocus"))

    def test_skips_forms_without_auth_fields(self):
        core.forms.prepare_login_field_focus(django.forms.Form())


class StaffAuthenticationTokenFormTests(django.test.TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = django.contrib.auth.models.User.objects.create_user(
            username="otp_form_user",
            password="pass12345",
            is_staff=True,
        )
        cls.device = TOTPDevice.objects.create(
            user=cls.user,
            name="default",
            confirmed=True,
        )

    def test_init_localizes_and_strips_token_whitespace(self):
        form = core.forms.StaffAuthenticationTokenForm(
            user=self.user,
            initial_device=self.device,
            data={"otp_token": "12 34 56"},
        )
        self.assertEqual(form.fields["otp_token"].label, "Код")
        form.cleaned_data = {"otp_token": "12 34 56"}
        self.assertEqual(form.clean_otp_token(), "123456")

    def test_clean_strips_whitespace_before_otp_check(self):
        form = core.forms.StaffAuthenticationTokenForm(
            user=self.user,
            initial_device=self.device,
            data={"otp_token": "99 99 99"},
        )
        form.cleaned_data = {"otp_token": "99 99 99"}
        with unittest.mock.patch.object(form, "clean_otp") as clean_otp:

            cleaned = form.clean()

        clean_otp.assert_called_once_with(self.user)
        self.assertEqual(cleaned["otp_token"], "999999")

    def test_clean_otp_token_empty_passthrough(self):
        form = core.forms.StaffAuthenticationTokenForm(
            user=self.user,
            initial_device=self.device,
            data={"otp_token": ""},
        )
        form.cleaned_data = {"otp_token": ""}
        self.assertEqual(form.clean_otp_token(), "")


class StaffBackupTokenFormTests(django.test.TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = django.contrib.auth.models.User.objects.create_user(
            username="otp_backup_user",
            password="pass12345",
            is_staff=True,
        )
        cls.device = TOTPDevice.objects.create(
            user=cls.user,
            name="default",
            confirmed=True,
        )

    def test_init_localizes_and_strips_backup_token(self):
        form = core.forms.StaffBackupTokenForm(
            user=self.user,
            initial_device=self.device,
            data={"otp_token": "ab cd"},
        )
        self.assertEqual(form.fields["otp_token"].label, "Код")
        form.cleaned_data = {"otp_token": "ab cd"}
        self.assertEqual(form.clean_otp_token(), "abcd")

    def test_clean_otp_token_empty_passthrough(self):
        form = core.forms.StaffBackupTokenForm(
            user=self.user,
            initial_device=self.device,
        )
        form.cleaned_data = {"otp_token": None}
        self.assertIsNone(form.clean_otp_token())
