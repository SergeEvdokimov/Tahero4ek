__all__ = [
    "AdminWelcomeView",
    "OpsDashboardView",
    "SergeBotOpsView",
    "StaffAdminLoginView",
    "portfolio_page_not_found",
    "portfolio_server_error",
]

import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.forms import ValidationError
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views import View
from formtools.wizard.views import SessionWizardView
from two_factor.forms import AuthenticationTokenForm
from two_factor.plugins.registry import registry
from two_factor.utils import default_device
from two_factor.views import LoginView

import chess.sergebot_ops_stats
import chess.sergebot_retrain
import core.admin_intro
import core.auth_utils
import core.forms
import core.ops_status


class StaffAdminLoginView(LoginView):
    """
    Redirect staff without a TOTP device to setup after password login.

    django-two-factor-auth only auto-opens setup when ?next= points to a
    class-based OTPRequiredMixin view. Django admin uses AdminSiteOTPRequired
    instead, so /admin/ does not trigger the built-in redirect.
    """

    def get_form(self, step=None, **kwargs):
        step = step or self.steps.current
        show_timeout = self.show_timeout_error
        # Avoid English timeout message from the parent get_form().
        self.show_timeout_error = False
        try:
            if step == self.TOKEN_STEP:
                method = registry.method_from_device(self.get_device())
                token_form_class = method.get_token_form_class()
                if issubclass(token_form_class, AuthenticationTokenForm):
                    token_form_class = core.forms.StaffAuthenticationTokenForm

                self.form_list[self.TOKEN_STEP] = token_form_class
                form = SessionWizardView.get_form(self, step=step, **kwargs)
            elif step == self.BACKUP_STEP:
                self.form_list[self.BACKUP_STEP] = (
                    core.forms.StaffBackupTokenForm
                )
                form = SessionWizardView.get_form(self, step=step, **kwargs)
            else:
                form = super().get_form(step=step, **kwargs)
        finally:
            self.show_timeout_error = show_timeout

        core.forms.localize_otp_form(form)
        core.forms.prepare_login_field_focus(form)

        if show_timeout:
            form.cleaned_data = getattr(form, "cleaned_data", {})
            form.add_error(
                None,
                ValidationError("Сессия истекла. Войдите снова."),
            )

        return form

    def done(self, form_list, **kwargs):
        response = super().done(form_list, **kwargs)
        user = self.request.user

        if not user.is_authenticated or not user.is_staff:
            return response

        redirect_to = self.get_success_url()
        has_device = bool(
            default_device(user) or getattr(user, "otp_device", None),
        )

        if has_device:
            if redirect_to.startswith("/admin"):
                core.admin_intro.mark_admin_intro(self.request)
                welcome = reverse("admin_welcome")
                next_url = core.admin_intro.admin_intro_allowed_next(
                    redirect_to,
                )
                return redirect(f"{welcome}?next={next_url}")

            return response

        if not redirect_to.startswith("/admin"):
            return response

        self.request.session["next"] = redirect_to
        return redirect("two_factor:setup")


@method_decorator(login_required, name="dispatch")
class AdminWelcomeView(View):
    """
    Minimal full-viewport intro page, then hard redirect into admin.

    Keeps Django admin out of the DOM while the clip plays (no black gate).
    """

    def get(self, request):
        user = request.user
        next_url = core.admin_intro.admin_intro_allowed_next(
            request.GET.get("next"),
        )

        if not user.is_authenticated or not user.is_staff:
            return redirect("two_factor:login")

        if not getattr(user, "is_verified", lambda: False)():
            return redirect("two_factor:login")

        if not core.admin_intro.pop_admin_intro(request):
            return HttpResponseRedirect(next_url)

        return render(
            request,
            "admin/welcome.html",
            {
                "next_url_json": json.dumps(next_url),
                "video_url": core.admin_intro.intro_video_url(),
            },
        )


@method_decorator(
    core.auth_utils.verified_staff_required,
    name="dispatch",
)
class OpsDashboardView(View):
    """Mobile-friendly staff ops board: green/red checks, dark UI."""

    refresh_seconds = 30

    def get(self, request):
        payload = core.ops_status.collect_ops_status()
        accept = request.headers.get("Accept") or ""
        wants_json = (
            request.GET.get("format") == "json" or "application/json" in accept
        )
        if wants_json:
            response = JsonResponse(
                {
                    "ok": payload["ok"],
                    "checked_at": payload["checked_at"].isoformat(),
                    "refresh_seconds": self.refresh_seconds,
                    "ok_count": payload["ok_count"],
                    "total_count": payload["total_count"],
                    "healthy_pct": payload["healthy_pct"],
                    "environment": payload["environment"],
                    "host": payload["host"],
                    "checks": [item.as_dict() for item in payload["checks"]],
                },
            )
            response["Cache-Control"] = "private, no-store"
            return response

        response = render(
            request,
            "ops/dashboard.html",
            {
                "ops_ok": payload["ok"],
                "checked_at": payload["checked_at"],
                "checks": payload["checks"],
                "refresh_seconds": self.refresh_seconds,
                "ok_count": payload["ok_count"],
                "total_count": payload["total_count"],
                "fail_count": payload["fail_count"],
                "healthy_pct": payload["healthy_pct"],
                "incident": payload["incident"],
                "environment": payload["environment"],
                "host": payload["host"],
            },
        )
        response["Cache-Control"] = "private, no-store"
        return response


@method_decorator(
    core.auth_utils.verified_staff_required,
    name="dispatch",
)
class SergeBotOpsView(View):
    """SergeBot ops: dataset/model stats + wave-1 dry-run retrain progress."""

    refresh_seconds = 120

    def _payload(self):
        stats = chess.sergebot_ops_stats.collect_sergebot_ops_stats()
        retrain = chess.sergebot_retrain.job_to_dict(
            chess.sergebot_retrain.latest_job(),
        )
        # Faster refresh while a job is active.
        refresh = 5 if retrain.get("active") else self.refresh_seconds
        return stats, retrain, refresh

    def get(self, request):
        stats, retrain, refresh = self._payload()
        accept = request.headers.get("Accept") or ""
        wants_json = (
            request.GET.get("format") == "json" or "application/json" in accept
        )
        if wants_json:
            body = {
                **stats,
                "retrain": retrain,
                "checked_at": stats["checked_at"].isoformat(),
                "refresh_seconds": refresh,
            }
            response = JsonResponse(body)
            response["Cache-Control"] = "private, no-store"
            return response

        response = render(
            request,
            "ops/sergebot.html",
            {
                "stats": {**stats, "retrain": retrain},
                "retrain": retrain,
                "checked_at": stats["checked_at"],
                "refresh_seconds": refresh,
                "flash_error": request.GET.get("error") or "",
                "flash_ok": request.GET.get("ok") or "",
            },
        )
        response["Cache-Control"] = "private, no-store"
        return response

    def post(self, request):
        action = (request.POST.get("action") or "").strip()
        if action != "dry_run":
            messages.error(request, "Unknown SergeBot action")
            return redirect(reverse("ops_sergebot"))

        try:
            job = chess.sergebot_retrain.start_dry_run_job(user=request.user)
        except chess.sergebot_retrain.RetrainBusyError:
            return redirect(
                f"{reverse('ops_sergebot')}?error=busy",
            )

        return redirect(
            f"{reverse('ops_sergebot')}?ok=started&job={job.pk}",
        )


def portfolio_page_not_found(request, exception):
    """Public 404 page matching the Next.js not-found screen."""
    return render(
        request,
        "404.html",
        {
            "csp_nonce": getattr(request, "csp_nonce", "") or "",
        },
        status=404,
    )


def portfolio_server_error(request):
    """
    Public 500 page matching the Next.js error screen.

    Rendered without RequestContext so a broken context processor cannot
    take down the error page itself.
    """
    nonce = getattr(request, "csp_nonce", "") or ""
    path = getattr(request, "path", "") or "/"
    try:
        body = render_to_string(
            "500.html",
            {
                "csp_nonce": nonce,
                "request_path": path,
            },
        )
    except Exception:
        body = (
            '<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8">'
            "<title>500</title></head><body>"
            "<p>500</p><h1>Back-end уволился</h1>"
            '<p><a href="/">На главную</a></p></body></html>'
        )

    return HttpResponse(
        body,
        status=500,
        content_type="text/html; charset=utf-8",
    )
