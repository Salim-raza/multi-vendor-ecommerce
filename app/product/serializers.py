from django.db import transaction
from django.db.models import Avg, Count, Q
from rest_framework import serializers
from app.accounts.serializers import UserSerializer
from app.categories.models import Category
from app.stores.models import Store
from .models import Product, ProductSize


class ProductCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = (
            "id",
            "name",
            "description",
            "image",
            "is_active",
            "created_at",
        )


class ProductSizeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductSize
        fields = (
            "id",
            "size",
        )


class ProductStoreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Store
        fields = (
            "id",
            "store_name",
            "logo",
        )


class ProductSerializer(serializers.ModelSerializer):
    sizes = serializers.ListField(
        child=serializers.CharField(max_length=50),
        write_only=True,
        required=False,
    )

    class Meta:
        model = Product
        fields = (
            "id",
            "user",
            "store",
            "product_name",
            "slug",
            "description",
            "image",
            "price",
            "category",
            "quantity",
            "discount_percentage",
            "discount_expired_date",
            "sizes",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "user", "store", "slug", "created_at", "updated_at")

    def validate_sizes(self, value):
        cleaned_sizes = []
        seen = set()
        for item in value:
            size = item.strip()
            if not size:
                raise serializers.ValidationError("Size value cannot be blank.")
            if size in seen:
                raise serializers.ValidationError(
                    "Duplicate sizes are not allowed for the same product."
                )
            seen.add(size)
            cleaned_sizes.append(size)
        return cleaned_sizes

    def create(self, validated_data):
        sizes = validated_data.pop("sizes", None)
        with transaction.atomic():
            product = super().create(validated_data)
            if sizes:
                ProductSize.objects.bulk_create(
                    [ProductSize(product=product, size=size) for size in sizes]
                )
        return product

    def update(self, instance, validated_data):
        sizes = validated_data.pop("sizes", None)
        with transaction.atomic():
            product = super().update(instance, validated_data)
            if sizes is not None:
                instance.sizes.all().delete()
                if sizes:
                    ProductSize.objects.bulk_create(
                        [ProductSize(product=instance, size=size) for size in sizes]
                    )
        return product


class ProductUpdateSerializer(ProductSerializer):
    class Meta(ProductSerializer.Meta):
        extra_kwargs = {
            "product_name": {"required": False},
            "description": {"required": False},
            "price": {"required": False},
        }


class ProductDetailSerializer(ProductSerializer):
    user = UserSerializer(read_only=True)
    store = ProductStoreSerializer(read_only=True)
    category = ProductCategorySerializer(read_only=True)
    sizes = ProductSizeSerializer(many=True, read_only=True)
    average_rating = serializers.SerializerMethodField()
    total_reviews = serializers.SerializerMethodField()
    rating_distribution = serializers.SerializerMethodField()

    class Meta(ProductSerializer.Meta):
        fields = ProductSerializer.Meta.fields + (
            "average_rating",
            "total_reviews",
            "rating_distribution",
        )

    def _get_rating_stats(self, obj):
        if hasattr(obj, "total_reviews"):
            return {
                "average_rating": obj.average_rating,
                "total_reviews": obj.total_reviews,
                "rating_5": obj.rating_5,
                "rating_4": obj.rating_4,
                "rating_3": obj.rating_3,
                "rating_2": obj.rating_2,
                "rating_1": obj.rating_1,
            }
        return obj.reviews.aggregate(
            average_rating=Avg("rating"),
            total_reviews=Count("id"),
            rating_5=Count("id", filter=Q(rating=5)),
            rating_4=Count("id", filter=Q(rating=4)),
            rating_3=Count("id", filter=Q(rating=3)),
            rating_2=Count("id", filter=Q(rating=2)),
            rating_1=Count("id", filter=Q(rating=1)),
        )

    def get_average_rating(self, obj) -> float:
        stats = self._get_rating_stats(obj)
        avg = stats["average_rating"]
        return round(float(avg), 2) if avg is not None else 0.0

    def get_total_reviews(self, obj) -> int:
        return self._get_rating_stats(obj)["total_reviews"] or 0

    def get_rating_distribution(self, obj) -> dict[str, int]:
        stats = self._get_rating_stats(obj)
        return {
            "5": stats["rating_5"] or 0,
            "4": stats["rating_4"] or 0,
            "3": stats["rating_3"] or 0,
            "2": stats["rating_2"] or 0,
            "1": stats["rating_1"] or 0,
        }
