from rest_framework.permissions import BasePermission


class IsAdmin(BasePermission):
    """
    Allow access when the user's is_admin flag is set.

        permission_classes = [IsAdmin]
    """

    message = 'Admin access is required.'

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_admin)


class IsVerified(BasePermission):
    """
    Allow access when the user's is_verified flag is set.

        permission_classes = [IsVerified]
    """

    message = 'A verified account is required.'

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_verified)
