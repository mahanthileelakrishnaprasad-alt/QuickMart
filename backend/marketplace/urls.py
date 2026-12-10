from rest_framework.routers import SimpleRouter
from . import views as v
r = SimpleRouter()
r.register("categories", v.CategoryViewSet, basename="category"); r.register("products", v.ProductViewSet, basename="product")
r.register("vendors", v.VendorViewSet, basename="vendor"); r.register("orders", v.OrderViewSet, basename="order")
r.register("vendor/order-items", v.VendorOrderItemViewSet, basename="order-item"); r.register("settlements", v.SettlementViewSet, basename="settlement")
urlpatterns = r.urls
