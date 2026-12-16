from django.urls import path
from apps.accounts.views import (
    ActivityView,
    ChangePasswordView,
    CsrfBootstrapView,
    LoginView,
    LogoutView,
    MeView,
)

urlpatterns = [
    path("csrf", CsrfBootstrapView.as_view(), name="auth-csrf"),
    path("login", LoginView.as_view(), name="auth-login"),
    path("me", MeView.as_view(), name="auth-me"),
    path("activity", ActivityView.as_view(), name="auth-activity"),
    path("logout", LogoutView.as_view(), name="auth-logout"),
    path("change-password", ChangePasswordView.as_view(), name="auth-change-password"),
]
