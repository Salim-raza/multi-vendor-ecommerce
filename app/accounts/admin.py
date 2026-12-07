from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import CustomUser as User
from django.contrib import admin



@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = (
        "email",
        "username",
        "full_name",
        "role",
        "status",
        "is_email_verified",
        "is_staff",
        "created_at",
    )
    list_filter = ("role", "status", "is_email_verified", "is_staff", "is_active")
    search_fields = ("email", "username", "full_name", "phone", "referral_code")
    ordering = ("-created_at",)
    readonly_fields = ("id", "created_at", "updated_at", "last_login")

    fieldsets = (
        (None, {"fields": ("id", "email", "username", "password")}),
        (
            "Personal Info",
            {
                "fields": (
                    "full_name",
                    "phone",
                    "avatar_url",
                    "address",
                    "lat",
                    "lng",
                    "bio",
                    "communication_pref",
                    "referral_code",
                    "device_token",
                )
            },
        ),
        (
            "Role & Status",
            {
                "fields": (
                    "role",
                    "status",
                    "agreed_to_terms",
                    "is_email_verified",
                )
            },
        ),
        (
            "Permissions",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        ("Timestamps", {"fields": ("last_login", "created_at", "updated_at")}),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "email",
                    "username",
                    "full_name",
                    "phone",
                    "role",
                    "status",
                    "password1",
                    "password2",
                ),
            },
        ),
    )
