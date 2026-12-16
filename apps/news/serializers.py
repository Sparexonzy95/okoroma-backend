from rest_framework import serializers
from apps.common.serializers import OptimisticConcurrencyMixin, StrictFieldsMixin
from apps.news.models import MediaVideo, PressStory


class PublicPressStorySerializer(serializers.ModelSerializer):
    class Meta:
        model = PressStory
        fields = (
            "slug",
            "content_type",
            "category",
            "publisher",
            "author",
            "date",
            "date_iso",
            "headline",
            "topic",
            "card_excerpt",
            "summary",
            "editorial_summary",
            "image",
            "logo",
            "source_url",
            "site_author",
            "source_publication",
            "source_author",
            "source_published_at",
            "sources",
        )


class CmsPressStorySerializer(StrictFieldsMixin, OptimisticConcurrencyMixin, serializers.ModelSerializer):
    class Meta:
        model = PressStory
        fields = (
            "id",
            "published",
            "slug",
            "content_type",
            "category",
            "publisher",
            "author",
            "date",
            "date_iso",
            "headline",
            "topic",
            "card_excerpt",
            "summary",
            "editorial_summary",
            "image",
            "logo",
            "source_url",
            "site_author",
            "source_publication",
            "source_author",
            "source_published_at",
            "sources",
            "internal_notes",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")


class PublicMediaVideoSerializer(serializers.ModelSerializer):
    class Meta:
        model = MediaVideo
        fields = (
            "video_id",
            "content_type",
            "category",
            "title",
            "topic",
            "video_url",
            "date",
            "summary",
            "editorial_introduction",
            "verification_note",
            "thumbnail",
        )


class CmsMediaVideoSerializer(StrictFieldsMixin, OptimisticConcurrencyMixin, serializers.ModelSerializer):
    class Meta:
        model = MediaVideo
        fields = (
            "id",
            "published",
            "video_id",
            "content_type",
            "category",
            "title",
            "topic",
            "video_url",
            "date",
            "summary",
            "editorial_introduction",
            "verification_note",
            "thumbnail",
            "internal_notes",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")
