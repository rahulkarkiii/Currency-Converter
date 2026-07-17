from django.conf import settings
from django.db import models
from django.urls import reverse


class ConversionHistory(models.Model):
    """A single conversion a user (or anonymous guest) performed."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="conversions",
        null=True,
        blank=True,
    )
    from_currency = models.CharField(max_length=3)
    to_currency = models.CharField(max_length=3)
    amount = models.DecimalField(max_digits=20, decimal_places=6)
    rate = models.DecimalField(max_digits=20, decimal_places=8)
    result = models.DecimalField(max_digits=20, decimal_places=6)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "Conversion history"

    def __str__(self):
        return f"{self.amount} {self.from_currency} -> {self.result} {self.to_currency}"


class FavoritePair(models.Model):
    """A currency pair a user has starred for quick access on the dashboard."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favorites")
    base_currency = models.CharField(max_length=3)
    target_currency = models.CharField(max_length=3)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "base_currency", "target_currency")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.base_currency}/{self.target_currency}"


class RateAlert(models.Model):
    """Notify the user (in-app, optionally by email) when a pair crosses a target rate."""

    CONDITION_CHOICES = [
        ("above", "Rises above"),
        ("below", "Falls below"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="alerts")
    base_currency = models.CharField(max_length=3)
    target_currency = models.CharField(max_length=3)
    condition = models.CharField(max_length=5, choices=CONDITION_CHOICES, default="above")
    target_rate = models.DecimalField(max_digits=20, decimal_places=8)
    is_active = models.BooleanField(default=True)
    triggered_at = models.DateTimeField(null=True, blank=True)
    last_checked_rate = models.DecimalField(max_digits=20, decimal_places=8, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Alert: {self.base_currency}/{self.target_currency} {self.condition} {self.target_rate}"

    def get_absolute_url(self):
        return reverse("converter:alerts")

    def check_and_trigger(self, current_rate):
        """Return True (and flip state) if this alert's condition is now met."""
        from django.utils import timezone

        self.last_checked_rate = current_rate
        met = (
            (self.condition == "above" and current_rate >= self.target_rate)
            or (self.condition == "below" and current_rate <= self.target_rate)
        )
        if met and self.is_active:
            self.is_active = False
            self.triggered_at = timezone.now()
            self.save(update_fields=["is_active", "triggered_at", "last_checked_rate"])
            return True
        self.save(update_fields=["last_checked_rate"])
        return False


class Notification(models.Model):
    """In-app notification feed, primarily populated by triggered RateAlerts."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    message = models.CharField(max_length=255)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.message
