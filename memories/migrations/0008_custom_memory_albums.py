from django.db import migrations, models


LEGACY_ALBUM_LABELS = {
    "trips": "Chuyến đi xa",
    "coffee": "Cà phê & Trò chuyện",
    "sweet": "Góc ngọt ngào",
    "winter": "Kỷ niệm mùa đông",
}


def rename_legacy_albums(apps, schema_editor):
    Memory = apps.get_model("memories", "Memory")
    database = schema_editor.connection.alias
    for old_name, new_name in LEGACY_ALBUM_LABELS.items():
        Memory.objects.using(database).filter(album=old_name).update(album=new_name)


def restore_legacy_album_names(apps, schema_editor):
    Memory = apps.get_model("memories", "Memory")
    database = schema_editor.connection.alias
    for old_name, new_name in LEGACY_ALBUM_LABELS.items():
        Memory.objects.using(database).filter(album=new_name).update(album=old_name)


class Migration(migrations.Migration):

    dependencies = [
        ("memories", "0007_loveletter_attachment"),
    ]

    operations = [
        migrations.RunPython(rename_legacy_albums, restore_legacy_album_names),
        migrations.AlterField(
            model_name="memory",
            name="album",
            field=models.CharField(max_length=50, verbose_name="Bộ sưu tập"),
        ),
    ]
