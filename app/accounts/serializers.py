from rest_framework import serializers
from .models import CustomUser as User
from phonenumber_field.serializerfields import PhoneNumberField


class RegisterSerializer(serializers.ModelSerializer):
    fullName = serializers.CharField(source="full_name", max_length=150)
    confirmPassword = serializers.CharField(
        write_only=True,
        trim_whitespace=False
    )

    phone = PhoneNumberField(
        region="BD",
        required=False,
        allow_null=True
    )

    agreedToTerms = serializers.BooleanField(
        source="agreed_to_terms"
    )

    class Meta:
        model = User
        fields = (
            "fullName",
            "username",
            "email",
            "phone",
            "password",
            "confirmPassword",
            "role",
            "agreedToTerms",
        )
        extra_kwargs = {
            "password": {
                "write_only": True,
                "trim_whitespace": False,
            },
        }

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError(
                "A user with this username already exists."
            )
        return value

    def validate_email(self, value):
        email = value.lower()

        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError(
                "A user with this email already exists."
            )
        return email

    def validate(self, attrs):
        password = attrs.get("password")
        confirm_password = attrs.pop("confirmPassword")

        if password != confirm_password:
            raise serializers.ValidationError({
                "confirmPassword": "Passwords do not match."
            })

        if attrs.get("agreed_to_terms") is not True:
            raise serializers.ValidationError({
                "agreedToTerms": "You must agree to the terms and conditions."
            })

        return attrs

    def create(self, validated_data):
        return User.objects.create_user(
            email=validated_data["email"],
            username=validated_data["username"],
            full_name=validated_data["full_name"],
            password=validated_data["password"],
            phone=validated_data.get("phone"),
            role=validated_data.get("role", User.Role.CUSTOMER),
            agreed_to_terms=validated_data["agreed_to_terms"],
        )


class UserSerializer(serializers.ModelSerializer):
    fullName = serializers.CharField(source="full_name", read_only=True)
    avatarUrl = serializers.URLField(source="avatar_url", read_only=True)
    communicationPref = serializers.CharField(
        source="communication_pref",
        read_only=True
    )
    referralCode = serializers.CharField(
        source="referral_code",
        read_only=True
    )
    deviceToken = serializers.CharField(
        source="device_token",
        read_only=True
    )
    agreedToTerms = serializers.BooleanField(
        source="agreed_to_terms",
        read_only=True
    )
    isEmailVerified = serializers.BooleanField(
        source="is_email_verified",
        read_only=True
    )

    class Meta:
        model = User
        fields = (
            "id",
            "fullName",
            "username",
            "email",
            "phone",
            "role",
            "status",
            "avatarUrl",
            "address",
            "lat",
            "lng",
            "bio",
            "communicationPref",
            "referralCode",
            "deviceToken",
            "agreedToTerms",
            "isEmailVerified",
        )
