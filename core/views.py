from rest_framework.permissions import IsAuthenticated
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
