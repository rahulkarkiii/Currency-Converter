from django.contrib import admin

from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "base_currency", "theme", "notify_by_email", "updated_at")
    list_filter = ("theme", "notify_by_email")
    search_fields = ("user__username", "user__email")
