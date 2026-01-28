from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from core.models import Profile
from core.permissions import IsOwnerOrReadOnly
from core.serializers import ProfileSerializer


class ProfileViewSet(ModelViewSet):
    permission_classes = (IsOwnerOrReadOnly,)
    serializer_class = ProfileSerializer
    queryset = Profile.objects.all()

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
        permission_classes=[IsAuthenticated],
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
        permission_classes=[IsAuthenticated],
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
        permission_classes=[IsAuthenticated],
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
        permission_classes=[IsAuthenticated],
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
