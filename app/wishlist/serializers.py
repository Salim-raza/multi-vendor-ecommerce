from rest_framework import serializers
from app.product.models import Product
from app.product.serializers import ProductSerializer
from .models import Wishlist


class WishlistSerializer(serializers.ModelSerializer):
    product_id = serializers.PrimaryKeyRelatedField(
        source="product",
        queryset=Product.objects.all(),
    )
    product_details = ProductSerializer(source="product", read_only=True)

    class Meta:
        model = Wishlist
        fields = (
            "id",
            "product_id",
            "product_details",
            "created_at",
        )
        read_only_fields = ("id", "created_at")

    def validate_product_id(self, value):
        user = self.context["request"].user
        if Wishlist.objects.filter(user=user, product=value).exists():
            raise serializers.ValidationError("This product is already in your wishlist.")
        return value
