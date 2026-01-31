from rest_framework.permissions import BasePermission


class IsActiveUser(BasePermission):
    """
    Custom permission to only allow active users to access the API.
    """
    message = "Your account has been deactivated. Please contact your administrator."

    def has_permission(self, request, view):
        # Check if user is authenticated and active
        return bool(
            request.user and
            request.user.is_authenticated and
            request.user.is_active
        )


class IsAdminUser(BasePermission):
    """
    Custom permission to only allow admin users.
    """
    message = "You are not authorized to perform this action."

    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            request.user.is_active and
            request.user.role == 'admin'
        )
