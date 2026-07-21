__all__ = ["StaffAdminLoginView"]

from django.shortcuts import redirect
from two_factor.utils import default_device
from two_factor.views import LoginView


class StaffAdminLoginView(LoginView):
    """
    Redirect staff without a TOTP device to setup after password login.

    django-two-factor-auth only auto-opens setup when ?next= points to a
    class-based OTPRequiredMixin view. Django admin uses AdminSiteOTPRequired
    instead, so /admin/ does not trigger the built-in redirect.
    """

    def done(self, form_list, **kwargs):
        response = super().done(form_list, **kwargs)
        user = self.request.user

        if not user.is_authenticated or not user.is_staff:
            return response
        if default_device(user) or getattr(user, "otp_device", None):
            return response

        redirect_to = self.get_success_url()
        if not redirect_to.startswith("/admin"):
            return response

        self.request.session["next"] = redirect_to
        return redirect("two_factor:setup")
