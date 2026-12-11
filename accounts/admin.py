"""
Django admin registration for the accounts app.

RESPONSIBILITY
--------------
The admin is Django's ready-made web interface for browsing and editing the
database. Registering a model here makes it visible at /admin/ without
writing any HTML.
"""

from django.contrib import admin

# UserAdmin is Django's ready-made admin configuration for user accounts. It
# already knows how to hash passwords correctly (a plain ModelAdmin would save
# them as readable text, which would be a serious security bug), and it
# already provides the "change password" form.
from django.contrib.auth.admin import UserAdmin

from .models import Profile, User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """
    Admin configuration for our custom User model.

    We inherit from UserAdmin and change only three things: what the list
    shows, how it can be filtered/searched, and where the extra "role" field
    appears on the edit form.
    """

    # The columns of the user list at /admin/accounts/user/.
    # Without this, the list would show only __str__, which wastes the page.
    list_display = (
        "username",
        "email",
        "role",
        "is_staff",
        "is_active",
    )

    # A sidebar of filters on the right of the list. "role" is the one we care
    # about: it lets you show only students or only instructors.
    list_filter = ("role", "is_staff", "is_active")

    # The search box at the top. Django turns these into case-insensitive
    # "contains" queries. username/email are simple columns; first_name and
    # last_name are inherited from AbstractUser.
    search_fields = ("username", "email", "first_name", "last_name")

    ordering = ("username",)

    # fieldsets controls the EDIT page. UserAdmin.fieldsets groups the
    # inherited fields into sections ("Personal info", "Permissions"...).
    # Adding a tuple appends our own section, so "role" becomes editable
    # without losing any of Django's sections.
    fieldsets = UserAdmin.fieldsets + (
        ("StudentHub role", {"fields": ("role",)}),
    )

    # add_fieldsets controls the "Add user" page. Django's default version
    # shows only username and the two password boxes. We add email (required
    # by our model) and role, otherwise a new user would get an empty e-mail
    # and silently fall back to the default role.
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
    """
    Admin page for the automatically created profiles.

    The Profile itself has no custom save logic: the signal creates it. This
    page exists so the bio can be inspected and edited.
    """

    list_display = ("user", "bio")
    search_fields = ("user__username", "user__email")
    list_select_related = ("user",)
