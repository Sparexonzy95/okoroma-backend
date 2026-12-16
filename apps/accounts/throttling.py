import hashlib
from datetime import datetime, timezone as dt_timezone
from django.core.cache import cache
from django.utils import timezone

from apps.accounts.models import LoginAuditLog

MAX_FAILED_ATTEMPTS = 4
ATTEMPT_WINDOW_SECONDS = 15 * 60
LOCK_DURATION_SECONDS = 60 * 60
IP_SPRAY_LIMIT = 20
IP_SPRAY_WINDOW_SECONDS = 60 * 60


def normalize_email(email: str) -> str:
    return (email or "").strip().lower()


def _pair_hash(email: str, ip_address: str) -> str:
    raw = f"{normalize_email(email)}|{ip_address}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _ip_hash(ip_address: str) -> str:
    return hashlib.sha256(ip_address.encode("utf-8")).hexdigest()


def _attempt_key(email: str, ip_address: str) -> str:
    return f"auth:fail:{_pair_hash(email, ip_address)}"


def _lock_key(email: str, ip_address: str) -> str:
    return f"auth:lock:{_pair_hash(email, ip_address)}"


def _lock_audit_marker_key(email: str, ip_address: str) -> str:
    return f"auth:lock_seen:{_pair_hash(email, ip_address)}"


def _ip_spray_key(ip_address: str) -> str:
    return f"auth:spray:{_ip_hash(ip_address)}"


def record_audit(event_type: str, email: str, ip_address: str, user_agent: str = "") -> None:
    LoginAuditLog.objects.create(
        event_type=event_type,
        email=normalize_email(email)[:254],
        ip_address=ip_address[:64],
        user_agent=(user_agent or "")[:256],
    )


def check_login_lock(email: str, ip_address: str, user_agent: str = "") -> dict | None:
    """Return lock metadata if locked, otherwise None."""
    now_ts = timezone.now().timestamp()

    # Check IP-wide spray limit first
    spray_data = cache.get(_ip_spray_key(ip_address))
    if isinstance(spray_data, dict) and spray_data.get("count", 0) >= IP_SPRAY_LIMIT:
        expires_at = float(spray_data.get("expires_at", now_ts + IP_SPRAY_WINDOW_SECONDS))
        retry_after = max(1, int(expires_at - now_ts))
        if retry_after > 0:
            locked_until = datetime.fromtimestamp(expires_at, tz=dt_timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            return {"retry_after": retry_after, "locked_until": locked_until}

    # Check email + IP pair lock
    lock_key = _lock_key(email, ip_address)
    locked_until_ts = cache.get(lock_key)
    if locked_until_ts is not None:
        retry_after = int(float(locked_until_ts) - now_ts)
        if retry_after > 0:
            locked_until = datetime.fromtimestamp(float(locked_until_ts), tz=dt_timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            )
            return {"retry_after": retry_after, "locked_until": locked_until}

    # If a previous lock existed and expired, record lock_expired once
    marker_key = _lock_audit_marker_key(email, ip_address)
    if cache.get(marker_key):
        cache.delete(marker_key)
        record_audit(LoginAuditLog.EventType.LOCK_EXPIRED, email, ip_address, user_agent)

    return None


def record_failed_login(email: str, ip_address: str, user_agent: str = "") -> tuple[int, dict | None]:
    """Increment failure counters. Returns (remaining_attempts, lock_info_or_none)."""
    now_ts = timezone.now().timestamp()
    record_audit(LoginAuditLog.EventType.LOGIN_FAILURE, email, ip_address, user_agent)

    # Update IP-wide spray counter
    spray_key = _ip_spray_key(ip_address)
    spray_data = cache.get(spray_key)
    if not isinstance(spray_data, dict) or float(spray_data.get("expires_at", 0)) <= now_ts:
        spray_data = {"count": 1, "expires_at": now_ts + IP_SPRAY_WINDOW_SECONDS}
    else:
        spray_data["count"] = int(spray_data["count"]) + 1
    cache.set(spray_key, spray_data, timeout=IP_SPRAY_WINDOW_SECONDS)

    # Update email+IP rolling window counter
    attempt_key = _attempt_key(email, ip_address)
    attempt_data = cache.get(attempt_key)
    if not isinstance(attempt_data, dict) or float(attempt_data.get("expires_at", 0)) <= now_ts:
        count = 1
        expires_at = now_ts + ATTEMPT_WINDOW_SECONDS
    else:
        count = int(attempt_data["count"]) + 1
        expires_at = float(attempt_data["expires_at"])

    if count >= MAX_FAILED_ATTEMPTS:
        lock_expires = now_ts + LOCK_DURATION_SECONDS
        cache.set(_lock_key(email, ip_address), lock_expires, timeout=LOCK_DURATION_SECONDS)
        cache.set(_lock_audit_marker_key(email, ip_address), True, timeout=LOCK_DURATION_SECONDS * 2)
        cache.delete(attempt_key)
        record_audit(LoginAuditLog.EventType.LOCK_CREATED, email, ip_address, user_agent)
        locked_until = datetime.fromtimestamp(lock_expires, tz=dt_timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return 0, {"retry_after": LOCK_DURATION_SECONDS, "locked_until": locked_until}

    ttl = max(1, int(expires_at - now_ts))
    cache.set(attempt_key, {"count": count, "expires_at": expires_at}, timeout=ttl)
    remaining = max(0, MAX_FAILED_ATTEMPTS - count)
    return remaining, None


def clear_failed_logins(email: str, ip_address: str) -> None:
    cache.delete(_attempt_key(email, ip_address))
    cache.delete(_lock_key(email, ip_address))
    cache.delete(_lock_audit_marker_key(email, ip_address))
