from rest_framework import serializers
from app.accounts.serializers import UserSerializer
from .models import Store


class StoreSerializer(serializers.ModelSerializer):
    vendor = UserSerializer(read_only=True)

    class Meta:
        model = Store
        fields = (
            "id",
            "vendor",
            "store_name",
            "description",
            "logo",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "vendor", "created_at", "updated_at")

    def validate_logo(self, value):
        if value and value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError("Store logo size must not exceed 5 MB.")
        return value

    def validate(self, attrs):
        if self.instance is None:
            user = self.context["request"].user
            if Store.objects.filter(vendor=user).exists():
                raise serializers.ValidationError("You already have a store.")
        return attrs
