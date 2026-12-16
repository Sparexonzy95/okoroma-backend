from rest_framework import serializers
from apps.common.serializers import OptimisticConcurrencyMixin, StrictFieldsMixin
from apps.journal.models import Article, Category


class CategorySerializer(StrictFieldsMixin, OptimisticConcurrencyMixin, serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "name", "slug", "created_at", "updated_at")
        read_only_fields = ("id", "created_at", "updated_at")


class PublicArticleListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Article
        fields = (
            "slug",
            "title",
            "author",
            "published",
            "published_iso",
            "content_type",
            "category",
            "topic",
            "filter_categories",
            "card_excerpt",
            "reading_time",
            "image",
            "featured",
        )


class PublicArticleDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Article
        fields = (
            "slug",
            "title",
            "author",
            "published",
            "published_iso",
            "content_type",
            "category",
            "topic",
            "filter_categories",
            "card_excerpt",
            "reading_time",
            "summary",
            "source_url",
            "image",
            "magazine",
            "source_note",
            "key_themes",
            "pull_quote",
            "featured",
            "site_author",
            "source_publication",
            "source_author",
            "source_published_at",
            "sources",
        )


class CmsArticleSerializer(StrictFieldsMixin, OptimisticConcurrencyMixin, serializers.ModelSerializer):
    class Meta:
        model = Article
        fields = (
            "id",
            "status",
            "slug",
            "title",
            "author",
            "published",
            "published_iso",
            "content_type",
            "category",
            "topic",
            "filter_categories",
            "card_excerpt",
            "reading_time",
            "summary",
            "source_url",
            "image",
            "magazine",
            "source_note",
            "key_themes",
            "pull_quote",
            "featured",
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
