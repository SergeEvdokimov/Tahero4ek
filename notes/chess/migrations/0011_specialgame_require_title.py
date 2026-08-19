from django.db import migrations, models


def fill_untitled_games(apps, schema_editor):
    SpecialGame = apps.get_model("chess", "SpecialGame")
    result_labels = {
        "win": "победа",
        "loss": "поражение",
        "draw": "ничья",
    }
    for game in SpecialGame.objects.all().iterator():
        if (game.title or "").strip():
            continue

        opponent = (game.opponent or "").strip() or "соперник"
        opening = (game.opening or "").strip()
        result_label = result_labels.get(
            (game.result or "").strip().lower(),
            "",
        )
        if opponent.lower() == "kire1234":
            title = (
                f"{opening} vs kire1234" if opening else "Blitz vs kire1234"
            )
        elif opening:
            title = f"{opening} vs {opponent}"
        else:
            title = f"Партия vs {opponent}"

        if result_label and opponent.lower() != "kire1234":
            title = f"{title} ({result_label})"

        game.title = title[:200]
        game.ready_to_publish = True
        game.save(update_fields=["title", "ready_to_publish"])


class Migration(migrations.Migration):

    dependencies = [
        ("chess", "0010_specialgame_description_ai"),
    ]

    operations = [
        migrations.RunPython(fill_untitled_games, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="specialgame",
            name="title",
            field=models.CharField(
                help_text="Если оставить пустым, подставится дебют и соперник.",
                max_length=200,
                verbose_name="Название партии",
            ),
        ),
    ]
