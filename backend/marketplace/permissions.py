from rest_framework.permissions import BasePermission

class IsAdminRole(BasePermission):
    def has_permission(self, request, view): return bool(request.user.is_authenticated and request.user.is_staff)

class IsApprovedVendor(BasePermission):
    def has_permission(self, request, view):
        v = getattr(request.user, "vendor_profile", None) if request.user.is_authenticated else None
        return bool(v and v.status == "approved")
