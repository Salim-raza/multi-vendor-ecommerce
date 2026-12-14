import uuid
import django.db.models.deletion
from django.db import migrations, models


def populate_cart_uuids(apps, schema_editor):
    Cart = apps.get_model("cart", "Cart")
    CartItem = apps.get_model("cart", "CartItem")

    cart_uuid_map = {}
    for cart in Cart.objects.all():
        new_id = uuid.uuid4()
        cart.uuid_id = new_id
        cart.save(update_fields=["uuid_id"])
        cart_uuid_map[cart.pk] = new_id

    for item in CartItem.objects.all():
        item.uuid_id = uuid.uuid4()
        item.cart_uuid = cart_uuid_map[item.cart_id]
        item.save(update_fields=["uuid_id", "cart_uuid"])


class Migration(migrations.Migration):

    dependencies = [
        ("cart", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="cart",
            name="uuid_id",
            field=models.UUIDField(null=True),
        ),
        migrations.AddField(
            model_name="cartitem",
            name="uuid_id",
            field=models.UUIDField(null=True),
        ),
        migrations.AddField(
            model_name="cartitem",
            name="cart_uuid",
            field=models.UUIDField(null=True),
        ),
        migrations.RunPython(populate_cart_uuids, migrations.RunPython.noop),
        migrations.RemoveConstraint(
            model_name="cartitem",
            name="unique_cart_product",
        ),
        migrations.RemoveField(
            model_name="cartitem",
            name="cart",
        ),
        migrations.RemoveField(
            model_name="cart",
            name="id",
        ),
        migrations.RemoveField(
            model_name="cartitem",
            name="id",
        ),
        migrations.RenameField(
            model_name="cart",
            old_name="uuid_id",
            new_name="id",
        ),
        migrations.RenameField(
            model_name="cartitem",
            old_name="uuid_id",
            new_name="id",
        ),
        migrations.AlterField(
            model_name="cart",
            name="id",
            field=models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False),
        ),
        migrations.AlterField(
            model_name="cartitem",
            name="id",
            field=models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False),
        ),
        migrations.RenameField(
            model_name="cartitem",
            old_name="cart_uuid",
            new_name="cart",
        ),
        migrations.AlterField(
            model_name="cartitem",
            name="cart",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="items", to="cart.cart"),
        ),
        migrations.AddConstraint(
            model_name="cartitem",
            constraint=models.UniqueConstraint(fields=("cart", "product"), name="unique_cart_product"),
        ),
    ]
