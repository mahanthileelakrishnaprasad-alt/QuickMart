import threading
from decimal import Decimal, InvalidOperation
from django.db.models import Exists, F, Min, OuterRef, Q
from rest_framework import permissions, serializers, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import CatalogProduct, Platform, ProductPrice
from .serializers import CatalogProductSerializer, PlatformSerializer
from .services import refresh_all

SORTS = {"price_asc": F("lowest_price").asc(nulls_last=True), "price_desc": F("lowest_price").desc(nulls_last=True), "name": F("name").asc()}

class ComparisonViewSet(viewsets.ReadOnlyModelViewSet):
    """GET /api/comparison/products/?q=&sort=price_asc|price_desc|name&in_stock=1&platform=zepto&min_price=&max_price="""
    permission_classes = [permissions.AllowAny]
    serializer_class = CatalogProductSerializer
    def get_serializer_context(self):
        return {**super().get_serializer_context(), "in_stock": self.request.query_params.get("in_stock") in ("1", "true")}
    def get_queryset(self):
        p = self.request.query_params
        qs = CatalogProduct.objects.prefetch_related("prices__platform").annotate(lowest_price=Min("prices__price", filter=Q(prices__available=True)))
        if p.get("q"): qs = qs.filter(name__icontains=p["q"])
        if p.get("platform"):
            qs = qs.filter(Exists(ProductPrice.objects.filter(product=OuterRef("pk"), platform__slug=p["platform"])))
        if p.get("in_stock") in ("1", "true"): qs = qs.filter(lowest_price__isnull=False)
        try:
            if p.get("min_price"): qs = qs.filter(lowest_price__gte=Decimal(p["min_price"]))
            if p.get("max_price"): qs = qs.filter(lowest_price__lte=Decimal(p["max_price"]))
        except InvalidOperation:
            raise serializers.ValidationError({"detail": "min_price/max_price must be numbers"})
        return qs.order_by(SORTS.get(p.get("sort"), SORTS["price_asc"]), "id")

class PlatformViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [permissions.AllowAny]
    queryset = Platform.objects.all(); serializer_class = PlatformSerializer

class RefreshView(APIView):
    """Admin only. Runs the scrape/API collection in a background thread so the request returns immediately."""
    permission_classes = [permissions.IsAdminUser]
    def post(self, request):
        threading.Thread(target=refresh_all, daemon=True).start()
        return Response({"detail": "refresh started"}, status=202)
