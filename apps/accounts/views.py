from datetime import datetime, timezone as dt_timezone
from django.conf import settings
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.middleware.csrf import get_token
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema, inline_serializer
from drf_spectacular.types import OpenApiTypes
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import LoginAuditLog
from apps.accounts.serializers import (
    AuthEnvelopeSerializer,
    ChangePasswordSerializer,
    LoginSerializer,
    SessionMetadataSerializer,
)
from apps.accounts.throttling import (
    check_login_lock,
    clear_failed_logins,
    normalize_email,
    record_audit,
    record_failed_login,
)
from apps.common.views import get_client_ip


def _iso_utc(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=dt_timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _session_payload(request) -> dict:
    now_ts = timezone.now().timestamp()
    idle_limit = getattr(settings, "IDLE_SESSION_TIMEOUT_SECONDS", 30 * 60)
    abs_limit = getattr(settings, "ABSOLUTE_SESSION_TIMEOUT_SECONDS", 8 * 60 * 60)
    started_at = float(request.session.get("session_started_at", now_ts))
    last_activity_at = float(request.session.get("last_activity_at", now_ts))
    return {
        "idle_timeout_seconds": idle_limit,
        "expires_at": _iso_utc(last_activity_at + idle_limit),
        "absolute_expires_at": _iso_utc(started_at + abs_limit),
    }


def _auth_envelope(request, user) -> dict:
    return {
        "user": {
            "id": str(user.id),
            "name": user.name,
            "email": user.email,
            "role": user.role,
        },
        "session": _session_payload(request),
    }


def _no_store(response: Response) -> Response:
    response["Cache-Control"] = "no-store"
    return response


class CsrfBootstrapView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        tags=["Authentication"],
        summary="Bootstrap CSRF cookie",
        responses={200: inline_serializer("CsrfResponse", fields={"csrfToken": serializers.CharField()})},
    )
    def get(self, request):
        token = get_token(request)
        return _no_store(Response({"csrf_token": token}))


InvalidCredentialsEnvelope = inline_serializer(
    "InvalidCredentialsEnvelope",
    fields={
        "error": inline_serializer(
            "InvalidCredentialsError",
            fields={
                "code": serializers.CharField(default="INVALID_CREDENTIALS"),
                "message": serializers.CharField(default="Email or password is incorrect."),
                "remainingAttempts": serializers.IntegerField(default=3),
            },
        )
    },
)

LoginLockedEnvelope = inline_serializer(
    "LoginLockedEnvelope",
    fields={
        "error": inline_serializer(
            "LoginLockedError",
            fields={
                "code": serializers.CharField(default="LOGIN_LOCKED"),
                "message": serializers.CharField(default="Too many unsuccessful attempts. Try again later."),
                "remainingAttempts": serializers.IntegerField(default=0),
                "retryAfterSeconds": serializers.IntegerField(default=3600),
                "lockedUntil": serializers.CharField(default="2026-09-03T15:00:00Z"),
            },
        )
    },
)

SessionExpiredEnvelope = inline_serializer(
    "SessionExpiredEnvelope",
    fields={
        "error": inline_serializer(
            "SessionExpiredError",
            fields={
                "code": serializers.CharField(default="SESSION_EXPIRED"),
                "message": serializers.CharField(default="Your session expired after 30 minutes of inactivity."),
            },
        )
    },
)


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        tags=["Authentication"],
        summary="Sign in with email and password",
        request=LoginSerializer,
        responses={
            200: AuthEnvelopeSerializer,
            401: OpenApiResponse(response=InvalidCredentialsEnvelope, description="INVALID_CREDENTIALS with remainingAttempts"),
            429: OpenApiResponse(
                response=LoginLockedEnvelope,
                description="LOGIN_LOCKED with Retry-After header, retryAfterSeconds, and lockedUntil",
            ),
        },
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = normalize_email(serializer.validated_data["email"])
        password = serializer.validated_data["password"]
        ip_address = get_client_ip(request)
        user_agent = request.META.get("HTTP_USER_AGENT", "")

        lock_info = check_login_lock(email, ip_address, user_agent)
        if lock_info:
            resp = Response(
                {
                    "error": {
                        "code": "LOGIN_LOCKED",
                        "message": "Too many unsuccessful attempts. Try again later.",
                        "remainingAttempts": 0,
                        "retryAfterSeconds": lock_info["retry_after"],
                        "lockedUntil": lock_info["locked_until"],
                    }
                },
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )
            resp["Retry-After"] = str(lock_info["retry_after"])
            return _no_store(resp)

        user = authenticate(request, username=email, password=password)
        if user is None or not user.is_active:
            remaining, new_lock = record_failed_login(email, ip_address, user_agent)
            if new_lock:
                resp = Response(
                    {
                        "error": {
                            "code": "LOGIN_LOCKED",
                            "message": "Too many unsuccessful attempts. Try again later.",
                            "remainingAttempts": 0,
                            "retryAfterSeconds": new_lock["retry_after"],
                            "lockedUntil": new_lock["locked_until"],
                        }
                    },
                    status=status.HTTP_429_TOO_MANY_REQUESTS,
                )
                resp["Retry-After"] = str(new_lock["retry_after"])
                return _no_store(resp)

            return _no_store(
                Response(
                    {
                        "error": {
                            "code": "INVALID_CREDENTIALS",
                            "message": "Email or password is incorrect.",
                            "remainingAttempts": remaining,
                        }
                    },
                    status=status.HTTP_401_UNAUTHORIZED,
                )
            )

        clear_failed_logins(email, ip_address)
        login(request, user)
        now_ts = timezone.now().timestamp()
        idle_limit = getattr(settings, "IDLE_SESSION_TIMEOUT_SECONDS", 30 * 60)
        request.session["session_started_at"] = now_ts
        request.session["last_activity_at"] = now_ts
        request.session.set_expiry(idle_limit)

        record_audit(LoginAuditLog.EventType.LOGIN_SUCCESS, email, ip_address, user_agent)
        return _no_store(Response(_auth_envelope(request, user)))


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Authentication"],
        summary="Get current authenticated user and session metadata",
        responses={
            200: AuthEnvelopeSerializer,
            401: OpenApiResponse(response=SessionExpiredEnvelope, description="Unauthenticated or SESSION_EXPIRED"),
        },
    )
    def get(self, request):
        return _no_store(Response(_auth_envelope(request, request.user)))


class ActivityView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Authentication"],
        summary="Report meaningful user activity to extend idle session",
        request=None,
        responses={
            200: inline_serializer("ActivityResponse", fields={"session": SessionMetadataSerializer()}),
            401: OpenApiResponse(response=SessionExpiredEnvelope, description="SESSION_EXPIRED"),
            403: OpenApiResponse(description="CSRF failure"),
        },
    )
    def post(self, request):
        now_ts = timezone.now().timestamp()
        idle_limit = getattr(settings, "IDLE_SESSION_TIMEOUT_SECONDS", 30 * 60)
        request.session["last_activity_at"] = now_ts
        request.session.set_expiry(idle_limit)
        return _no_store(Response({"session": _session_payload(request)}))


class LogoutView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Authentication"],
        summary="Log out and revoke server-side session (idempotent)",
        request=None,
        responses={204: OpenApiResponse(description="No Content")},
    )
    def post(self, request):
        if getattr(request, "user", None) and request.user.is_authenticated:
            logout(request)
        else:
            request.session.flush()
        resp = Response(status=status.HTTP_204_NO_CONTENT)
        resp.delete_cookie(settings.SESSION_COOKIE_NAME)
        return _no_store(resp)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Authentication"],
        summary="Change current user's password",
        request=ChangePasswordSerializer,
        responses={204: OpenApiResponse(description="Password updated")},
    )
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if not request.user.check_password(serializer.validated_data["current_password"]):
            return _no_store(
                Response(
                    {"error": {"code": "INVALID_PASSWORD", "message": "Current password is incorrect."}},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            )

        try:
            validate_password(serializer.validated_data["new_password"], user=request.user)
        except DjangoValidationError as exc:
            return _no_store(
                Response(
                    {"error": {"code": "VALIDATION_ERROR", "message": " ".join(exc.messages)}},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            )

        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password", "updated_at"])
        update_session_auth_hash(request, request.user)
        return _no_store(Response(status=status.HTTP_204_NO_CONTENT))
