from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("incident", "0003_incident_refine_categories"),
    ]

    operations = [
        migrations.RenameField(
            model_name="incident",
            old_name="reporter_email",
            new_name="reporter_contact",
        ),
        migrations.AlterField(
            model_name="incident",
            name="reporter_contact",
            field=models.CharField(
                blank=True,
                default="",
                help_text="Свободный контакт: Telegram, email и т.п.",
                max_length=200,
            ),
        ),
    ]
