"""Django admin configuration for users and profiles."""

from django.contrib import admin

# UserAdmin hashes passwords correctly and provides the password-change form.
from django.contrib.auth.admin import UserAdmin

from .models import Profile, User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """UserAdmin with the role field exposed in the list and both forms."""

    list_display = (
        "username",
        "email",
        "role",
        "is_staff",
        "is_active",
    )

    list_filter = ("role", "is_staff", "is_active")

    search_fields = ("username", "email", "first_name", "last_name")

    ordering = ("username",)

    # Append the role section to Django's existing fieldsets.
    fieldsets = UserAdmin.fieldsets + (
        ("StudentHub role", {"fields": ("role",)}),
    )

    # The add form must include the required email field and the role.
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("username", "email", "role", "password1", "password2"),
            },
        ),
    )


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    """Admin page for automatically created profiles."""

    list_display = ("user", "bio")
    search_fields = ("user__username", "user__email")
    list_select_related = ("user",)
