from rest_framework import serializers
from apps.common.serializers import OptimisticConcurrencyMixin, StrictFieldsMixin
from apps.enquiries.models import ContactEnquiry, INTEREST_CHOICES

VALID_INTEREST_VALUES = {choice[0] for choice in INTEREST_CHOICES}


class PublicEnquiryCreateSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=120)
    work_email = serializers.EmailField(max_length=160)
    organisation = serializers.CharField(max_length=160)
    job_title = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    country = serializers.CharField(max_length=100)
    interest = serializers.ChoiceField(choices=INTEREST_CHOICES)
    message = serializers.CharField(max_length=4000)
    privacy_acknowledged = serializers.BooleanField()
    honeypot = serializers.CharField(required=False, allow_blank=True, default="")
    website = serializers.CharField(required=False, allow_blank=True, default="")

    def validate_work_email(self, value: str) -> str:
        return value.strip().lower()

    def validate_privacy_acknowledged(self, value: bool) -> bool:
        if not value:
            raise serializers.ValidationError("Privacy acknowledgement is required.")
        return value

    def validate(self, attrs):
        if attrs.get("honeypot") or attrs.get("website"):
            raise serializers.ValidationError("Please submit a valid enquiry.")
        return attrs


class CmsEnquirySerializer(serializers.ModelSerializer):
    reviewed_by_email = serializers.EmailField(source="reviewed_by.email", read_only=True, default=None)

    class Meta:
        model = ContactEnquiry
        fields = (
            "id",
            "full_name",
            "work_email",
            "organisation",
            "job_title",
            "country",
            "interest",
            "message",
            "privacy_acknowledged",
            "source",
            "status",
            "internal_notes",
            "reviewed_by_email",
            "reviewed_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class CmsEnquiryReviewSerializer(StrictFieldsMixin, OptimisticConcurrencyMixin, serializers.ModelSerializer):
    class Meta:
        model = ContactEnquiry
        fields = ("status", "internal_notes")
