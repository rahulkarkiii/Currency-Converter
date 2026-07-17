from .models import FavoritePair, Notification


def theme_and_favorites(request):
    theme = request.session.get("theme", "dark")
    favorites = []
    unread_notifications = 0

    user = getattr(request, "user", None)
    if user and user.is_authenticated:
        theme = getattr(user, "profile", None) and user.profile.theme or theme
        favorites = FavoritePair.objects.filter(user=user)
        unread_notifications = Notification.objects.filter(user=user, is_read=False).count()

    return {
        "active_theme": theme,
        "nav_favorites": favorites,
        "unread_notifications": unread_notifications,
    }
