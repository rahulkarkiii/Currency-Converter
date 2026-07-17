from django.core.management.base import BaseCommand

from converter import services
from converter.models import Notification, RateAlert


class Command(BaseCommand):
    help = (
        "Checks every active RateAlert against current live rates and fires "
        "in-app notifications for any that now meet their condition. "
        "Intended to be run on a schedule, e.g. `*/15 * * * * manage.py check_alerts`."
    )

    def handle(self, *args, **options):
        active_alerts = RateAlert.objects.filter(is_active=True).select_related("user")
        checked = 0
        triggered = 0

        for alert in active_alerts:
            rates, _ = services.get_live_rates(base=alert.base_currency, symbols=[alert.target_currency])
            current_rate = rates.get(alert.target_currency)
            checked += 1
            if current_rate is None:
                continue
            if alert.check_and_trigger(current_rate):
                triggered += 1
                Notification.objects.create(
                    user=alert.user,
                    message=(
                        f"{alert.base_currency}/{alert.target_currency} just "
                        f"{'rose above' if alert.condition == 'above' else 'fell below'} "
                        f"{alert.target_rate} (now {current_rate:.4f})"
                    ),
                )

        self.stdout.write(self.style.SUCCESS(f"Checked {checked} alerts, triggered {triggered}."))
