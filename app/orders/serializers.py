from decimal import Decimal
from django.db import transaction
from phonenumber_field.serializerfields import PhoneNumberField
from rest_framework import serializers
from app.cart.models import Cart, CartItem
from app.product.models import Product
from .models import Order, OrderItem


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = (
            "id",
            "product",
            "vendor",
            "product_name",
            "product_image",
            "size",
            "quantity",
            "price",
            "subtotal",
            "status",
            "created_at",
            "updated_at",
        )


class OrderDetailSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = (
            "id",
            "full_name",
            "phone",
            "address",
            "total_amount",
            "status",
            "items",
            "created_at",
            "updated_at",
        )


class VendorOrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    total_amount = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = (
            "id",
            "full_name",
            "phone",
            "address",
            "total_amount",
            "status",
            "items",
            "created_at",
            "updated_at",
        )

    def get_total_amount(self, obj) -> str:
        total = sum((item.subtotal for item in obj.items.all()), Decimal("0.00"))
        return f"{total:.2f}"


class OrderCreateSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150, required=False)
    phone = PhoneNumberField(region="BD", required=False)
    address = serializers.CharField(max_length=500, required=False)
    item_sizes = serializers.DictField(
        child=serializers.CharField(max_length=50, allow_blank=False),
        required=False,
        default=dict,
    )

    def validate(self, attrs):
        user = self.context["request"].user
        full_name = attrs.get("full_name") or user.full_name
        phone = attrs.get("phone") or user.phone
        address = attrs.get("address") or user.address

        if not full_name or not str(full_name).strip():
            raise serializers.ValidationError({"full_name": "Full name is required."})
        if not phone:
            raise serializers.ValidationError({"phone": "Phone number is required."})
        if not address or not str(address).strip():
            raise serializers.ValidationError({"address": "Delivery address is required."})

        attrs["full_name"] = str(full_name).strip()
        attrs["phone"] = phone
        attrs["address"] = str(address).strip()
        return attrs

    def create(self, validated_data):
        user = self.context["request"].user
        item_sizes = validated_data.get("item_sizes") or {}

        with transaction.atomic():
            cart = Cart.objects.filter(user=user).first()
            if cart is None:
                raise serializers.ValidationError({"detail": "Your cart is empty."})

            cart_items = list(
                CartItem.objects.select_for_update()
                .filter(cart=cart)
                .select_related("product", "product__user")
            )
            if not cart_items:
                raise serializers.ValidationError({"detail": "Your cart is empty."})

            product_ids = [item.product_id for item in cart_items]
            products = {
                p.id: p
                for p in Product.objects.select_for_update()
                .filter(id__in=product_ids)
                .prefetch_related("sizes")
            }

            order = Order.objects.create(
                user=user,
                full_name=validated_data["full_name"],
                phone=validated_data["phone"],
                address=validated_data["address"],
            )

            total_amount = Decimal("0.00")
            order_items = []
            for cart_item in cart_items:
                product = products[cart_item.product_id]
                if product.quantity < cart_item.quantity:
                    raise serializers.ValidationError(
                        {
                            "detail": (
                                f"Insufficient stock for {product.product_name}. "
                                f"Available: {product.quantity}."
                            )
                        }
                    )

                requested_size = item_sizes.get(str(product.id)) or item_sizes.get(str(cart_item.id)) or ""
                requested_size = requested_size.strip()
                if requested_size:
                    valid_sizes = {s.size for s in product.sizes.all()}
                    if requested_size not in valid_sizes:
                        raise serializers.ValidationError(
                            {
                                "item_sizes": (
                                    f"Size '{requested_size}' is not valid for {product.product_name}."
                                )
                            }
                        )

                unit_price = product.price
                subtotal = unit_price * cart_item.quantity
                total_amount += subtotal

                product.quantity -= cart_item.quantity
                product.save(update_fields=["quantity", "updated_at"])

                order_items.append(
                    OrderItem(
                        order=order,
                        product=product,
                        vendor=product.user,
                        product_name=product.product_name,
                        product_image=product.image.name if product.image else None,
                        size=requested_size,
                        quantity=cart_item.quantity,
                        price=unit_price,
                        subtotal=subtotal,
                    )
                )

            OrderItem.objects.bulk_create(order_items)
            order.total_amount = total_amount
            order.save(update_fields=["total_amount", "updated_at"])
            cart.items.all().delete()

        return Order.objects.prefetch_related("items").get(pk=order.pk)


class OrderItemStatusUpdateSerializer(serializers.ModelSerializer):
    status = serializers.ChoiceField(choices=Order.Status.choices)

    class Meta:
        model = OrderItem
        fields = ("status",)

    def validate_status(self, value):
        allowed = Order.ALLOWED_TRANSITIONS.get(self.instance.status, set())
        if value not in allowed:
            raise serializers.ValidationError(
                f"Cannot change status from {self.instance.status} to {value}."
            )
        return value

    def update(self, instance, validated_data):
        new_status = validated_data["status"]
        with transaction.atomic():
            instance.status = new_status
            instance.save(update_fields=["status", "updated_at"])
            if new_status == Order.Status.CANCELLED and instance.product_id:
                product = Product.objects.select_for_update().get(pk=instance.product_id)
                product.quantity += instance.quantity
                product.save(update_fields=["quantity", "updated_at"])
            instance.order.sync_status()
        return instance


class OrderCancelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = ("id", "status")
        read_only_fields = ("id", "status")

    def validate(self, attrs):
        cancellable = {Order.Status.PENDING, Order.Status.CONFIRMED}
        items = list(self.instance.items.all())
        if not items or all(item.status == Order.Status.CANCELLED for item in items):
            raise serializers.ValidationError({"detail": "Order is already cancelled."})
        for item in items:
            if item.status != Order.Status.CANCELLED and item.status not in cancellable:
                raise serializers.ValidationError(
                    {
                        "detail": (
                            f"Cannot cancel order because item '{item.product_name}' "
                            f"is already {item.status}."
                        )
                    }
                )
        return attrs

    def update(self, instance, validated_data):
        with transaction.atomic():
            for item in instance.items.select_related("product").exclude(status=Order.Status.CANCELLED):
                item.status = Order.Status.CANCELLED
                item.save(update_fields=["status", "updated_at"])
                if item.product_id:
                    product = Product.objects.select_for_update().get(pk=item.product_id)
                    product.quantity += item.quantity
                    product.save(update_fields=["quantity", "updated_at"])
            instance.sync_status()
        return instance
