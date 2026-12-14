import django.db.models.deletion
from django.db import migrations, models


def assign_existing_product_stores(apps, schema_editor):
    Product = apps.get_model("product", "Product")
    Store = apps.get_model("stores", "Store")
    for product in Product.objects.filter(store__isnull=True).select_related("user"):
        store_name = (
            f"{product.user.full_name}'s Store"
            if getattr(product.user, "full_name", "")
            else f"{product.user.username}'s Store"
        )
        store, _ = Store.objects.get_or_create(
            vendor=product.user,
            defaults={"store_name": store_name[:255]},
        )
        product.store = store
        product.save(update_fields=["store"])


class Migration(migrations.Migration):

    dependencies = [
        ("product", "0004_remove_product_available_size_and_more"),
        ("stores", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="product",
            name="store",
            field=models.ForeignKey(
                db_constraint=False,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="products",
                to="stores.store",
            ),
        ),
        migrations.RunPython(assign_existing_product_stores, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="product",
            name="store",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="products",
                to="stores.store",
            ),
        ),
    ]
