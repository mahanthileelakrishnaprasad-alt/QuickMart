from django.core.management.base import BaseCommand
from accounts.models import User
from comparison.providers import ProviderError
from comparison.services import refresh_all
from marketplace.models import Category, Inventory, Product, Vendor

class Command(BaseCommand):
    help = "Demo data: admin, 2 approved vendors + 1 pending, customer, categories, 8 products, comparison prices."
    def add_arguments(self, p): p.add_argument("--no-refresh", action="store_true")
    def handle(self, *a, no_refresh=False, **kw):
        if not User.objects.filter(username="admin").exists(): User.objects.create_superuser("admin", "admin@example.com", "admin12345")
        if not User.objects.filter(username="customer").exists(): User.objects.create_user("customer", "c@example.com", "customer123")
        cats = {n: Category.objects.get_or_create(name=n)[0] for n in ("Grocery", "Electronics", "Home")}
        spec = {"vendor1": ("Fresh Mart", "approved", [("Basmati Rice 5kg", "Grocery", 520, 40), ("Toor Dal 1kg", "Grocery", 160, 60), ("LED Bulb 9W", "Home", 99, 100), ("Steel Bottle 1L", "Home", 349, 30)]),
                "vendor2": ("Gadget Hub", "approved", [("USB-C Cable 1m", "Electronics", 249, 80), ("Bluetooth Speaker", "Electronics", 1299, 15), ("Power Bank 10000mAh", "Electronics", 999, 25), ("Wired Earphones", "Electronics", 199, 50)]),
                "vendor3": ("New Seller (pending)", "pending", [])}
        for uname, (shop, status, prods) in spec.items():
            u, created = User.objects.get_or_create(username=uname, defaults={"role": "vendor", "email": f"{uname}@example.com"})
            if created: u.set_password("vendor123"); u.save()
            v, _ = Vendor.objects.get_or_create(user=u, defaults={"shop_name": shop, "status": status})
            for n, c, price, stock in prods:
                p, new = Product.objects.get_or_create(vendor=v, name=n, defaults={"category": cats[c], "price": price, "description": f"{n} by {shop}.",
                    "image_url": "https://placehold.co/300x200/png?text=" + n.replace(" ", "+")})
                if new: Inventory.objects.create(product=p, quantity=stock)
        self.stdout.write("Seeded: admin/admin12345  vendor1/vendor123  vendor2/vendor123  vendor3/vendor123 (pending)  customer/customer123")
        if no_refresh: return
        try: refresh_all(self.stdout.write)
        except (ProviderError, Exception) as e: self.stdout.write(f"Price refresh skipped ({e}). Start the server, then run: python manage.py refresh_prices")
