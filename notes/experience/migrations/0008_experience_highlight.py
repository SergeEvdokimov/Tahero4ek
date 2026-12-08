from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("experience", "0007_private_document_storage"),
    ]

    operations = [
        migrations.AddField(
            model_name="experience",
            name="highlight",
            field=models.CharField(
                blank=True,
                help_text="Одна строка для главной",
                max_length=160,
                verbose_name="Превью для главной",
            ),
        ),
    ]
