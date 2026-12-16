from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.events.views import CmsEventViewSet, PublicEventDetailView, PublicEventListView

router = DefaultRouter(trailing_slash=False)
router.register("events", CmsEventViewSet, basename="cms-events")

urlpatterns = [
    path("public/events", PublicEventListView.as_view(), name="public-events-list"),
    path("public/events/<slug:slug>", PublicEventDetailView.as_view(), name="public-events-detail"),
    path("", include(router.urls)),
]
