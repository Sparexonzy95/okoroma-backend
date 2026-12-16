from django.db.models import Q
from drf_spectacular.utils import extend_schema
from rest_framework import generics, viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated

from apps.journal.models import Article, Category
from apps.journal.serializers import (
    CategorySerializer,
    CmsArticleSerializer,
    PublicArticleDetailSerializer,
    PublicArticleListSerializer,
)


@extend_schema(tags=["Public - Journal"])
class PublicArticleListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = PublicArticleListSerializer

    def get_queryset(self):
        qs = Article.objects.filter(status=Article.Status.PUBLISHED)
        category = self.request.query_params.get("category")
        if category and category != "All":
            qs = qs.filter(Q(category__iexact=category) | Q(filter_categories__contains=[category]))
        featured = self.request.query_params.get("featured")
        if featured in ("true", "1"):
            qs = qs.filter(featured=True)
        query = self.request.query_params.get("q")
        if query:
            qs = qs.filter(Q(title__icontains=query) | Q(card_excerpt__icontains=query) | Q(topic__icontains=query))
        sort = self.request.query_params.get("sort", "latest")
        if sort == "oldest":
            return qs.order_by("published_iso", "created_at")
        return qs.order_by("-published_iso", "-created_at")


@extend_schema(tags=["Public - Journal"])
class PublicArticleDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = PublicArticleDetailSerializer
    lookup_field = "slug"

    def get_queryset(self):
        return Article.objects.filter(status=Article.Status.PUBLISHED)


@extend_schema(tags=["CMS - Journal"])
class CmsArticleViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = CmsArticleSerializer
    queryset = Article.objects.all()
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]


@extend_schema(tags=["CMS - Categories"])
class CmsCategoryViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = CategorySerializer
    queryset = Category.objects.all()
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
