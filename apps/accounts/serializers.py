from rest_framework import serializers


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True, trim_whitespace=False)
    new_password = serializers.CharField(write_only=True, trim_whitespace=False)


class SessionMetadataSerializer(serializers.Serializer):
    idle_timeout_seconds = serializers.IntegerField()
    expires_at = serializers.CharField()
    absolute_expires_at = serializers.CharField()


class UserSummarySerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()
    email = serializers.EmailField()
    role = serializers.CharField()


class AuthEnvelopeSerializer(serializers.Serializer):
    user = UserSummarySerializer()
    session = SessionMetadataSerializer()
