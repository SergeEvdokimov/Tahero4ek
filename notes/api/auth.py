__all__ = ["IsVerifiedStaff", "StaffMeView"]

from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView

import core.auth_utils


class IsVerifiedStaff(BasePermission):
    """Staff with completed OTP challenge (admin document upload bar)."""

    def has_permission(self, request, view):
        return core.auth_utils.staff_may_manage_documents(request.user)


@method_decorator(ensure_csrf_cookie, name="dispatch")
class StaffMeView(APIView):
    """
    Session probe for Next.js staff-only pages (e.g. /dev/smoke).

    Requires authenticated staff with verified 2FA device in the session.
    Also sets the csrftoken cookie for subsequent staff POSTs.
    """

    permission_classes = [IsVerifiedStaff]

    def get(self, request):
        user = request.user
        return Response(
            {
                "authenticated": True,
                "is_staff": True,
                "is_verified": True,
                "username": user.get_username(),
            },
        )
