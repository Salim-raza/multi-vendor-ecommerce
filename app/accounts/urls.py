from django.urls import path
from .views import(
    LoginView,
    RegisterView, 
    ResendOTPView,
    VerifyOTPView,
    ChangePasswordView,
    SendOTPView,
    ResetPasswordView, 
    ProfileView,
    CustomTokenRefreshView
)
                   

urlpatterns = [
    path("register/", RegisterView.as_view(), name="auth-register"),
    path("resend-otp/", ResendOTPView.as_view(), name="auth-resend-otp"),
    path("verify-otp/", VerifyOTPView.as_view(), name="auth-verify-otp"),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("change-password/", ChangePasswordView.as_view(), name="auth-change-password"),
    path("send-otp/", SendOTPView.as_view(), name="auth-send-otp"),
    path("reset-password/", ResetPasswordView.as_view(), name="auth-reset-password"),
    path("token/refresh/", CustomTokenRefreshView.as_view(), name="token_refresh"),
    path("profile/", ProfileView.as_view(), name="auth-profile"),
]
