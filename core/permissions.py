from rest_framework import permissions

class OwnerOrReadOnly(permissions.BasePermission):
    message = "Put, Patch, Delete only for object owner."

    def has_permission(self, request, view):
        if request.user and request.user.is_authenticated:
            return True
        return False


class ProfileOwnerOrReadOnly(OwnerOrReadOnly):
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.user == request.user


class PostOwnerOrReadOnly(OwnerOrReadOnly):
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.author.user == request.user
