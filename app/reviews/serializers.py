from rest_framework import serializers
from app.orders.models import Order, OrderItem
from .models import Review


class PublicReviewSerializer(serializers.ModelSerializer):
    reviewer_name = serializers.CharField(source="user.full_name", read_only=True)

    class Meta:
        model = Review
        fields = (
            "id",
            "reviewer_name",
            "rating",
            "comment",
            "created_at",
        )


class ReviewSerializer(serializers.ModelSerializer):
    reviewer_name = serializers.CharField(source="user.full_name", read_only=True)
    product_name = serializers.CharField(source="product.product_name", read_only=True)

    class Meta:
        model = Review
        fields = (
            "id",
            "reviewer_name",
            "product",
            "product_name",
            "order_item",
            "rating",
            "comment",
            "created_at",
            "updated_at",
        )


class ReviewCreateSerializer(serializers.Serializer):
    order_item_id = serializers.PrimaryKeyRelatedField(
        source="order_item",
        queryset=OrderItem.objects.select_related("order", "product"),
    )
    rating = serializers.IntegerField(min_value=1, max_value=5)
    comment = serializers.CharField(required=False, allow_blank=True, default="")

    def validate_order_item_id(self, order_item):
        user = self.context["request"].user
        if order_item.order.user_id != user.id:
            raise serializers.ValidationError("You can only review items from your own orders.")
        if order_item.status != Order.Status.DELIVERED:
            raise serializers.ValidationError(
                "You can only review a product after it has been delivered."
            )
        if order_item.product_id is None:
            raise serializers.ValidationError("This product is no longer available for review.")
        if Review.objects.filter(order_item=order_item).exists():
            raise serializers.ValidationError("You have already reviewed this order item.")
        return order_item

    def create(self, validated_data):
        user = self.context["request"].user
        order_item = validated_data["order_item"]
        return Review.objects.create(
            user=user,
            product=order_item.product,
            order_item=order_item,
            rating=validated_data["rating"],
            comment=validated_data.get("comment", ""),
        )


class ReviewUpdateSerializer(serializers.ModelSerializer):
    rating = serializers.IntegerField(min_value=1, max_value=5)

    class Meta:
        model = Review
        fields = ("rating", "comment")
