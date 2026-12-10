from .serializers import LoginSerializer, RegisterSerializer, VerifyOTPSerializer, ChangePasswordSerializer, SendOTPSerializer, ResetPasswordSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import authenticate
from django.contrib.auth.models import update_last_login
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from drf_spectacular.types import OpenApiTypes
from rest_framework.response import Response
from rest_framework import generics, status
from .models import CustomUser as User, OTP
from django.core.mail import send_mail
from django.utils import timezone
from django.db import transaction
from django.conf import settings
from datetime import timedelta
import secrets



@extend_schema(tags=["Auth"])
class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            user = serializer.save()
            otp_code = f"{secrets.randbelow(1000000):06d}"
            OTP.objects.create(
                user=user,
                code=otp_code,
                purpose="EMAIL_VERIFICATION",
                expires_at=timezone.now() + timedelta(minutes=5),
            )
            send_mail(
                subject="Email Verification OTP",
                message=(
                    f"Your email verification OTP is {otp_code}. "
                    "It will expire in 5 minutes."
                ),
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[user.email],
                fail_silently=False,
            )

        return Response(
            {
                "message": "Registration successful. An OTP has been sent to your email.",
                "user": serializer.data,
            },
            status=status.HTTP_201_CREATED,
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

        otp_record = (
            OTP.objects.filter(user=user, purpose="EMAIL_VERIFICATION")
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

        now = timezone.now()
        if now >= otp_record.expires_at or now >= otp_record.created_at + timedelta(minutes=5):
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

        user = authenticate(request, email=email, password=password)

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
class ChangePasswordView(generics.UpdateAPIView):
    serializer_class = ChangePasswordSerializer
    permission_classes = [IsAuthenticated]
    
    def get_object(self):
        return self.request.user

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

        otp_code = f"{secrets.randbelow(1000000):06d}"
        OTP.objects.create(
            user=user,
            code=otp_code,
            purpose="PASSWORD_RESET",
            expires_at=timezone.now() + timedelta(minutes=5),
        )
        send_mail(
            subject="Password Reset OTP",
            message=(
                f"Your password reset OTP is {otp_code}. "
                "It will expire in 5 minutes."
            ),
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=[user.email],
            fail_silently=False,
        )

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

        otp_record = (
            OTP.objects.filter(user=user, purpose="PASSWORD_RESET")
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

        now = timezone.now()
        if now >= otp_record.expires_at or now >= otp_record.created_at + timedelta(minutes=5):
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

        with transaction.atomic():
            OTP.objects.filter(
                user=user,
                purpose="PASSWORD_RESET",
                is_used=False,
            ).update(is_used=True)
            user.set_password(new_password)
            user.save(update_fields=["password"])

        return Response(
            {"message": "Password reset successful. You can now log in with your new password."},
            status=status.HTTP_200_OK,
        )