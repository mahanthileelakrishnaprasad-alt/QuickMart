from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

class Category(models.Model):
    name = models.CharField(max_length=80, unique=True)
    class Meta: verbose_name_plural = "categories"
    def __str__(self): return self.name

class Vendor(models.Model):
    PENDING, APPROVED, REJECTED = "pending", "approved", "rejected"
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="vendor_profile")
    shop_name = models.CharField(max_length=120)
    status = models.CharField(max_length=10, choices=[(PENDING, "Pending"), (APPROVED, "Approved"), (REJECTED, "Rejected")], default=PENDING)
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=10, validators=[MinValueValidator(0), MaxValueValidator(100)])
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.shop_name

class Product(models.Model):
    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE, related_name="products")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0.01)])
    image_url = models.URLField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.name

class Inventory(models.Model):
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name="inventory")
    quantity = models.PositiveIntegerField(default=0)
    class Meta: verbose_name_plural = "inventory"

class Order(models.Model):
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders")
    shipping_address = models.CharField(max_length=300)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

class OrderItem(models.Model):  # one row per vendor line => vendor-wise order splitting
    STATUSES = ["placed", "confirmed", "shipped", "delivered", "cancelled"]
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    vendor = models.ForeignKey(Vendor, on_delete=models.PROTECT, related_name="order_items")
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)  # price snapshot at purchase time
    status = models.CharField(max_length=10, choices=[(s, s.title()) for s in STATUSES], default="placed")
    @property
    def line_total(self): return self.unit_price * self.quantity

class Payment(models.Model):  # mock gateway: card => paid, cod => pending
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="payment")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(max_length=10)
    status = models.CharField(max_length=10)
    reference = models.CharField(max_length=40)
    created_at = models.DateTimeField(auto_now_add=True)

class Settlement(models.Model):  # payout batch to one vendor
    vendor = models.ForeignKey(Vendor, on_delete=models.PROTECT, related_name="settlements")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

class Commission(models.Model):
    order_item = models.OneToOneField(OrderItem, on_delete=models.CASCADE, related_name="commission")
    rate = models.DecimalField(max_digits=5, decimal_places=2)            # snapshot of vendor rate
    amount = models.DecimalField(max_digits=10, decimal_places=2)         # marketplace cut
    vendor_payout = models.DecimalField(max_digits=10, decimal_places=2)  # line_total - amount
    settlement = models.ForeignKey(Settlement, null=True, blank=True, on_delete=models.SET_NULL, related_name="commissions")
