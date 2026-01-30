from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from user.serializers import (
    UserSerializer,
    TokenBlacklistSerializer
)


@extend_schema(
    description="Register a new user.",
    responses={201: UserSerializer}
)
class CreateUserView(generics.CreateAPIView):
    serializer_class = UserSerializer


@extend_schema(
    description="Logout the currently authenticated user by blacklisting the refresh token.",
    responses={205: None}
)
class LogoutView(APIView):
    permission_classes = (IsAuthenticated,)
    serializer_class = TokenBlacklistSerializer

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(status=status.HTTP_205_RESET_CONTENT)


@extend_schema(
    description="Get or update the authenticated user's account details.",
    responses={200: UserSerializer},
    methods=["GET", "PUT", "PATCH"]
)
class ManageUserView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = (IsAuthenticated,)

    def get_object(self):
        return self.request.user
