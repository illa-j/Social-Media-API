from rest_framework import permissions

class IsOwnerOrReadOnly(permissions.BasePermission):
    message = "Put, Patch, Delete only for profile owner."

    def has_permission(self, request, view):
        if request.user and request.user.is_authenticated:
            return True
        return False

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.user == request.user
