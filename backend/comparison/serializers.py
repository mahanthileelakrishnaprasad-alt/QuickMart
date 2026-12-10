from rest_framework import serializers
from .models import CatalogProduct, Platform, ProductPrice

class PlatformSerializer(serializers.ModelSerializer):
    class Meta: model = Platform; fields = ("id", "name", "slug")

class PriceSerializer(serializers.ModelSerializer):
    platform = serializers.CharField(source="platform.name")
    discount_percent = serializers.SerializerMethodField()
    class Meta:
        model = ProductPrice
        fields = ("platform", "price", "mrp", "discount_percent", "available", "delivery_minutes", "updated_at")
    def get_discount_percent(self, p): return round((p.mrp - p.price) / p.mrp * 100) if p.mrp and p.mrp > p.price else 0

class CatalogProductSerializer(serializers.ModelSerializer):
    prices = serializers.SerializerMethodField()
    lowest_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    class Meta: model = CatalogProduct; fields = ("id", "name", "image_url", "lowest_price", "prices")
    def get_prices(self, obj):
        ps = sorted(obj.prices.all(), key=lambda p: p.price)
        if self.context.get("in_stock"): ps = [p for p in ps if p.available]
        low = min((p.price for p in ps if p.available), default=None)
        data = PriceSerializer(ps, many=True).data
        for d, p in zip(data, ps): d["is_lowest"] = bool(p.available and p.price == low)   # highlight lowest AVAILABLE price
        return data
