from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("incident", "0004_reporter_contact_freeform"),
    ]

    operations = [
        migrations.AddField(
            model_name="incident",
            name="reporter_login",
            field=models.CharField(
                blank=True,
                default="",
                help_text="Логин на сайте (если есть), опционально.",
                max_length=150,
            ),
        ),
    ]
