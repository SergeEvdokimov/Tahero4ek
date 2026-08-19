# Generated manually for SpecialGame publish/import fields

from django.db import migrations, models


def mark_existing_ready(apps, schema_editor):
    import re
    from urllib.parse import urlparse

    SpecialGame = apps.get_model("chess", "SpecialGame")
    SpecialGame.objects.all().update(ready_to_publish=True)

    id_re = re.compile(r"^[A-Za-z0-9]{8}$")
    for game in SpecialGame.objects.exclude(game_url__isnull=True).exclude(
        game_url="",
    ):
        raw = (game.game_url or "").strip()
        if not raw:
            continue
        if not raw.startswith(("http://", "https://")):
            raw = "https://" + raw
        parsed = urlparse(raw)
        if parsed.netloc.lower() not in {"lichess.org", "www.lichess.org"}:
            continue
        parts = [p for p in parsed.path.split("/") if p]
        if not parts:
            continue
        candidate = parts[0]
        if candidate in {"embed", "game", "analysis"}:
            candidate = parts[1] if len(parts) > 1 else ""
        if id_re.match(candidate):
            # Avoid unique collisions if any
            if (
                not SpecialGame.objects.filter(lichess_id=candidate)
                .exclude(pk=game.pk)
                .exists()
            ):
                game.lichess_id = candidate
                game.save(update_fields=["lichess_id"])


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("chess", "0006_specialgame_board_thumb"),
    ]

    operations = [
        migrations.AddField(
            model_name="specialgame",
            name="lichess_id",
            field=models.CharField(
                blank=True,
                db_index=True,
                default="",
                help_text="ID партии на Lichess (уникален, если задан).",
                max_length=16,
                verbose_name="Lichess ID",
            ),
        ),
        migrations.AddField(
            model_name="specialgame",
            name="rating_delta",
            field=models.IntegerField(
                blank=True,
                help_text="Изменение рейтинга по партии (из PGN White/BlackRatingDiff).",
                null=True,
                verbose_name="Δ рейтинга",
            ),
        ),
        migrations.AddField(
            model_name="specialgame",
            name="ready_to_publish",
            field=models.BooleanField(
                default=False,
                help_text="Если выключено — партия скрыта из публичного архива и витрин.",
                verbose_name="Готово к публикации",
            ),
        ),
        migrations.AlterField(
            model_name="specialgame",
            name="title",
            field=models.CharField(
                blank=True,
                default="",
                max_length=200,
                verbose_name="Название партии",
            ),
        ),
        migrations.AddIndex(
            model_name="specialgame",
            index=models.Index(
                fields=["ready_to_publish", "-date_played"],
                name="chess_speci_ready_t_7d2c1a_idx",
            ),
        ),
        migrations.AddConstraint(
            model_name="specialgame",
            constraint=models.UniqueConstraint(
                condition=~models.Q(lichess_id=""),
                fields=("lichess_id",),
                name="specialgame_lichess_id_unique_when_set",
            ),
        ),
        migrations.RunPython(mark_existing_ready, noop_reverse),
    ]
