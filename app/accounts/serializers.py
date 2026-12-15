from collections.abc import Mapping
from django.db import IntegrityError, transaction
from rest_framework import serializers
from .models import CustomUser as User, Profile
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
    referral_code = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
        max_length=32,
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
            "referral_code",
            "agreedToTerms",
        )
        extra_kwargs = {
            "password": {
                "write_only": True,
                "trim_whitespace": False,
            },
        }

    def to_internal_value(self, data):
        if isinstance(data, Mapping):
            role = data.get("role", User.Role.CUSTOMER)
            if role != User.Role.VENDOR and "referral_code" in data:
                data = data.copy() if hasattr(data, "copy") else dict(data)
                data.pop("referral_code", None)
        return super().to_internal_value(data)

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

    def validate_phone(self, value):
        if value and User.objects.filter(phone=value).exists():
            raise serializers.ValidationError(
                "This phone number is already registered."
            )
        return value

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

        role = attrs.get("role", User.Role.CUSTOMER)

        if role == User.Role.VENDOR:
            raw_referral_code = attrs.get("referral_code")
            referral_code = raw_referral_code.strip() if isinstance(raw_referral_code, str) else raw_referral_code
            if not referral_code:
                raise serializers.ValidationError({
                    "referral_code": "Referral code is required for vendor registration."
                })
            if User.objects.filter(referral_code=referral_code).exists():
                raise serializers.ValidationError({
                    "referral_code": "A user with this referral code already exists."
                })
            attrs["referral_code"] = referral_code
        else:
            attrs["referral_code"] = None

        return attrs

    def _build_unique_conflict_errors(self, validated_data, exc):
        errors = {}

        if User.objects.filter(username=validated_data["username"]).exists():
            errors["username"] = ["A user with this username already exists."]

        if User.objects.filter(email__iexact=validated_data["email"]).exists():
            errors["email"] = ["A user with this email already exists."]

        phone = validated_data.get("phone")
        if phone and User.objects.filter(phone=phone).exists():
            errors["phone"] = ["This phone number is already registered."]

        referral_code = validated_data.get("referral_code")
        if (
            validated_data.get("role", User.Role.CUSTOMER) == User.Role.VENDOR
            and referral_code
            and User.objects.filter(referral_code=referral_code).exists()
        ):
            errors["referral_code"] = ["A user with this referral code already exists."]

        if not errors:
            error_text = str(exc).lower()
            constraint_checks = (
                ("phone", ("users_phone_key", "users.phone", "(phone)="), "This phone number is already registered."),
                ("email", ("users_email_key", "users.email", "(email)="), "A user with this email already exists."),
                ("username", ("users_username_key", "users.username", "(username)="), "A user with this username already exists."),
                ("referral_code", ("users_referral_code_key", "users.referral_code", "(referral_code)="), "A user with this referral code already exists."),
            )
            for field, patterns, message in constraint_checks:
                if any(pattern in error_text for pattern in patterns):
                    errors[field] = [message]
                    break
            else:
                for field, _, message in constraint_checks:
                    if field in error_text:
                        errors[field] = [message]
                        break

        if not errors:
            errors["non_field_errors"] = ["Unable to complete registration with the provided details."]

        return errors

    def create(self, validated_data):
        try:
            with transaction.atomic():
                return User.objects.create_user(
                    email=validated_data["email"],
                    username=validated_data["username"],
                    full_name=validated_data["full_name"],
                    password=validated_data["password"],
                    phone=validated_data.get("phone"),
                    role=validated_data.get("role", User.Role.CUSTOMER),
                    referral_code=validated_data.get("referral_code"),
                    agreed_to_terms=validated_data["agreed_to_terms"],
                )
        except IntegrityError as exc:
            raise serializers.ValidationError(
                self._build_unique_conflict_errors(validated_data, exc)
            ) from exc


class UserSerializer(serializers.ModelSerializer):
    fullName = serializers.CharField(source="full_name", read_only=True)

    class Meta:
        model = User
        fields = (
            "id",
            "fullName",
            "username",
        )


class ProfileUserSerializer(serializers.ModelSerializer):
    fullName = serializers.CharField(source="full_name", read_only=True)

    class Meta:
        model = User
        fields = (
            "fullName",
            "username",
            "email",
            "phone",
            "address",
            "bio",
        )

class VerifyOTPSerializer(serializers.Serializer):
    email = serializers.EmailField()
    otp = serializers.CharField(max_length=6)

    def validate_email(self, value):
        return value.lower()

    def validate_otp(self, value):
        if not value.isdigit() or len(value) != 6:
            raise serializers.ValidationError("OTP code must be a 6-digit number.")
        return value


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    def validate_email(self, value):
        return value.lower()
    
    
class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )
    new_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    def validate_old_password(self, value):
        user = self.instance or self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Old password is incorrect.")
        return value

    def validate(self, attrs):
        old_password = attrs.get("old_password")
        new_password = attrs.get("new_password")

        if not old_password:
            raise serializers.ValidationError({
                "old_password": "This field is required."
            })
        if not new_password:
            raise serializers.ValidationError({
                "new_password": "This field is required."
            })
        if old_password == new_password:
            raise serializers.ValidationError({
                "new_password": "New password must be different from the old password."
            })

        return attrs

    def update(self, instance, validated_data):
        instance.set_password(validated_data["new_password"])
        instance.save(update_fields=["password", "updated_at"])
        return instance
    
    
class SendOTPSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate_email(self, value):
        return value.lower()
    
    
class ResetPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()
    otp = serializers.CharField(max_length=6)
    new_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    def validate_email(self, value):
        return value.lower()

    def validate_otp(self, value):
        if not value.isdigit() or len(value) != 6:
            raise serializers.ValidationError("OTP code must be a 6-digit number.")
        return value


class ProfileSerializer(serializers.ModelSerializer):
    user = ProfileUserSerializer(read_only=True)
    fullName = serializers.CharField(
        source="user.full_name",
        max_length=150,
        write_only=True,
    )
    phone = PhoneNumberField(
        source="user.phone",
        region="BD",
        required=False,
        allow_null=True,
        write_only=True,
    )
    address = serializers.CharField(
        source="user.address",
        max_length=500,
        required=False,
        allow_blank=True,
        write_only=True,
    )
    bio = serializers.CharField(
        source="user.bio",
        required=False,
        allow_blank=True,
        write_only=True,
    )

    class Meta:
        model = Profile
        fields = (
            "id",
            "user",
            "avatar",
            "fullName",
            "phone",
            "address",
            "bio",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def validate_avatar(self, value):
        if value and value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError("Avatar image size must not exceed 5 MB.")
        return value

    def validate_phone(self, value):
        if value and User.objects.filter(phone=value).exclude(pk=self.instance.user_id).exists():
            raise serializers.ValidationError("A user with this phone number already exists.")
        return value

    def update(self, instance, validated_data):
        user_data = validated_data.pop("user", {})
        with transaction.atomic():
            if user_data:
                user = instance.user
                for attr, value in user_data.items():
                    setattr(user, attr, value)
                user.save(update_fields=[*user_data.keys(), "updated_at"])
            return super().update(instance, validated_data)
    