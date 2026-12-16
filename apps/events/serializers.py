from rest_framework import serializers
from apps.common.serializers import OptimisticConcurrencyMixin, StrictFieldsMixin
from apps.events.models import Event


class PublicEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = Event
        fields = (
            "slug",
            "title",
            "content_type",
            "topic",
            "start_date",
            "end_date",
            "display_date",
            "location",
            "display_status",
            "status",
            "categories",
            "collaborating_organisation",
            "george_role",
            "summary",
            "purpose",
            "programme",
            "role_description",
            "beyond_event",
            "source_url",
            "cta_label",
            "cta_href",
            "feature_image",
            "index_image",
            "gallery",
        )


class CmsEventSerializer(StrictFieldsMixin, OptimisticConcurrencyMixin, serializers.ModelSerializer):
    class Meta:
        model = Event
        fields = (
            "id",
            "published",
            "slug",
            "title",
            "content_type",
            "topic",
            "start_date",
            "end_date",
            "display_date",
            "location",
            "display_status",
            "status",
            "categories",
            "collaborating_organisation",
            "george_role",
            "summary",
            "purpose",
            "programme",
            "role_description",
            "beyond_event",
            "source_url",
            "cta_label",
            "cta_href",
            "feature_image",
            "index_image",
            "gallery",
            "internal_notes",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")
