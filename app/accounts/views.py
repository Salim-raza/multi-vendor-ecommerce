from .serializers import (
    LoginSerializer,
    RegisterSerializer,
    VerifyOTPSerializer,
    ChangePasswordSerializer,
    SendOTPSerializer,
    ResetPasswordSerializer,
    ProfileSerializer,
)
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.views import TokenRefreshView
from django.contrib.auth.models import update_last_login
from django.contrib.auth.signals import user_logged_in
from drf_spectacular.utils import extend_schema
from drf_spectacular.types import OpenApiTypes
from rest_framework.response import Response
from rest_framework import generics, status
from .models import CustomUser as User, OTP, Profile
from django.shortcuts import get_object_or_404
from django.core.mail import send_mail
from django.utils import timezone
from django.db import transaction
from django.conf import settings
from datetime import timedelta
import math
import secrets

RESEND_OTP_COOLDOWN_SECONDS = 60



def _send_otp(user, purpose, subject, action_text):
    otp_code = f"{secrets.randbelow(1000000):06d}"
    with transaction.atomic():
        OTP.objects.create(
            user=user,
            code=otp_code,
            purpose=purpose,
            expires_at=timezone.now() + timedelta(minutes=5),
        )
        send_mail(
            subject=subject,
            message=(
                f"Your {action_text} OTP is {otp_code}. "
                "It will expire in 5 minutes."
            ),
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=[user.email],
            fail_silently=False,
        )


def _validate_otp(user, purpose, otp_code):
    otp_record = (
        OTP.objects.filter(user=user, purpose=purpose)
        .order_by("-created_at")
        .first()
    )
    if otp_record is None:
        return Response(
            {"error": "No OTP found for this email."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if otp_record.is_used:
        return Response(
            {"error": "This OTP has already been used."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if timezone.now() >= otp_record.expires_at:
        return Response(
            {"error": "OTP has expired."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if otp_record.code != otp_code:
        otp_record.attempts += 1
        otp_record.save(update_fields=["attempts"])
        return Response(
            {"error": "Invalid OTP."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    return None


@extend_schema(tags=["Auth"])
class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            user = serializer.save()
            _send_otp(user, "EMAIL_VERIFICATION", "Email Verification OTP", "email verification")

        return Response(
            {
                "message": "Registration successful. An OTP has been sent to your email.",
                "user": serializer.data,
            },
            status=status.HTTP_201_CREATED,
        )


@extend_schema(
    tags=["Auth"],
    responses={
        200: OpenApiTypes.OBJECT,
        400: OpenApiTypes.OBJECT,
        429: OpenApiTypes.OBJECT,
    },
)
class ResendOTPView(generics.GenericAPIView):
    serializer_class = SendOTPSerializer
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]
        user = User.objects.filter(email__iexact=email).first()

        if user is None:
            return Response(
                {"error": "No user found with this email."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if user.is_email_verified:
            return Response(
                {"error": "Email is already verified."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        latest_otp = (
            OTP.objects.filter(user=user, purpose="EMAIL_VERIFICATION")
            .order_by("-created_at")
            .first()
        )
        if latest_otp is not None:
            elapsed = (timezone.now() - latest_otp.created_at).total_seconds()
            if elapsed < RESEND_OTP_COOLDOWN_SECONDS:
                remaining_seconds = max(1, math.ceil(RESEND_OTP_COOLDOWN_SECONDS - elapsed))
                return Response(
                    {"error": f"Please wait {remaining_seconds} seconds before requesting another OTP."},
                    status=status.HTTP_429_TOO_MANY_REQUESTS,
                )

        with transaction.atomic():
            OTP.objects.filter(
                user=user,
                purpose="EMAIL_VERIFICATION",
                is_used=False,
            ).update(is_used=True)
            _send_otp(user, "EMAIL_VERIFICATION", "Email Verification OTP", "email verification")

        return Response(
            {"message": "A new OTP has been sent to your email."},
            status=status.HTTP_200_OK,
        )


@extend_schema(tags=["Auth"], responses={200: OpenApiTypes.OBJECT, 400: OpenApiTypes.OBJECT})
class VerifyOTPView(generics.GenericAPIView):
    serializer_class = VerifyOTPSerializer
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]
        otp_code = serializer.validated_data["otp"]

        user = User.objects.filter(email__iexact=email).first()
        if user is None:
            return Response(
                {"error": "Invalid email or OTP."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if user.is_email_verified:
            return Response(
                {"error": "Email is already verified."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        error_response = _validate_otp(user, "EMAIL_VERIFICATION", otp_code)
        if error_response is not None:
            return error_response

        with transaction.atomic():
            OTP.objects.filter(
                user=user,
                purpose="EMAIL_VERIFICATION",
                is_used=False,
            ).update(is_used=True)
            user.is_email_verified = True
            user.is_active = True
            user.status = User.Status.ACTIVE
            user.save(update_fields=["is_email_verified", "is_active", "status", "updated_at"])

        return Response(
            {"message": "Email verified successfully. Your account is now active."},
            status=status.HTTP_200_OK,
        )


@extend_schema(
    tags=["Auth"],
    responses={
        200: OpenApiTypes.OBJECT,
        401: OpenApiTypes.OBJECT,
        403: OpenApiTypes.OBJECT,
    },
)
class LoginView(generics.GenericAPIView):
    serializer_class = LoginSerializer
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]
        password = serializer.validated_data["password"]

        user = User.objects.filter(email__iexact=email).first()
        if user is None or not user.check_password(password):
            return Response(
                {"error": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not user.is_email_verified:
            return Response(
                {"error": "Email is not verified. Please verify your email before logging in."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if not user.is_active or user.status != User.Status.ACTIVE:
            return Response(
                {"error": "Your account is not active."},
                status=status.HTTP_403_FORBIDDEN,
            )

        refresh = RefreshToken.for_user(user)
        update_last_login(None, user)
        user_logged_in.send(sender=user.__class__, request=request, user=user)

        return Response(
            {
                "message": "Login successful.",
                "tokens": {
                    "refresh": str(refresh),
                    "access": str(refresh.access_token),
                },
                "user": {
                    "id": str(user.id),
                    "fullName": user.full_name,
                    "username": user.username,
                    "email": user.email,
                    "role": user.role,
                    "status": user.status,
                    "isEmailVerified": user.is_email_verified,
                },
            },
            status=status.HTTP_200_OK,
        )
        
@extend_schema(tags=["Auth"])
class CustomTokenRefreshView(TokenRefreshView):
    pass

@extend_schema(tags=["Auth"])
class ChangePasswordView(generics.GenericAPIView):
    serializer_class = ChangePasswordSerializer
    permission_classes = [IsAuthenticated]
    
    def get_object(self):
        return self.request.user
    
    def patch(self, request, *args, **kwargs):
            serializer = self.get_serializer(self.get_object(), data=request.data, context={"request": request})
            serializer.is_valid(raise_exception=True)
            serializer.save()

            return Response(
                {"message": "Password changed successfully"},
                status=status.HTTP_200_OK
            )

@extend_schema(tags=["Auth"])
class SendOTPView(generics.GenericAPIView):
    serializer_class = SendOTPSerializer
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]
        user = User.objects.filter(email__iexact=email).first()

        if user is None:
            return Response(
                {"error": "No user found with this email."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        _send_otp(user, "PASSWORD_RESET", "Password Reset OTP", "password reset")

        return Response(
            {"message": "An OTP has been sent to your email."},
            status=status.HTTP_200_OK,
        )
        
        
@extend_schema(tags=["Auth"])
class ResetPasswordView(generics.GenericAPIView):
    serializer_class = ResetPasswordSerializer
    permission_classes = [AllowAny]
    
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]
        otp_code = serializer.validated_data["otp"]
        new_password = serializer.validated_data["new_password"]

        user = User.objects.filter(email__iexact=email).first()
        if user is None:
            return Response(
                {"error": "Invalid email or OTP."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        error_response = _validate_otp(user, "PASSWORD_RESET", otp_code)
        if error_response is not None:
            return error_response

        with transaction.atomic():
            OTP.objects.filter(
                user=user,
                purpose="PASSWORD_RESET",
                is_used=False,
            ).update(is_used=True)
            user.set_password(new_password)
            user.save(update_fields=["password", "updated_at"])

        return Response(
            {"message": "Password reset successful. You can now log in with your new password."},
            status=status.HTTP_200_OK,
        )


@extend_schema(tags=["Profile"])
class ProfileView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ProfileSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    http_method_names = ["get", "patch", "delete", "options", "head"]

    def get_object(self):
        return get_object_or_404(Profile.objects.select_related("user"), user=self.request.user)
    
    def patch(self, request, *args, **kwargs):
        kwargs["partial"] = True
        return self.partial_update(request, *args, **kwargs)

    def perform_update(self, serializer):
        old_avatar = serializer.instance.avatar
        old_avatar_name = old_avatar.name if old_avatar else None
        storage = old_avatar.storage if old_avatar else None
        instance = serializer.save()
        if (
            "avatar" in serializer.validated_data
            and old_avatar_name
            and old_avatar_name != (instance.avatar.name if instance.avatar else None)
        ):
            storage.delete(old_avatar_name)

    def perform_destroy(self, instance):
        avatar = instance.avatar
        avatar_name = avatar.name if avatar else None
        storage = avatar.storage if avatar else None
        instance.delete()
        if avatar_name:
            storage.delete(avatar_name)