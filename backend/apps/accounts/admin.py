from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ["username", "email", "role", "branch", "is_active", "is_staff"]
    fieldsets = DjangoUserAdmin.fieldsets + (
        ("Supermarket role", {"fields": ("role", "branch")}),
    )
