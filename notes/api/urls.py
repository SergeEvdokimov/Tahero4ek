from django.urls import path

from api.auth import StaffMeView
from api.chess import (
    ChessGameDetailView,
    ChessGamesListView,
    ChessHomeView,
    ChessTimelineEventsView,
    ChessTimelineView,
)
from api.chess_risk import ChessGameRiskView
from api.chess_sergebot import SergeBotConfigView, SergeBotMoveView
from api.experience import ExperienceDetailView, ExperienceListView
from api.homepage import HomepageView
from api.staff_chess import StaffLichessGameImportView
from api.staff_ratings import StaffLichessRatingSyncView
from api.views import HealthView

app_name = "api"

urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("auth/me/", StaffMeView.as_view(), name="auth-me"),
    path(
        "staff/chess/games/import",
        StaffLichessGameImportView.as_view(),
        name="staff-chess-game-import",
    ),
    path(
        "staff/chess/games/import/",
        StaffLichessGameImportView.as_view(),
        name="staff-chess-game-import-slash",
    ),
    path(
        "staff/chess/ratings/sync/",
        StaffLichessRatingSyncView.as_view(),
        name="staff-chess-ratings-sync",
    ),
    path(
        "staff/chess/ratings/sync",
        StaffLichessRatingSyncView.as_view(),
        name="staff-chess-ratings-sync-noslash",
    ),
    path("homepage/", HomepageView.as_view(), name="homepage"),
    path("chess/home/", ChessHomeView.as_view(), name="chess-home"),
    path(
        "chess/sergebot/config/",
        SergeBotConfigView.as_view(),
        name="chess-sergebot-config",
    ),
    path(
        "chess/sergebot/config",
        SergeBotConfigView.as_view(),
        name="chess-sergebot-config-noslash",
    ),
    path(
        "chess/sergebot/move/",
        SergeBotMoveView.as_view(),
        name="chess-sergebot-move",
    ),
    path(
        "chess/sergebot/move",
        SergeBotMoveView.as_view(),
        name="chess-sergebot-move-noslash",
    ),
    path(
        "chess/timeline/",
        ChessTimelineView.as_view(),
        name="chess-timeline",
    ),
    path(
        "chess/timeline",
        ChessTimelineView.as_view(),
        name="chess-timeline-noslash",
    ),
    path(
        "chess/timeline/events",
        ChessTimelineEventsView.as_view(),
        name="chess-timeline-events",
    ),
    path(
        "chess/timeline/events/",
        ChessTimelineEventsView.as_view(),
        name="chess-timeline-events-slash",
    ),
    path("chess/games", ChessGamesListView.as_view(), name="chess-games"),
    path(
        "chess/games/",
        ChessGamesListView.as_view(),
        name="chess-games-slash",
    ),
    path(
        "chess/games/<slug:slug>/risk/",
        ChessGameRiskView.as_view(),
        name="chess-game-risk",
    ),
    path(
        "chess/games/<slug:slug>/risk",
        ChessGameRiskView.as_view(),
        name="chess-game-risk-noslash",
    ),
    path(
        "chess/games/<slug:slug>/",
        ChessGameDetailView.as_view(),
        name="chess-game-detail",
    ),
    path(
        "chess/games/<slug:slug>",
        ChessGameDetailView.as_view(),
        name="chess-game-detail-noslash",
    ),
    path("experience/", ExperienceListView.as_view(), name="experience-list"),
    path(
        "experience/<int:pk>/",
        ExperienceDetailView.as_view(),
        name="experience-detail",
    ),
]
