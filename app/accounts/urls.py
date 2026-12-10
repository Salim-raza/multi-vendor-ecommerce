from django.urls import path
from .views import LoginView, RegisterView, VerifyOTPView, ChangePasswordView, SendOTPView, ResetPasswordView   
from rest_framework_simplejwt.views import TokenRefreshView


urlpatterns = [
    path("register/", RegisterView.as_view(), name="auth-register"),
    path("verify-otp/", VerifyOTPView.as_view(), name="auth-verify-otp"),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("change-password/", ChangePasswordView.as_view(), name="auth-change-password"),
    path("send-otp/", SendOTPView.as_view(), name="auth-send-otp"),
    path("reset-password/", ResetPasswordView.as_view(), name="auth-reset-password"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh")
]
