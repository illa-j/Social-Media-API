from rest_framework import serializers

from core.models import Profile


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profile
        fields = (
            "id",
            "user",
            "username",
            "picture",
            "first_name",
            "last_name",
            "bio",
            "birth_date",
            "gender",
            "country",
            "phone_number",
            "created_at",
            "updated_at"
        )
        read_only_fields = (
            "id",
            "user",
            "created_at",
            "updated_at"
        )
