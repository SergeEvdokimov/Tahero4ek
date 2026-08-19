__all__ = ["ContentSecurityPolicyMiddleware"]

import secrets

import django.conf


def _is_admin_path(path: str) -> bool:
    return (path or "").startswith("/admin/")


class ContentSecurityPolicyMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        nonce = secrets.token_urlsafe(16)
        request.csp_nonce = nonce

        response = self.get_response(request)

        if _is_admin_path(getattr(request, "path", "")):
            policy = getattr(
                django.conf.settings,
                "CONTENT_SECURITY_POLICY_ADMIN",
                "",
            )
        else:
            policy_template = getattr(
                django.conf.settings,
                "CONTENT_SECURITY_POLICY",
                "",
            )
            if policy_template and "{nonce}" in policy_template:
                policy = policy_template.format(nonce=nonce)
            else:
                policy = policy_template

        if policy:
            response["Content-Security-Policy"] = policy

        return response
