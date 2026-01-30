from django.db.models import Count
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    extend_schema,
    OpenApiParameter,
    OpenApiExample,
    extend_schema_view,
)

from core.tasks import publish_post
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from core.models import Profile, Post, Comment
from core.permissions import (
    PostOwnerOrReadOnly,
    ProfileOwnerOrReadOnly,
    CommentOwnerOrReadOnly,
    HasProfile,
    HasProfileOrReadOnly,
)
from core.serializers import (
    ProfileSerializer,
    PostSerializer,
    PostListSerializer,
    PostCommentSerializer, PostUpdateSerializer,
)


@extend_schema_view(
    list=extend_schema(
        description="Get a list of all profiles with optional filters (username, country).",
        parameters=[
            OpenApiParameter(
                "username", OpenApiTypes.STR, description="Filter profiles by username."
            ),
            OpenApiParameter(
                "country", OpenApiTypes.STR, description="Filter profiles by country."
            ),
        ],
        responses={200: ProfileSerializer(many=True)},
    ),
    retrieve=extend_schema(
        description="Get a specific profile by ID.", responses={200: ProfileSerializer}
    ),
    create=extend_schema(
        description="Create a new profile for the authenticated user.",
        responses={201: ProfileSerializer},
    ),
    update=extend_schema(
        description="Update the authenticated user's profile.",
        responses={200: ProfileSerializer},
    ),
    partial_update=extend_schema(
        description="Partially update the authenticated user's profile.",
        responses={200: ProfileSerializer},
    ),
    destroy=extend_schema(
        description="Delete the authenticated user's profile.", responses={204: None}
    ),
)
class ProfileViewSet(ModelViewSet):
    serializer_class = ProfileSerializer
    queryset = Profile.objects.prefetch_related("following", "followers")
    permission_classes = (IsAuthenticated, ProfileOwnerOrReadOnly)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def get_queryset(self):
        username = self.request.query_params.get("username")
        country = self.request.query_params.get("country")
        queryset = self.queryset
        if username:
            queryset = queryset.filter(username__icontains=username)
        if country:
            queryset = queryset.filter(country=country)
        return queryset

    @extend_schema(
        description="Follow a profile by ID.",
        responses={200: OpenApiTypes.OBJECT},
        examples=[
            OpenApiExample(
                "Follow Response", value={"message": "You are now following username"}
            )
        ],
    )
    @action(
        methods=["POST"],
        detail=True,
        url_path="follow",
        permission_classes=[HasProfile],
    )
    def follow(self, request, pk=None):
        profile = self.get_object()
        user_profile = request.user.profile
        if profile == user_profile:
            return Response(
                {"error": "You cannot follow yourself."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if user_profile.following.filter(pk=profile.pk).exists():
            return Response(
                {"message": f"You are already following {profile.username}"},
                status=status.HTTP_200_OK,
            )
        user_profile.following.add(profile)
        return Response(
            {"message": f"You are now following {profile.username}"},
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        description="Unfollow a profile by ID.",
        responses={200: OpenApiTypes.OBJECT},
        examples=[
            OpenApiExample(
                "Unfollow Response", value={"message": "You have unfollowed username"}
            )
        ],
    )
    @action(
        methods=["POST"],
        detail=True,
        url_path="unfollow",
        permission_classes=[HasProfile],
    )
    def unfollow(self, request, pk=None):
        profile = self.get_object()
        user_profile = request.user.profile
        if not user_profile.following.filter(pk=profile.pk).exists():
            return Response(
                {"error": f"You are not following {profile.username}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user_profile.following.remove(profile)
        return Response(
            {"message": f"You have unfollowed {profile.username}"},
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        description="Get all profiles that the authenticated user follows.",
        responses={200: ProfileSerializer(many=True)},
    )
    @action(
        methods=["GET"],
        detail=False,
        url_path="following",
        permission_classes=[HasProfile],
    )
    def following(self, request, pk=None):
        profiles = request.user.profile.following.prefetch_related(
            "followers",
            "following",
        )
        serializer = self.get_serializer(profiles, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(
        description="Get all profiles that follow the authenticated user profile.",
        responses={200: ProfileSerializer(many=True)},
    )
    @action(
        methods=["GET"],
        detail=False,
        url_path="followers",
        permission_classes=[HasProfile],
    )
    def followers(self, request, pk=None):
        profiles = request.user.profile.followers.prefetch_related(
            "followers",
            "following",
        )
        serializer = self.get_serializer(profiles, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


@extend_schema_view(
    list=extend_schema(
        description="Get a list of all published posts with an optional filter by title.",
        parameters=[
            OpenApiParameter(
                "title", OpenApiTypes.STR, description="Filter by post title."
            )
        ],
        responses={200: PostListSerializer(many=True)},
    ),
    retrieve=extend_schema(
        description="Get a specific post by ID.", responses={200: PostSerializer}
    ),
    create=extend_schema(
        description="Create a new post (initially unpublished).",
        responses={201: PostSerializer},
    ),
    update=extend_schema(
        description="Update a post (only by the author).",
        responses={200: PostSerializer},
    ),
    partial_update=extend_schema(
        description="Partially update a post (only by the author).",
        responses={200: PostSerializer},
    ),
    destroy=extend_schema(
        description="Delete a post (only by the author).", responses={204: None}
    ),
)
class PostViewSet(ModelViewSet):
    serializer_class = PostSerializer
    queryset = Post.objects.select_related("author").filter(is_published=True)
    permission_classes = (HasProfileOrReadOnly, PostOwnerOrReadOnly)

    def perform_create(self, serializer):
        published_at = serializer.validated_data.get("published_at")
        author = self.request.user.profile
        if published_at:
            instance = serializer.save(author=author, is_published=False)
            publish_post.apply_async((instance.id,), eta=published_at)
        else:
            serializer.save(author=author, is_published=True)

    def get_serializer_class(self):
        if self.action == "list":
            return PostListSerializer
        if self.action == "update" or self.action == "partial_update":
            return PostUpdateSerializer
        elif self.action == "comments" and self.request.method == "POST":
            return PostCommentSerializer
        return PostSerializer

    def get_queryset(self):
        queryset = self.queryset
        if self.action == "list":
            queryset = queryset.annotate(likes_count=Count("likes"))
        else:
            queryset = queryset.prefetch_related("likes")
        title = self.request.query_params.get("title")
        if title:
            queryset = queryset.filter(title__icontains=title)
        return queryset

    @extend_schema(
        description="Get posts created by the authenticated user.",
        responses={200: PostSerializer(many=True)},
    )
    @action(
        methods=["GET"], detail=False, url_path="my", permission_classes=[HasProfile]
    )
    def my(self, request, pk=None):
        posts = self.get_queryset().filter(author=request.user.profile)
        serializer = self.get_serializer(posts, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(
        description="Get posts from the profiles that the authenticated user follows.",
        responses={200: PostSerializer(many=True)},
    )
    @action(
        methods=["GET"],
        detail=False,
        url_path="followers",
        permission_classes=[HasProfile],
    )
    def followers(self, request, pk=None):
        following_profiles = request.user.profile.following.all()
        posts = self.get_queryset().filter(author__in=following_profiles)
        serializer = self.get_serializer(posts, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(
        description="Like a post by ID.", responses={200: OpenApiTypes.OBJECT}
    )
    @action(
        methods=["POST"], detail=True, url_path="like", permission_classes=[HasProfile]
    )
    def like(self, request, pk=None):
        post = self.get_object()
        profile = request.user.profile
        if post.likes.filter(pk=profile.pk).exists():
            return Response(
                {"error": "You have already liked this post"}, status=status.HTTP_200_OK
            )
        post.likes.add(profile)
        return Response(
            {"message": "You have liked this post"}, status=status.HTTP_200_OK
        )

    @extend_schema(
        description="Unlike a post by ID.", responses={200: OpenApiTypes.OBJECT}
    )
    @action(
        methods=["POST"],
        detail=True,
        url_path="unlike",
        permission_classes=[HasProfile],
    )
    def unlike(self, request, pk=None):
        post = self.get_object()
        profile = request.user.profile
        if not post.likes.filter(pk=profile.pk).exists():
            return Response(
                {"error": "You haven't liked this post"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        post.likes.remove(profile)
        return Response(
            {"message": "You have unliked this post"}, status=status.HTTP_200_OK
        )

    @extend_schema(
        description="Get posts liked by the authenticated user.",
        responses={200: PostSerializer(many=True)},
    )
    @action(
        methods=["GET"],
        detail=False,
        url_path="liked-by-me",
        permission_classes=[HasProfile],
    )
    def liked_by_me(self, request, pk=None):
        profile = request.user.profile
        posts = profile.posts_liked.select_related(
            "author", "author__user"
        ).prefetch_related("likes", "comments")
        serializer = self.get_serializer(posts, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


@extend_schema_view(
    list=extend_schema(
        description="Get a list of all comments for a post.",
        responses={200: PostCommentSerializer(many=True)},
    ),
    retrieve=extend_schema(
        description="Get a specific comment by ID.",
        responses={200: PostCommentSerializer},
    ),
    create=extend_schema(
        description="Create a new comment on a post.",
        responses={201: PostCommentSerializer},
    ),
    update=extend_schema(
        description="Update a comment (only by the author).",
        responses={200: PostCommentSerializer},
    ),
    partial_update=extend_schema(
        description="Partially update a comment (only by the author).",
        responses={200: PostCommentSerializer},
    ),
    destroy=extend_schema(
        description="Delete a comment (only by the author).", responses={204: None}
    ),
)
class CommentViewSet(ModelViewSet):
    serializer_class = PostCommentSerializer
    permission_classes = (HasProfileOrReadOnly, CommentOwnerOrReadOnly)

    def get_queryset(self):
        post_pk = self.kwargs.get("post_pk")
        return Comment.objects.prefetch_related("post", "author").filter(
            post_id=post_pk
        )

    def perform_create(self, serializer):
        post_pk = self.kwargs.get("post_pk")
        post = get_object_or_404(Post, pk=post_pk)
        serializer.save(post=post, author=self.request.user.profile)
