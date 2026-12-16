from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.journal.views import (
    CmsArticleViewSet,
    CmsCategoryViewSet,
    PublicArticleDetailView,
    PublicArticleListView,
)

router = DefaultRouter(trailing_slash=False)
router.register("articles", CmsArticleViewSet, basename="cms-articles")
router.register("categories", CmsCategoryViewSet, basename="cms-categories")

urlpatterns = [
    path("public/articles", PublicArticleListView.as_view(), name="public-articles-list"),
    path("public/articles/<slug:slug>", PublicArticleDetailView.as_view(), name="public-articles-detail"),
    path("", include(router.urls)),
]
