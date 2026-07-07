"""
Custom permission classes for role-based access control.
"""

from rest_framework.permissions import BasePermission


class IsAdmin(BasePermission):
    """
    Grants access only to users with the 'admin' role.
    """
    message = "Admin access required."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_admin
        )


class IsCustomer(BasePermission):
    """
    Grants access only to users with the 'customer' role.
    """
    message = "Customer access required."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_customer
        )


class IsAdminOrOwner(BasePermission):
    """
    Grants access to admins, or to the resource owner (checked at object level).
    """
    message = "You do not have permission to access this resource."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        if request.user.is_admin:
            return True
        # obj should have a 'customer' attribute
        return hasattr(obj, "customer") and obj.customer == request.user
