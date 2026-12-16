from django.utils.dateparse import parse_datetime
from rest_framework import serializers

from apps.common.exceptions import ConflictError


class StrictFieldsMixin:
    """Reject unknown fields on write requests to match API contract."""

    def to_internal_value(self, data):
        if isinstance(data, dict):
            unknown = set(data.keys()) - set(self.fields.keys())
            # Allow updatedAt for optimistic concurrency checks
            unknown.discard("updated_at")
            unknown.discard("updatedAt")
            if unknown:
                raise serializers.ValidationError(
                    {field: "Unknown field is not allowed." for field in sorted(unknown)}
                )
        return super().to_internal_value(data)


class OptimisticConcurrencyMixin:
    """Enforce updatedAt optimistic concurrency on PATCH requests."""

    def validate(self, attrs):
        attrs = super().validate(attrs)
        request = self.context.get("request")
        if request and request.method == "PATCH" and self.instance is not None:
            raw_ts = self.initial_data.get("updatedAt") or self.initial_data.get("updated_at")
            if raw_ts is not None:
                parsed = parse_datetime(str(raw_ts))
                if parsed is None:
                    raise serializers.ValidationError({"updatedAt": "Invalid ISO-8601 timestamp."})
                if abs((self.instance.updated_at - parsed).total_seconds()) > 0.001:
                    raise ConflictError()
        return attrs
