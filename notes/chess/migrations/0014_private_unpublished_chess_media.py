import chess.storage
from django.db import migrations, models


def quarantine_unpublished_chess_media(apps, schema_editor):
    SpecialGame = apps.get_model("chess", "SpecialGame")
    for game in SpecialGame.objects.filter(ready_to_publish=False).iterator():
        chess.storage.sync_chess_game_media_visibility(game)


def noop_reverse(apps, schema_editor):
    return None


class Migration(migrations.Migration):
    dependencies = [
        ("chess", "0013_chessriskanalysis"),
    ]

    operations = [
        migrations.AlterField(
            model_name="specialgame",
            name="board_thumb",
            field=models.ImageField(
                blank=True,
                help_text=(
                    "Кеш thumbnail с Lichess. "
                    "Можно заполнить командой sync_lichess_board_thumbs."
                ),
                null=True,
                storage=chess.storage.chess_game_media_storage,
                upload_to="chess/games/thumbs/",
                verbose_name="Превью доски (Lichess)",
            ),
        ),
        migrations.AlterField(
            model_name="specialgame",
            name="main_image",
            field=models.ImageField(
                blank=True,
                null=True,
                storage=chess.storage.chess_game_media_storage,
                upload_to="chess/games/main/",
                verbose_name="Главное изображение",
            ),
        ),
        migrations.RunPython(
            quarantine_unpublished_chess_media,
            noop_reverse,
        ),
    ]
