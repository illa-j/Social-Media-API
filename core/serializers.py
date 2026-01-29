from django.utils import timezone
from rest_framework import serializers

from core.models import (
    Profile,
    Post,
    Comment
)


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
    likes = serializers.SlugRelatedField(
        many=True,
        read_only=True,
        slug_field="username"
    )

    def validate_published_at(self, value):
        if value and value < timezone.now():
            raise serializers.ValidationError("Published time cannot be in the past.")
        return value

    class Meta:
        model = Post
        fields = (
            "id",
            "author",
            "title",
            "content",
            "image",
            "published_at",
            "is_published",
            "likes",
            "created_at"
        )
        read_only_fields = (
            "id",
            "author",
            "likes",
            "created_at",
            "is_published",
        )


class PostListSerializer(PostSerializer):
    likes = serializers.IntegerField(
        read_only=True,
        source="likes_count"
    )


class PostCommentSerializer(serializers.ModelSerializer):
    author = serializers.SlugRelatedField(
        many=False,
        read_only=True,
        slug_field="username"
    )
    post = serializers.SlugRelatedField(
        many=False,
        read_only=True,
        slug_field="title"
    )
    class Meta:
        model = Comment
        fields = (
            "id",
            "author",
            "post",
            "content",
            "created_at"
        )
        read_only_fields = (
            "id",
            "author",
            "post",
            "created_at"
        )
