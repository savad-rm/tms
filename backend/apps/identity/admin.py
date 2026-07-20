from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import LoginEvent, User


@admin.register(User)
class TmsUserAdmin(UserAdmin):
    ordering = ("email",)
    list_display = ("email", "display_name", "department", "is_active", "is_staff")
    search_fields = ("email", "display_name")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Profile", {"fields": ("display_name", "department", "job_title")}),
        ("Access", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Security", {"fields": ("must_change_password", "last_login")}),
    )
    add_fieldsets = ((None, {"fields": ("email", "display_name", "password1", "password2", "is_staff")}),)


@admin.register(LoginEvent)
class LoginEventAdmin(admin.ModelAdmin):
    list_display = ("email", "outcome", "ip_address", "occurred_at")
    readonly_fields = [field.name for field in LoginEvent._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
