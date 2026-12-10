from django.urls import path
from rest_framework.routers import SimpleRouter
from .views import ComparisonViewSet, PlatformViewSet, RefreshView
r = SimpleRouter(); r.register("comparison/products", ComparisonViewSet, basename="comparison"); r.register("comparison/platforms", PlatformViewSet)
urlpatterns = [path("comparison/refresh/", RefreshView.as_view())] + r.urls
