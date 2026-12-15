import uuid
from django.db import migrations, models


def populate_wishlist_uuids(apps, schema_editor):
    Wishlist = apps.get_model("wishlist", "Wishlist")
    for item in Wishlist.objects.all():
        item.uuid_id = uuid.uuid4()
        item.save(update_fields=["uuid_id"])


class Migration(migrations.Migration):

    dependencies = [
        ("wishlist", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="wishlist",
            name="uuid_id",
            field=models.UUIDField(null=True),
        ),
        migrations.RunPython(populate_wishlist_uuids, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name="wishlist",
            name="id",
        ),
        migrations.RenameField(
            model_name="wishlist",
            old_name="uuid_id",
            new_name="id",
        ),
        migrations.AlterField(
            model_name="wishlist",
            name="id",
            field=models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False),
        ),
    ]
