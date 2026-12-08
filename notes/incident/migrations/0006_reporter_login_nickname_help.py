from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("incident", "0005_reporter_login"),
    ]

    operations = [
        migrations.AlterField(
            model_name="incident",
            name="reporter_login",
            field=models.CharField(
                blank=True,
                default="",
                help_text="Ник / псевдоним репортера, опционально.",
                max_length=150,
                verbose_name="Ник",
            ),
        ),
    ]
