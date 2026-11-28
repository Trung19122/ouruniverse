from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("memories", "0006_loveletter_keepsake_loveletter_mood_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="loveletter",
            name="attachment",
            field=models.ImageField(
                blank=True,
                upload_to="letters/%Y/%m/",
                verbose_name="Ảnh tải lên",
            ),
        ),
    ]
