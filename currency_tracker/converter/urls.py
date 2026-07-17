from django.urls import path

from . import views

app_name = "converter"

urlpatterns = [
    path("", views.home_view, name="home"),
    path("history/", views.history_view, name="history"),
    path("favorites/", views.favorites_view, name="favorites"),
    path("favorites/<int:pk>/remove/", views.remove_favorite, name="remove_favorite"),
    path("alerts/", views.alerts_view, name="alerts"),
    path("alerts/<int:pk>/remove/", views.remove_alert, name="remove_alert"),
    path("notifications/mark-read/", views.mark_notifications_read, name="mark_notifications_read"),
    path("currency/<str:code>/", views.currency_detail_view, name="currency_detail"),
    path("theme/set/", views.set_theme, name="set_theme"),
    # JSON API
    path("api/convert/", views.api_convert, name="api_convert"),
    path("api/rates/", views.api_live_rates, name="api_live_rates"),
    path("api/timeseries/", views.api_timeseries, name="api_timeseries"),
    path("api/search-currencies/", views.api_search_currencies, name="api_search_currencies"),
]
