from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from .models import User

class UserSerializer(serializers.ModelSerializer):
    vendor_status = serializers.SerializerMethodField()
    shop_name = serializers.SerializerMethodField()
    class Meta:
        model = User; fields = ("id", "username", "email", "role", "vendor_status", "shop_name")
    def get_vendor_status(self, u): v = getattr(u, "vendor_profile", None); return v.status if v else None
    def get_shop_name(self, u): v = getattr(u, "vendor_profile", None); return v.shop_name if v else None

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    role = serializers.ChoiceField(choices=["customer", "vendor"], default="customer")
    shop_name = serializers.CharField(required=False, max_length=120, write_only=True)
    class Meta:
        model = User; fields = ("username", "email", "password", "role", "shop_name")
    def validate_password(self, v): validate_password(v); return v
    def validate(self, d):
        if d.get("role") == "vendor" and not d.get("shop_name"):
            raise serializers.ValidationError({"shop_name": "Shop name is required for vendors."})
        return d
    def create(self, d):
        from marketplace.models import Vendor
        shop = d.pop("shop_name", None)
        user = User.objects.create_user(**d)
        if d["role"] == "vendor": Vendor.objects.create(user=user, shop_name=shop)  # status = pending
        return user
