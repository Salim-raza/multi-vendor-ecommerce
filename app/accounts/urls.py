from django.urls import path
from .views import LoginView, RegisterView, VerifyOTPView, ChangePasswordView


urlpatterns = [
    path("register/", RegisterView.as_view(), name="auth-register"),
    path("verify-otp/", VerifyOTPView.as_view(), name="auth-verify-otp"),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("change-password/", ChangePasswordView.as_view(), name="auth-change-password"),
]
