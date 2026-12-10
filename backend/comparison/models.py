from django.db import models

class Platform(models.Model):
    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(unique=True)
    def __str__(self): return self.name

class CatalogProduct(models.Model):
    """One real-world product (e.g. Amul Milk 500ml) shared by all platforms."""
    name = models.CharField(max_length=200)
    normalized_name = models.CharField(max_length=200, db_index=True)   # without size, lowercase
    size_key = models.CharField(max_length=30, blank=True, db_index=True)  # e.g. "ml:500" - guards 500ml != 1L
    image_url = models.URLField(blank=True)
    def __str__(self): return self.name

class ProductPrice(models.Model):
    product = models.ForeignKey(CatalogProduct, on_delete=models.CASCADE, related_name="prices")
    platform = models.ForeignKey(Platform, on_delete=models.CASCADE, related_name="prices")
    price = models.DecimalField(max_digits=10, decimal_places=2)
    mrp = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    available = models.BooleanField(default=True)
    delivery_minutes = models.PositiveIntegerField(null=True, blank=True)  # delivery time is part of the "price"
    updated_at = models.DateTimeField(auto_now=True)
    class Meta: unique_together = ("product", "platform")
