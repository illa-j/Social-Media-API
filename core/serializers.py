from rest_framework import serializers

from core.models import Profile, Post


class ProfileSerializer(serializers.ModelSerializer):
    following = serializers.SlugRelatedField(
        many=True,
        read_only=True,
        slug_field="username"
    )
    followers = serializers.SlugRelatedField(
        many=True,
        read_only=True,
        slug_field="username"
    )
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
            "updated_at",
            "following",
            "followers"
        )
        read_only_fields = (
            "id",
            "user",
            "created_at",
            "updated_at",
            "following",
            "followers"
        )


class PostSerializer(serializers.ModelSerializer):
    author = serializers.SlugRelatedField(
        many=False,
        read_only=True,
        slug_field="username"
    )
    class Meta:
        model = Post
        fields = (
            "id",
            "author",
            "title",
            "content",
            "image",
            "created_at"
        )
        read_only_fields = ("id", "author", "created_at")
