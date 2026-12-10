from decimal import Decimal
from django.core.management import call_command
from django.test import LiveServerTestCase, TestCase, override_settings
from rest_framework.test import APIClient
from accounts.models import User
from comparison.models import CatalogProduct
from comparison.services import normalize, refresh_all, size_key
from marketplace.models import Commission, Inventory, OrderItem, Product, Vendor

def client_for(username, password):
    c = APIClient(); r = c.post("/api/auth/login/", {"username": username, "password": password}, format="json")
    c.credentials(HTTP_AUTHORIZATION="Token " + r.json()["token"]); return c

class MarketplaceTests(TestCase):
    def setUp(self): call_command("seed", no_refresh=True, verbosity=0)
    def test_register_vendor_needs_approval_then_can_create(self):
        r = APIClient().post("/api/auth/register/", {"username": "nv", "password": "S3cretPass!9", "role": "vendor", "shop_name": "NV"}, format="json")
        self.assertEqual(r.status_code, 201)
        c = client_for("nv", "S3cretPass!9"); body = {"category": 1, "name": "X", "price": "10", "stock": 5}
        self.assertEqual(c.post("/api/products/", body, format="json").status_code, 403)       # pending
        admin = client_for("admin", "admin12345"); vid = Vendor.objects.get(user__username="nv").id
        self.assertEqual(admin.post(f"/api/vendors/{vid}/approve/").status_code, 200)
        self.assertEqual(c.post("/api/products/", body, format="json").status_code, 201)
    def test_vendor_cannot_touch_other_vendor_product(self):
        other = Product.objects.filter(vendor__user__username="vendor2").first()
        self.assertEqual(client_for("vendor1", "vendor123").delete(f"/api/products/{other.id}/").status_code, 404)
    def test_validation(self):
        c = client_for("vendor1", "vendor123")
        self.assertEqual(c.post("/api/products/", {"category": 1, "name": "Bad", "price": "-5"}, format="json").status_code, 400)
    def test_checkout_split_commission_stock_and_settlement(self):
        a, b = Product.objects.get(name="Toor Dal 1kg"), Product.objects.get(name="USB-C Cable 1m")
        cust = client_for("customer", "customer123")
        r = cust.post("/api/orders/", {"items": [{"product": a.id, "quantity": 2}, {"product": b.id, "quantity": 1}], "shipping_address": "Hyderabad"}, format="json")
        self.assertEqual(r.status_code, 201); self.assertEqual(Decimal(r.json()["total"]), Decimal("569"))
        self.assertEqual(Inventory.objects.get(product=a).quantity, 58)
        self.assertEqual(OrderItem.objects.values("vendor").distinct().count(), 2)
        c = Commission.objects.get(order_item__product=a); self.assertEqual(c.amount, Decimal("32.00")); self.assertEqual(c.vendor_payout, Decimal("288.00"))
        v1 = client_for("vendor1", "vendor123"); item = OrderItem.objects.get(product=a)
        self.assertEqual(v1.patch(f"/api/vendor/order-items/{item.id}/", {"status": "delivered"}, format="json").status_code, 400)  # must follow flow
        for s in ("confirmed", "shipped", "delivered"): v1.patch(f"/api/vendor/order-items/{item.id}/", {"status": s}, format="json")
        admin = client_for("admin", "admin12345"); run = admin.post("/api/settlements/run/")
        self.assertEqual(run.status_code, 201); self.assertEqual(Decimal(run.json()[0]["amount"]), Decimal("288.00"))
        self.assertEqual(admin.post("/api/settlements/run/").json(), [])                          # idempotent
    def test_oversell_rejected_and_cancel_restocks(self):
        p = Product.objects.get(name="Power Bank 10000mAh"); cust = client_for("customer", "customer123")
        r = cust.post("/api/orders/", {"items": [{"product": p.id, "quantity": 999}], "shipping_address": "x"}, format="json")
        self.assertEqual(r.status_code, 400); self.assertEqual(Inventory.objects.get(product=p).quantity, 25)
        cust.post("/api/orders/", {"items": [{"product": p.id, "quantity": 5}], "shipping_address": "x"}, format="json")
        item = OrderItem.objects.get(product=p); client_for("vendor2", "vendor123").patch(f"/api/vendor/order-items/{item.id}/", {"status": "cancelled"}, format="json")
        self.assertEqual(Inventory.objects.get(product=p).quantity, 25)
    def test_customer_cannot_use_vendor_or_admin_endpoints(self):
        c = client_for("customer", "customer123")
        self.assertEqual(c.get("/api/vendors/").status_code, 403); self.assertEqual(c.get("/api/vendor/order-items/").status_code, 403)

class ComparisonTests(LiveServerTestCase):
    def test_matching_helpers(self):
        self.assertEqual(size_key("Fortune Oil 1 Ltr"), size_key("Fortune Oil 1L")); self.assertNotEqual(size_key("Milk 500ml"), size_key("Milk 1L"))
        self.assertEqual(normalize("AMUL MILK 500 ML"), normalize("Amul Milk 500ml"))
    def test_refresh_and_api(self):
        with override_settings(MOCK_BASE_URL=self.live_server_url): summary = refresh_all(lambda *_: None)
        self.assertEqual(set(summary), {"Blinkit", "Zepto", "BigBasket"})
        self.assertEqual(CatalogProduct.objects.count(), 10)                       # 30 raw rows collapse into 10 products (HTML+JSON+pagination)
        d = self.client.get("/api/comparison/products/?q=milk").json()["results"][0]
        self.assertEqual(len(d["prices"]), 3); self.assertEqual(d["lowest_price"], "32.00")
        self.assertEqual([p["platform"] for p in d["prices"] if p["is_lowest"]], ["Zepto"])
        names = [r["name"] for r in self.client.get("/api/comparison/products/?sort=price_desc").json()["results"]]; self.assertEqual(names[0], "Aashirvaad Atta 5kg")
        self.assertEqual(self.client.get("/api/comparison/products/?in_stock=1&q=maggi").json()["results"][0]["prices"][0]["available"], True)
        self.assertEqual(self.client.get("/api/comparison/products/?min_price=100&max_price=150").json()["count"], 2)   # oil 142, rice 115
