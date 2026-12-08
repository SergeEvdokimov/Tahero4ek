from django.db import migrations, models


def remap_legacy_categories(apps, schema_editor):
    Incident = apps.get_model("incident", "Incident")
    # Old broad slugs → closest refined value.
    Incident.objects.filter(category="security").update(category="auth")


def noop_reverse(apps, schema_editor):
    Incident = apps.get_model("incident", "Incident")
    Incident.objects.filter(category="auth").update(category="security")


class Migration(migrations.Migration):
    dependencies = [
        ("incident", "0002_incident_no_default_permissions"),
    ]

    operations = [
        migrations.AlterField(
            model_name="incident",
            name="category",
            field=models.CharField(
                choices=[
                    ("auth", "Auth / доступ"),
                    ("idor", "IDOR / чужие объекты"),
                    ("injection", "XSS / инъекции"),
                    ("csrf", "CSRF / сессии"),
                    ("rate_limit", "Rate limit / брутфорс"),
                    ("info_leak", "Утечка данных / логов"),
                    ("infra", "Инфра / мисконфиг"),
                    ("bug", "Функциональный баг"),
                    ("abuse", "Abuse / спам"),
                    ("other", "Другое"),
                ],
                default="auth",
                max_length=32,
            ),
        ),
        migrations.RunPython(remap_legacy_categories, noop_reverse),
    ]
