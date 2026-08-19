__all__ = [
    "BootstrapForm",
    "RU_OTP_ERROR_MESSAGES",
    "StaffAuthenticationTokenForm",
    "StaffBackupTokenForm",
    "localize_otp_form",
    "prepare_login_field_focus",
]

import re

from django.core.exceptions import ValidationError
import django.forms
from django.utils.translation import ngettext_lazy
from django_otp.forms import OTPAuthenticationFormMixin
from two_factor.forms import AuthenticationTokenForm, BackupTokenForm

import core.signals


RU_OTP_ERROR_MESSAGES = {
    **OTPAuthenticationFormMixin.otp_error_messages,
    "token_required": "Введите код из приложения-аутентификатора.",
    "invalid_token": (
        "Неверный код. Проверьте приложение-аутентификатор "
        "и попробуйте снова."
    ),
    "n_failed_attempts": ngettext_lazy(
        "Проверка временно отключена после %(failure_count)d "
        "неудачной попытки. Подождите немного и попробуйте снова.",
        "Проверка временно отключена после %(failure_count)d "
        "неудачных попыток. Подождите немного и попробуйте снова.",
        "failure_count",
    ),
    "verification_not_allowed": "Проверка кода сейчас недоступна.",
    "challenge_exception": "Ошибка при запросе кода: {0}",
    "not_interactive": (
        "Выбранное устройство не поддерживает этот способ входа."
    ),
}


def localize_otp_form(form):
    """Apply Russian OTP copy and caret-friendly widget attrs."""
    if hasattr(form, "otp_error_messages"):
        form.otp_error_messages = {
            **form.otp_error_messages,
            **RU_OTP_ERROR_MESSAGES,
        }

    otp_token = form.fields.get("otp_token")
    if otp_token is None:
        return

    otp_token.label = "Код"
    otp_token.error_messages = {
        **otp_token.error_messages,
        "invalid": "Введите код из цифр.",
        "required": "Введите код из приложения-аутентификатора.",
        "min_length": "Код слишком короткий.",
        "max_length": "Код слишком длинный.",
    }
    otp_token.widget.attrs.update(
        {
            "inputmode": "numeric",
            "autocomplete": "one-time-code",
            "spellcheck": "false",
        },
    )
    # Autofocus after a failed submit jumps the caret to position 0.
    if form.is_bound:
        otp_token.widget.attrs.pop("autofocus", None)
    else:
        otp_token.widget.attrs.setdefault("autofocus", "autofocus")


def prepare_login_field_focus(form):
    """After a failed password login, focus password, not username."""
    username = form.fields.get("username")
    password = form.fields.get("password")
    if username is None or password is None:
        return

    if form.is_bound:
        username.widget.attrs.pop("autofocus", None)
        password.widget.attrs["autofocus"] = True
        return

    username.widget.attrs.setdefault("autofocus", True)
    password.widget.attrs.pop("autofocus", None)


class StaffAuthenticationTokenForm(AuthenticationTokenForm):
    otp_error_messages = RU_OTP_ERROR_MESSAGES

    def __init__(self, user, initial_device, request=None, **kwargs):
        self.request = request
        super().__init__(user, initial_device, **kwargs)
        localize_otp_form(self)

    def clean_otp_token(self):
        token = self.cleaned_data.get("otp_token")
        if token:
            token = re.sub(r"\s+", "", str(token))
            self.cleaned_data["otp_token"] = token

        return token

    def clean(self):
        token = self.cleaned_data.get("otp_token")
        if token:
            self.cleaned_data["otp_token"] = re.sub(r"\s+", "", str(token))

        try:
            self.clean_otp(self.user)
        except ValidationError:
            core.signals.notify_staff_otp_failure(self.request, self.user)
            raise

        return self.cleaned_data


class StaffBackupTokenForm(BackupTokenForm):
    otp_error_messages = RU_OTP_ERROR_MESSAGES

    def __init__(self, user, initial_device, request=None, **kwargs):
        self.request = request
        super().__init__(user, initial_device, **kwargs)
        localize_otp_form(self)

    def clean_otp_token(self):
        token = self.cleaned_data.get("otp_token")
        if token:
            token = re.sub(r"\s+", "", str(token))
            self.cleaned_data["otp_token"] = token

        return token


class BootstrapForm(django.forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field_name, field in self.fields.items():
            widget = field.widget

            # Используем build_attrs для правильной обработки атрибутов
            extra_attrs = {}

            if isinstance(widget, django.forms.CheckboxInput):
                extra_attrs["class"] = "form-check-input"
            elif isinstance(
                widget,
                (django.forms.Select, django.forms.SelectMultiple),
            ):
                extra_attrs["class"] = "form-select"
            else:
                extra_attrs["class"] = "form-control"

            # Объединяем атрибуты
            widget.attrs = widget.build_attrs(extra_attrs)
