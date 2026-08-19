from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("chess", "0007_specialgame_import_fields"),
    ]

    operations = [
        migrations.DeleteModel(
            name="GameScreenshot",
        ),
    ]
