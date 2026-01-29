from django.urls import path, include
from rest_framework_nested import routers

from core.views import (
    ProfileViewSet,
    PostViewSet,
    CommentViewSet
)

router = routers.DefaultRouter()
router.register("profiles", ProfileViewSet)
router.register("posts", PostViewSet)

posts_router = routers.NestedDefaultRouter(
    router,
    "posts",
    lookup="post"
)
posts_router.register("comments", CommentViewSet, basename='post-comments')

urlpatterns = [
    path("", include(router.urls)),
    path("", include(posts_router.urls)),
]
