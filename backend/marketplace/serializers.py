import uuid
from decimal import Decimal
from django.db import transaction
from django.db.models import F
from rest_framework import serializers
from .models import *

class CategorySerializer(serializers.ModelSerializer):
    class Meta: model = Category; fields = ("id", "name")

class ProductSerializer(serializers.ModelSerializer):
    stock = serializers.IntegerField(min_value=0, required=False, write_only=True)
    vendor_name = serializers.CharField(source="vendor.shop_name", read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)
    class Meta:
        model = Product
        fields = ("id", "vendor", "vendor_name", "category", "category_name", "name", "description", "price", "image_url", "is_active", "stock")
        read_only_fields = ("vendor",)
    def to_representation(self, obj):
        d = super().to_representation(obj); inv = getattr(obj, "inventory", None); d["stock"] = inv.quantity if inv else 0
        return d
    @transaction.atomic
    def create(self, vd):
        stock = vd.pop("stock", 0); p = super().create(vd); Inventory.objects.create(product=p, quantity=stock); return p
    @transaction.atomic
    def update(self, inst, vd):
        stock = vd.pop("stock", None); p = super().update(inst, vd)
        if stock is not None: Inventory.objects.update_or_create(product=p, defaults={"quantity": stock})
        return p

class VendorSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    email = serializers.CharField(source="user.email", read_only=True)
    class Meta:
        model = Vendor; fields = ("id", "shop_name", "username", "email", "status", "commission_rate", "created_at")
        read_only_fields = ("shop_name", "status", "created_at")

class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    vendor_name = serializers.CharField(source="vendor.shop_name", read_only=True)
    customer = serializers.CharField(source="order.customer.username", read_only=True)
    line_total = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    commission_amount = serializers.DecimalField(source="commission.amount", max_digits=10, decimal_places=2, read_only=True)
    vendor_payout = serializers.DecimalField(source="commission.vendor_payout", max_digits=10, decimal_places=2, read_only=True)
    class Meta:
        model = OrderItem
        fields = ("id", "order", "customer", "product", "product_name", "vendor_name", "quantity", "unit_price", "line_total",
                  "status", "commission_amount", "vendor_payout")

class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    customer = serializers.CharField(source="customer.username", read_only=True)
    payment_status = serializers.CharField(source="payment.status", read_only=True)
    payment_method = serializers.CharField(source="payment.method", read_only=True)
    class Meta:
        model = Order; fields = ("id", "customer", "shipping_address", "total", "created_at", "payment_method", "payment_status", "items")

class LineSerializer(serializers.Serializer):
    product = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1, max_value=100)

class OrderCreateSerializer(serializers.Serializer):
    items = LineSerializer(many=True, allow_empty=False)
    shipping_address = serializers.CharField(max_length=300)
    payment_method = serializers.ChoiceField(choices=["card", "cod"], default="card")
    def validate_items(self, items):
        ids = [i["product"] for i in items]
        if len(ids) != len(set(ids)): raise serializers.ValidationError("Duplicate products in cart.")
        return items
    @transaction.atomic
    def create(self, vd):
        order = Order.objects.create(customer=self.context["request"].user, shipping_address=vd["shipping_address"]); total = Decimal("0")
        for line in sorted(vd["items"], key=lambda l: l["product"]):          # stable lock order avoids deadlocks
            try: p = Product.objects.select_related("vendor").get(pk=line["product"], is_active=True, vendor__status="approved")
            except Product.DoesNotExist: raise serializers.ValidationError({"items": f"Product {line['product']} is unavailable."})
            inv = Inventory.objects.select_for_update().get(product=p)         # row lock => no overselling
            if inv.quantity < line["quantity"]: raise serializers.ValidationError({"items": f"Only {inv.quantity} left of {p.name}."})
            inv.quantity -= line["quantity"]; inv.save(update_fields=["quantity"])
            item = OrderItem.objects.create(order=order, product=p, vendor=p.vendor, quantity=line["quantity"], unit_price=p.price)
            fee = (item.line_total * p.vendor.commission_rate / 100).quantize(Decimal("0.01"))
            Commission.objects.create(order_item=item, rate=p.vendor.commission_rate, amount=fee, vendor_payout=item.line_total - fee)
            total += item.line_total
        order.total = total; order.save(update_fields=["total"])
        Payment.objects.create(order=order, amount=total, method=vd["payment_method"], reference=uuid.uuid4().hex[:12],
                               status="paid" if vd["payment_method"] == "card" else "pending")
        return order

FLOW = {"placed": {"confirmed", "cancelled"}, "confirmed": {"shipped", "cancelled"}, "shipped": {"delivered"}, "delivered": set(), "cancelled": set()}

class ItemStatusSerializer(serializers.ModelSerializer):
    class Meta: model = OrderItem; fields = ("status",)
    def validate_status(self, v):
        cur = self.instance.status
        if v != cur and v not in FLOW[cur]: raise serializers.ValidationError(f"Cannot change status from {cur} to {v}.")
        return v
    @transaction.atomic
    def update(self, inst, vd):
        if vd["status"] == "cancelled" and inst.status != "cancelled":      # return stock
            Inventory.objects.filter(product=inst.product).update(quantity=F("quantity") + inst.quantity)
        return super().update(inst, vd)

class SettlementSerializer(serializers.ModelSerializer):
    vendor_name = serializers.CharField(source="vendor.shop_name", read_only=True)
    class Meta: model = Settlement; fields = ("id", "vendor", "vendor_name", "amount", "created_at")
