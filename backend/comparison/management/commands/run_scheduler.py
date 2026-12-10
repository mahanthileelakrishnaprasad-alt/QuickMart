import time
from django.core.management.base import BaseCommand
from comparison.services import refresh_all
class Command(BaseCommand):
    help = "Scheduled data refresh loop. Alternative: cron `*/15 * * * * python manage.py refresh_prices`."
    def add_arguments(self, p): p.add_argument("--interval", type=int, default=900)
    def handle(self, *a, interval=900, **kw):
        while True:
            refresh_all(self.stdout.write); time.sleep(interval)
