from django.db import transaction
from django.db.models import Count, Sum
from rest_framework import mixins, permissions, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import *
from .permissions import IsAdminRole, IsApprovedVendor
from .serializers import *

class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all().order_by("name"); serializer_class = CategorySerializer; pagination_class = None
    def get_permissions(self):
        return [permissions.AllowAny()] if self.action in ("list", "retrieve") else [IsAdminRole()]

class ProductViewSet(viewsets.ModelViewSet):
    """Public: list/retrieve (search, category, ordering). Approved vendors: CRUD on OWN products. Admin: manage all."""
    serializer_class = ProductSerializer
    def get_permissions(self):
        return [permissions.AllowAny()] if self.action in ("list", "retrieve") else [(IsApprovedVendor | IsAdminRole)()]
    def get_queryset(self):
        qs, u, p = Product.objects.select_related("vendor", "category", "inventory").order_by("-id"), self.request.user, self.request.query_params
        if self.action in ("list", "retrieve"):
            if p.get("mine") and hasattr(u, "vendor_profile"): qs = qs.filter(vendor=u.vendor_profile)
            elif not (p.get("all") and u.is_staff): qs = qs.filter(is_active=True, vendor__status="approved")
            if p.get("q"): qs = qs.filter(name__icontains=p["q"])
            if p.get("category"): qs = qs.filter(category_id=p["category"])
            return qs
        return qs if u.is_staff else qs.filter(vendor=u.vendor_profile)   # writes: owner only (admin: any)
    def perform_create(self, s):
        v = getattr(self.request.user, "vendor_profile", None)
        if not v: raise serializers.ValidationError("Only vendors can create products.")
        s.save(vendor=v)

class VendorViewSet(viewsets.ModelViewSet):
    """Admin only: view vendors, approve / reject, set commission rate."""
    queryset = Vendor.objects.select_related("user").order_by("-id"); serializer_class = VendorSerializer
    permission_classes = [IsAdminRole]; http_method_names = ["get", "patch", "post", "head", "options"]
    def _set(self, status):
        v = self.get_object(); v.status = status; v.save(update_fields=["status"]); return Response(self.get_serializer(v).data)
    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None): return self._set("approved")
    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None): return self._set("rejected")

class OrderViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        qs = Order.objects.select_related("payment", "customer").prefetch_related("items__product", "items__vendor", "items__commission").order_by("-id")
        return qs if self.request.user.is_staff else qs.filter(customer=self.request.user)
    def get_serializer_class(self): return OrderCreateSerializer if self.action == "create" else OrderSerializer
    def create(self, request, *a, **kw):
        s = OrderCreateSerializer(data=request.data, context={"request": request}); s.is_valid(raise_exception=True)
        return Response(OrderSerializer(s.save()).data, status=201)

class VendorOrderItemViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.UpdateModelMixin, viewsets.GenericViewSet):
    """Vendor sees only own order lines and moves them placed -> confirmed -> shipped -> delivered (or cancelled)."""
    permission_classes = [IsApprovedVendor | IsAdminRole]; serializer_class = OrderItemSerializer; http_method_names = ["get", "patch", "head", "options"]
    def get_queryset(self):
        qs = OrderItem.objects.select_related("product", "vendor", "order__customer", "commission").order_by("-id")
        return qs if self.request.user.is_staff else qs.filter(vendor=self.request.user.vendor_profile)
    def update(self, request, *a, **kw):
        inst = self.get_object(); s = ItemStatusSerializer(inst, data=request.data, partial=True); s.is_valid(raise_exception=True); s.save()
        return Response(OrderItemSerializer(inst).data)

class SettlementViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [permissions.IsAuthenticated]; serializer_class = SettlementSerializer
    def _scope(self, qs, field="vendor"):
        u = self.request.user
        return qs if u.is_staff else qs.filter(**{field: u.vendor_profile}) if hasattr(u, "vendor_profile") else qs.none()
    def get_queryset(self): return self._scope(Settlement.objects.select_related("vendor").order_by("-id"))
    def _pending(self):
        qs = self._scope(Commission.objects.filter(order_item__status="delivered", settlement__isnull=True), "order_item__vendor")
        return qs.values("order_item__vendor", "order_item__vendor__shop_name").annotate(amount=Sum("vendor_payout"), items=Count("id"))
    @action(detail=False)
    def pending(self, request):
        return Response([{"vendor": r["order_item__vendor"], "vendor_name": r["order_item__vendor__shop_name"], "amount": r["amount"], "items": r["items"]} for r in self._pending()])
    @action(detail=False, methods=["post"], permission_classes=[IsAdminRole])
    def run(self, request):
        """Settle every vendor's delivered, unsettled earnings into one payout record each."""
        done = []
        with transaction.atomic():
            for r in self._pending():
                s = Settlement.objects.create(vendor_id=r["order_item__vendor"], amount=r["amount"])
                Commission.objects.filter(order_item__vendor_id=s.vendor_id, order_item__status="delivered", settlement__isnull=True).update(settlement=s)
                done.append(s)
        return Response(SettlementSerializer(done, many=True).data, status=201)
