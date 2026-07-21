import django.urls

import chess.views

app_name = "chess"

urlpatterns = [
    django.urls.path("", chess.views.chess_home, name="home"),
    django.urls.path("timeline/", chess.views.chess_timeline, name="timeline"),
    django.urls.path(
        "games/",
        chess.views.chess_games_list,
        name="games_list",
    ),
    django.urls.path(
        "games/detail/<slug:slug>/",
        chess.views.chess_game_detail,
        name="game_detail",
    ),
]
