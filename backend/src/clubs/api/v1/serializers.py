from django.contrib.auth import get_user_model
from drf_spectacular.utils import extend_schema_serializer
from rest_framework import serializers

from clubs.models import BookReview, Club


User = get_user_model()


class OwnerSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username"]


@extend_schema_serializer(component_name="ReviewAuthor")
class ReviewAuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username"]


class BookReviewSerializer(serializers.ModelSerializer):
    user = ReviewAuthorSerializer(read_only=True)
    modified = serializers.DateTimeField(read_only=True, allow_null=True, required=False)

    class Meta:
        model = BookReview
        fields = ["id", "club", "user", "review", "assessment", "read_pages", "created", "modified"]
        read_only_fields = ["created", "modified", "id"]


class ClubSerializer(serializers.ModelSerializer):
    reviews = BookReviewSerializer(many=True, read_only=True)
    owner: serializers.PrimaryKeyRelatedField = serializers.PrimaryKeyRelatedField(read_only=True)
    modified = serializers.DateTimeField(read_only=True, allow_null=True, required=False)

    class Meta:
        model = Club
        fields = [
            "id",
            "book_title",
            "book_authors",
            "publication_year",
            "description",
            "telegram_chat_link",
            "owner",
            "members",
            "reviews",
            "created",
            "modified",
        ]
        read_only_fields = ["owner", "members", "created", "modified", "id"]
