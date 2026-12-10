from django.contrib import admin
from .models import *
class ItemInline(admin.TabularInline):
    model = OrderItem; extra = 0
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "customer", "total", "created_at"); inlines = [ItemInline]
@admin.register(Vendor)
class VendorAdmin(admin.ModelAdmin):
    list_display = ("shop_name", "user", "status", "commission_rate"); list_filter = ("status",)
admin.site.register([Category, Product, Inventory, Payment, Commission, Settlement])
