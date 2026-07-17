from django.contrib import admin

from .models import ConversionHistory, FavoritePair, Notification, RateAlert


@admin.register(ConversionHistory)
class ConversionHistoryAdmin(admin.ModelAdmin):
    list_display = ("user", "amount", "from_currency", "to_currency", "result", "rate", "created_at")
    list_filter = ("from_currency", "to_currency")
    search_fields = ("user__username",)
    date_hierarchy = "created_at"


@admin.register(FavoritePair)
class FavoritePairAdmin(admin.ModelAdmin):
    list_display = ("user", "base_currency", "target_currency", "created_at")
    search_fields = ("user__username",)


@admin.register(RateAlert)
class RateAlertAdmin(admin.ModelAdmin):
    list_display = ("user", "base_currency", "target_currency", "condition", "target_rate", "is_active", "triggered_at")
    list_filter = ("is_active", "condition")
    search_fields = ("user__username",)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("user", "message", "is_read", "created_at")
    list_filter = ("is_read",)
