from datetime import timedelta
from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import LoginAuditLog, User


class AuthSecurityTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.email = "admin@okoroma.com"
        self.password = "StrongPass!12345"
        self.user = User.objects.create_superuser(
            email=self.email,
            password=self.password,
            name="Okoroma Admin",
        )

    def _csrf(self) -> str:
        resp = self.client.get("/v1/auth/csrf")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        return resp.json()["csrfToken"]

    def test_failed_login_countdown_and_lock(self):
        csrf = self._csrf()
        expected_remaining = [3, 2, 1]
        for expected in expected_remaining:
            resp = self.client.post(
                "/v1/auth/login",
                {"email": self.email, "password": "wrong-password"},
                format="json",
                HTTP_X_CSRFTOKEN=csrf,
            )
            self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)
            self.assertEqual(resp.json()["error"]["code"], "INVALID_CREDENTIALS")
            self.assertEqual(resp.json()["error"]["remainingAttempts"], expected)

        # 4th failure locks for 1 hour
        resp4 = self.client.post(
            "/v1/auth/login",
            {"email": self.email, "password": "wrong-password"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(resp4.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertIn("Retry-After", resp4)
        body = resp4.json()["error"]
        self.assertEqual(body["code"], "LOGIN_LOCKED")
        self.assertEqual(body["remainingAttempts"], 0)
        self.assertGreater(body["retryAfterSeconds"], 0)
        self.assertTrue(body["lockedUntil"].endswith("Z"))

        # Even valid credentials are blocked while locked
        resp_valid = self.client.post(
            "/v1/auth/login",
            {"email": self.email, "password": self.password},
            format="json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(resp_valid.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertTrue(LoginAuditLog.objects.filter(event_type=LoginAuditLog.EventType.LOCK_CREATED).exists())

    def test_successful_login_clears_failures_and_returns_session_envelope(self):
        csrf = self._csrf()
        # 2 failed attempts
        for _ in range(2):
            self.client.post(
                "/v1/auth/login",
                {"email": self.email, "password": "bad"},
                format="json",
                HTTP_X_CSRFTOKEN=csrf,
            )

        # Successful login
        resp = self.client.post(
            "/v1/auth/login",
            {"email": self.email, "password": self.password},
            format="json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.json()
        self.assertEqual(data["user"]["email"], self.email)
        self.assertEqual(data["session"]["idleTimeoutSeconds"], 1800)

        # /me returns same envelope
        me_resp = self.client.get("/v1/auth/me")
        self.assertEqual(me_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(me_resp.json()["user"]["email"], self.email)

        # Logout is idempotent (204)
        logout_csrf = self._csrf()
        out1 = self.client.post("/v1/auth/logout", HTTP_X_CSRFTOKEN=logout_csrf)
        self.assertEqual(out1.status_code, status.HTTP_204_NO_CONTENT)
        out2 = self.client.post("/v1/auth/logout", HTTP_X_CSRFTOKEN=logout_csrf)
        self.assertEqual(out2.status_code, status.HTTP_204_NO_CONTENT)

    def test_idle_session_expiry_returns_401_session_expired(self):
        csrf = self._csrf()
        login_resp = self.client.post(
            "/v1/auth/login",
            {"email": self.email, "password": self.password},
            format="json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(login_resp.status_code, status.HTTP_200_OK)

        # Simulate 31 minutes of inactivity in server-side session
        session = self.client.session
        session["last_activity_at"] = (timezone.now() - timedelta(minutes=31)).timestamp()
        session.save()

        me_resp = self.client.get("/v1/auth/me")
        self.assertEqual(me_resp.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(me_resp.json()["error"]["code"], "SESSION_EXPIRED")

    def test_activity_endpoint_extends_session(self):
        csrf = self._csrf()
        self.client.post(
            "/v1/auth/login",
            {"email": self.email, "password": self.password},
            format="json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        csrf2 = self._csrf()
        act = self.client.post("/v1/auth/activity", HTTP_X_CSRFTOKEN=csrf2)
        self.assertEqual(act.status_code, status.HTTP_200_OK)
        self.assertEqual(act.json()["session"]["idleTimeoutSeconds"], 1800)

    def test_absolute_session_expiry_returns_401_session_expired(self):
        csrf = self._csrf()
        self.client.post(
            "/v1/auth/login",
            {"email": self.email, "password": self.password},
            format="json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        session = self.client.session
        # Recent activity, but started > 8 hours ago
        session["session_started_at"] = (timezone.now() - timedelta(hours=8, minutes=1)).timestamp()
        session["last_activity_at"] = timezone.now().timestamp()
        session.save()

        me_resp = self.client.get("/v1/auth/me")
        self.assertEqual(me_resp.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(me_resp.json()["error"]["code"], "SESSION_EXPIRED")

    def test_lock_expiry_allows_login_and_records_audit(self):
        from apps.accounts.throttling import _lock_key

        csrf = self._csrf()
        for _ in range(4):
            self.client.post(
                "/v1/auth/login",
                {"email": self.email, "password": "bad"},
                format="json",
                HTTP_X_CSRFTOKEN=csrf,
            )

        # Simulate expired lock timestamp in shared cache
        cache.set(_lock_key(self.email, "127.0.0.1"), (timezone.now() - timedelta(seconds=5)).timestamp(), timeout=60)
        resp = self.client.post(
            "/v1/auth/login",
            {"email": self.email, "password": self.password},
            format="json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertTrue(LoginAuditLog.objects.filter(event_type=LoginAuditLog.EventType.LOCK_EXPIRED).exists())
