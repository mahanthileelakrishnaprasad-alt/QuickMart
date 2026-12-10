from django.core.management.base import BaseCommand
from comparison.services import refresh_all
class Command(BaseCommand):
    help = "Collect prices from all configured platforms (needs the server running when using the mock sources)."
    def handle(self, *a, **kw): refresh_all(self.stdout.write)
