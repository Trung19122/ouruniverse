import django.db.models.deletion
from django.db import migrations, models


def create_accounts_and_assign_memories(apps, schema_editor):
    ViewerAccount = apps.get_model("memories", "ViewerAccount")
    Memory = apps.get_model("memories", "Memory")
    database = schema_editor.connection.alias

    trung, _ = ViewerAccount.objects.using(database).get_or_create(
        slug="trung",
        defaults={"display_name": "Trung", "pin_hash": "", "pin_version": 1},
    )
    avani, _ = ViewerAccount.objects.using(database).get_or_create(
        slug="avani",
        defaults={"display_name": "Avani", "pin_hash": "", "pin_version": 1},
    )
    Memory.objects.using(database).filter(author="hers").update(owner_id=avani.pk)
    Memory.objects.using(database).exclude(author="hers").update(owner_id=trung.pk)


def restore_memory_authors(apps, schema_editor):
    Memory = apps.get_model("memories", "Memory")
    database = schema_editor.connection.alias
    Memory.objects.using(database).filter(owner__slug="avani").update(author="hers")
    Memory.objects.using(database).exclude(owner__slug="avani").update(author="his")


class Migration(migrations.Migration):

    dependencies = [
        ("memories", "0002_memory_memoryphoto"),
    ]

    operations = [
        migrations.CreateModel(
            name="ViewerAccount",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("slug", models.SlugField(max_length=20, unique=True)),
                ("display_name", models.CharField(max_length=40, verbose_name="Tên hiển thị")),
                ("pin_hash", models.CharField(blank=True, max_length=128)),
                ("pin_version", models.PositiveIntegerField(default=1)),
            ],
            options={
                "verbose_name": "Tài khoản người xem",
                "verbose_name_plural": "Tài khoản người xem",
                "ordering": ("id",),
            },
        ),
        migrations.AddField(
            model_name="memory",
            name="owner",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="memories",
                to="memories.vieweraccount",
                verbose_name="Người lưu",
            ),
        ),
        migrations.RunPython(create_accounts_and_assign_memories, restore_memory_authors),
        migrations.RemoveField(model_name="memory", name="author"),
        migrations.RenameField(model_name="memory", old_name="owner", new_name="author"),
        migrations.AlterField(
            model_name="memory",
            name="author",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="memories",
                to="memories.vieweraccount",
                verbose_name="Người lưu",
            ),
        ),
        migrations.RemoveField(model_name="sitesettings", name="viewer_password_hash"),
    ]
