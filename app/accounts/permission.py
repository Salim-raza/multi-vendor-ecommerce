from rest_framework.permissions import BasePermission

  
class IsVendor(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        return user.role == "VENDOR"
    
    
class IsCustomer(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        return user.role == "CUSTOMER"
    
    
class IsVendorORIsCustomer(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        return user.role in ("VENDOR", "CUSTOMER")