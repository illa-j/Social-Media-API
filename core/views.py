from django.utils import timezone
from core.tasks import publish_post
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from core.models import (
    Profile,
    Post,
    Comment
)
from core.permissions import (
    PostOwnerOrReadOnly,
    ProfileOwnerOrReadOnly,
    CommentOwnerOrReadOnly,
    HasProfile,
    HasProfileOrReadOnly
)
from core.serializers import (
    ProfileSerializer,
    PostSerializer,
    PostListSerializer,
    PostCommentSerializer
)


class ProfileViewSet(ModelViewSet):
    serializer_class = ProfileSerializer
    queryset = Profile.objects.all()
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

    @action(
        methods=["POST"],
        detail=True,
        url_path="follow",
        permission_classes=[HasProfile],
        description="Follow a user by id"
    )
    def follow(self, request, pk=None):
        profile = self.get_object()
        user_profile = request.user.profile

        if profile == user_profile:
            return Response(
                {"error": "You cannot follow yourself."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if user_profile.following.filter(pk=profile.pk).exists():
            return Response(
                {"message": f"You are already following {profile.username}"},
                status=status.HTTP_200_OK
            )

        user_profile.following.add(profile)

        return Response(
            {"message": f"You are now following {profile.username}"},
            status=status.HTTP_200_OK
        )


    @action(
        methods=["POST"],
        detail=True,
        url_path="unfollow",
        permission_classes=[HasProfile],
        description="Unfollow a user by id"
    )
    def unfollow(self, request, pk=None):
        profile = self.get_object()
        user_profile = request.user.profile

        if not user_profile.following.filter(pk=profile.pk).exists():
            return Response(
                {"error": f"You are not following {profile.username}"},
                status=status.HTTP_400_BAD_REQUEST
            )

        user_profile.following.remove(profile)

        return Response(
            {"message": f"You have unfollowed {profile.username}"},
            status=status.HTTP_200_OK
        )

    @action(
        methods=["GET"],
        detail=False,
        url_path="following",
        permission_classes=[HasProfile],
        description="Users that you are following"
    )
    def following(self, request):
        user_profile = request.user.profile
        following_profiles = user_profile.following.all()
        serializer = self.get_serializer(following_profiles, many=True)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    @action(
        methods=["GET"],
        detail=False,
        url_path="followers",
        permission_classes=[HasProfile],
        description="Users that follow you"
    )
    def followers(self, request):
        user_profile = request.user.profile
        followers_profiles = user_profile.followers.all()
        serializer = self.get_serializer(followers_profiles, many=True)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )


class PostViewSet(ModelViewSet):
    serializer_class = PostSerializer
    queryset = Post.objects.filter(is_published=True)
    permission_classes = (HasProfileOrReadOnly, PostOwnerOrReadOnly)

    def perform_create(self, serializer):
        published_at = serializer.validated_data.get("published_at")
        if not published_at:
            published_at = timezone.now()

        instance = serializer.save(
            author=self.request.user.profile,
            published_at=published_at,
            is_published=False
        )

        if published_at > timezone.now():
            publish_post.apply_async(
                (instance.id,),
                eta=published_at
            )
        else:
            publish_post.delay(instance.id)

    def get_serializer_class(self):
        if self.action == "list":
            return PostListSerializer
        elif self.action == "comments":
            if self.request.method == "POST":
                return PostCommentSerializer
        return PostSerializer

    def get_queryset(self):
        title = self.request.query_params.get("title")

        queryset = self.queryset

        if title:
            queryset = queryset.filter(title__icontains=title)

        return queryset

    @action(
        methods=["GET"],
        detail=False,
        url_path="my",
        permission_classes=[HasProfile],
        description="Posts created by the user"
    )
    def me(self, request):
        posts = self.queryset.filter(author=request.user.profile)
        serializer = self.get_serializer(posts, many=True)
        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    @action(
        methods=["GET"],
        detail=False,
        url_path="followers",
        permission_classes=[HasProfile],
        description="Posts from users you are following"
    )
    def followers(self, request):
        followers = request.user.profile.followers.all()
        posts = self.queryset.filter(author__in=followers)
        serializer = self.get_serializer(posts, many=True)
        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    @action(
        methods=["POST"],
        detail=True,
        url_path="like",
        permission_classes=[HasProfile],
        description="Like a post by id"
    )
    def like(self, request):
        post = self.get_object()
        profile = request.user.profile
        if post.likes.filter(pk=profile.pk).exists():
            return Response(
                {"error": f"You have already liked this post"},
                status=status.HTTP_200_OK
            )
        post.likes.add(request.user.profile)
        return Response(
            {
                "message": f"You have liked this post"
            },
            status=status.HTTP_200_OK
        )

    @action(
        methods=["POST"],
        detail=True,
        url_path="unlike",
        permission_classes=[HasProfile],
        description="Unlike a post by id"
    )
    def unlike(self, request):
        post = self.get_object()
        profile = request.user.profile

        if not post.likes.filter(pk=profile.pk).exists():
            return Response(
                {"error": f"You haven't liked this post"},
                status=status.HTTP_400_BAD_REQUEST
            )

        post.likes.remove(profile)

        return Response(
            {"message": f"You have unliked this post"},
            status=status.HTTP_200_OK
        )

    @action(
        methods=["GET"],
        detail=False,
        url_path="liked-by-me",
        permission_classes=[HasProfile],
        description="Posts liked by the user"
    )
    def liked_by_me(self, request):
        profile = request.user.profile
        serializer = self.get_serializer(profile.posts_liked, many=True)
        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )


class CommentViewSet(ModelViewSet):
    serializer_class = PostCommentSerializer
    permission_classes = (HasProfileOrReadOnly, CommentOwnerOrReadOnly)

    def get_queryset(self):
        post_pk = self.kwargs.get('post_pk')
        return Comment.objects.filter(post_id=post_pk)

    def perform_create(self, serializer):
        post_pk = self.kwargs.get('post_pk')
        post = get_object_or_404(Post, pk=post_pk)
        serializer.save(post=post, author=self.request.user.profile)
