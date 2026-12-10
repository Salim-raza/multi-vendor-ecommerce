from rest_framework import serializers
from .models import CustomUser as User, OTP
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

        role = attrs.get("role", User.Role.CUSTOMER)
        raw_referral_code = attrs.get("referral_code")
        referral_code = raw_referral_code.strip() if isinstance(raw_referral_code, str) else raw_referral_code

        if role == User.Role.VENDOR:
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

    def create(self, validated_data):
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
            "agreedToTerms",
            "isEmailVerified",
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

    def validate(self, attrs):
        old_password = attrs.get("old_password")
        new_password = attrs.get("new_password")

        if old_password == new_password:
            raise serializers.ValidationError({
                "new_password": "New password must be different from the old password."
            })

        return attrs
    
    def update(self, instance, validated_data):
        instance.set_password(self.validated_data["new_password"])
        instance.save()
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
    