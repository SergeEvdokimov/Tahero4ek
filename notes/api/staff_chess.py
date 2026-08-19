__all__ = [
    "StaffImportRateThrottle",
    "StaffLichessGameImportView",
]

import logging

from django.contrib.admin.sites import site as default_admin_site
from django.urls import reverse
from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from api.auth import IsVerifiedStaff
import chess.description_quota
import chess.lichess_import
import chess.models

logger = logging.getLogger(__name__)


def _as_bool(value):
    if isinstance(value, bool):
        return value

    if isinstance(value, (int, float)):
        return bool(value)

    if isinstance(value, str):
        return value.strip().lower() in ("1", "true", "yes", "on")

    return False


class StaffImportRateThrottle(UserRateThrottle):
    """Tight limit on Lichess outbound imports (staff session)."""

    scope = "staff_import"


class StaffLichessGameImportView(APIView):
    """Staff-only Lichess import for the Next.js form."""

    authentication_classes = [SessionAuthentication]
    permission_classes = [IsVerifiedStaff]
    throttle_classes = [StaffImportRateThrottle]

    def post(self, request):
        data = request.data if hasattr(request, "data") else {}
        game_url = (data.get("game_url") or "").strip()
        title = (data.get("title") or "").strip()
        description = (data.get("description") or "").strip()
        is_featured = _as_bool(data.get("is_featured"))
        show_on_home = _as_bool(data.get("show_on_home"))
        generate_description = not bool(description)

        ai_quotas = None
        if generate_description:
            try:
                ai_quotas = (
                    chess.description_quota.reserve_ai_description_quota(
                        request.user,
                    )
                )
            except chess.description_quota.AiDescriptionQuotaExceeded as exc:
                return Response(
                    {"detail": exc.message},
                    status=exc.status_code,
                )

        try:
            game = chess.lichess_import.import_lichess_game(
                game_url=game_url,
                title=title,
                description=description,
                is_featured=is_featured,
                show_on_home=show_on_home,
                generate_description=generate_description,
                quota_user_id=(
                    request.user.pk if generate_description else None
                ),
            )
        except chess.lichess_import.LichessImportError as exc:
            logger.warning(
                "Lichess import failed for staff user=%s: %s",
                getattr(request.user, "username", "?"),
                exc.message,
            )
            return Response(
                {"detail": exc.message},
                status=exc.status_code,
            )

        logger.info(
            "Lichess game imported: id=%s slug=%s lichess_id=%s by user=%s",
            game.pk,
            game.slug,
            game.lichess_id,
            getattr(request.user, "username", "?"),
        )

        if (
            generate_description
            and game.description_status
            == chess.models.SpecialGame.DescriptionStatus.PENDING
        ):
            chess.description_quota.notify_ai_description_enqueued(
                request,
                game,
                quotas=ai_quotas,
            )

        admin_url = reverse(
            f"admin:{game._meta.app_label}_{game._meta.model_name}_change",
            args=[game.pk],
            current_app=default_admin_site.name,
        )
        slug_note = None
        if chess.lichess_import.title_needs_ascii_slug_fallback(game.title):
            slug_note = (
                "В названии кириллица: URL-slug сформирован как "
                f"«{game.slug}». При желании поменяй slug в админке."
            )

        if game.ready_to_publish:
            message = "Партия добавлена."
        else:
            message = "Партия создана."

        if slug_note:
            message = f"{message} {slug_note}"

        if (
            game.description_status
            == chess.models.SpecialGame.DescriptionStatus.PENDING
        ):
            message = f"{message} Описание поставлено в очередь AI."

        return Response(
            {
                "ok": True,
                "message": message,
                "ready_to_publish": game.ready_to_publish,
                "slug_note": slug_note,
                "game": {
                    "id": game.pk,
                    "slug": game.slug,
                    "title": game.title,
                    "lichess_id": game.lichess_id,
                    "rating_delta": game.rating_delta,
                    "ready_to_publish": game.ready_to_publish,
                    "description_status": game.description_status,
                    "description_error": game.description_error,
                    "archive_path": (
                        f"/chess/games/{game.slug}"
                        if game.ready_to_publish
                        else None
                    ),
                    "admin_url": admin_url,
                },
            },
            status=status.HTTP_201_CREATED,
        )
