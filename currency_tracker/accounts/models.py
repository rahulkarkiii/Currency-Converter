from django.conf import settings
from django.db import models


class Profile(models.Model):
    """Extra per-user preferences that don't belong on the auth User model."""

    THEME_CHOICES = [
        ("dark", "Dark"),
        ("light", "Light"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    base_currency = models.CharField(max_length=3, default="USD")
    theme = models.CharField(max_length=5, choices=THEME_CHOICES, default="dark")
    notify_by_email = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile<{self.user.username}>"
