from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("experience", "0004_alter_experiencedocument_document_file"),
    ]

    operations = [
        migrations.AddField(
            model_name="experience",
            name="card_accent",
            field=models.CharField(
                choices=[
                    ("ordinary", "Обычный"),
                    ("blue", "Синий"),
                    ("red", "Красный"),
                ],
                default="ordinary",
                max_length=16,
                verbose_name="Цвет карточки",
            ),
        ),
    ]
