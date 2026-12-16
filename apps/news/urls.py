from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.news.views import (
    CmsMediaVideoViewSet,
    CmsPressStoryViewSet,
    PublicMediaVideoDetailView,
    PublicMediaVideoListView,
    PublicPressStoryDetailView,
    PublicPressStoryListView,
)

router = DefaultRouter(trailing_slash=False)
router.register("news", CmsPressStoryViewSet, basename="cms-news")
router.register("videos", CmsMediaVideoViewSet, basename="cms-videos")

urlpatterns = [
    path("public/news", PublicPressStoryListView.as_view(), name="public-news-list"),
    path("public/news/<slug:slug>", PublicPressStoryDetailView.as_view(), name="public-news-detail"),
    path("public/videos", PublicMediaVideoListView.as_view(), name="public-videos-list"),
    path("public/videos/<slug:video_id>", PublicMediaVideoDetailView.as_view(), name="public-videos-detail"),
    path("", include(router.urls)),
]
