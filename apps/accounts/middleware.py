from django.conf import settings
from django.contrib.auth import logout
from django.http import JsonResponse
from django.utils import timezone


EXEMPT_PREFIXES = (
    "/v1/public/",
    "/v1/auth/csrf",
    "/v1/auth/login",
    "/v1/auth/logout",
    "/healthz",
    "/docs/",
    "/schema/",
    "/admin/",
)


class IdleAndAbsoluteSessionMiddleware:
    """Enforce server-side 30m idle and 8h absolute session expiry on authenticated API requests."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path
        if (
            path.startswith("/v1/")
            and not any(path.startswith(prefix) for prefix in EXEMPT_PREFIXES)
            and getattr(request, "user", None) is not None
            and request.user.is_authenticated
        ):
            now_ts = timezone.now().timestamp()
            idle_limit = getattr(settings, "IDLE_SESSION_TIMEOUT_SECONDS", 30 * 60)
            abs_limit = getattr(settings, "ABSOLUTE_SESSION_TIMEOUT_SECONDS", 8 * 60 * 60)

            started_at = request.session.get("session_started_at")
            last_activity_at = request.session.get("last_activity_at")

            if started_at is None or last_activity_at is None:
                request.session["session_started_at"] = now_ts
                request.session["last_activity_at"] = now_ts
                request.session.set_expiry(idle_limit)
            else:
                idle_expired = (now_ts - float(last_activity_at)) >= idle_limit
                absolute_expired = (now_ts - float(started_at)) >= abs_limit
                if idle_expired or absolute_expired:
                    logout(request)
                    response = JsonResponse(
                        {
                            "error": {
                                "code": "SESSION_EXPIRED",
                                "message": "Your session expired after 30 minutes of inactivity.",
                            }
                        },
                        status=401,
                    )
                    response["Cache-Control"] = "no-store"
                    response.delete_cookie(settings.SESSION_COOKIE_NAME)
                    return response

                # Coalesce session writes to at most once per minute
                if (now_ts - float(last_activity_at)) >= 60:
                    request.session["last_activity_at"] = now_ts
                    request.session.set_expiry(idle_limit)

        return self.get_response(request)
