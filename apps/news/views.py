from drf_spectacular.utils import extend_schema
from rest_framework import generics, viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated

from apps.news.models import MediaVideo, PressStory
from apps.news.serializers import (
    CmsMediaVideoSerializer,
    CmsPressStorySerializer,
    PublicMediaVideoSerializer,
    PublicPressStorySerializer,
)


@extend_schema(tags=["Public - News & Media"])
class PublicPressStoryListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = PublicPressStorySerializer

    def get_queryset(self):
        qs = PressStory.objects.filter(published=True)
        category = self.request.query_params.get("category")
        if category and category != "All":
            qs = qs.filter(category__iexact=category)
        return qs


@extend_schema(tags=["Public - News & Media"])
class PublicPressStoryDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = PublicPressStorySerializer
    lookup_field = "slug"

    def get_queryset(self):
        return PressStory.objects.filter(published=True)


@extend_schema(tags=["Public - News & Media"])
class PublicMediaVideoListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = PublicMediaVideoSerializer

    def get_queryset(self):
        return MediaVideo.objects.filter(published=True)


@extend_schema(tags=["Public - News & Media"])
class PublicMediaVideoDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = PublicMediaVideoSerializer
    lookup_field = "video_id"

    def get_queryset(self):
        return MediaVideo.objects.filter(published=True)


@extend_schema(tags=["CMS - News"])
class CmsPressStoryViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = CmsPressStorySerializer
    queryset = PressStory.objects.all()
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]


@extend_schema(tags=["CMS - Videos"])
class CmsMediaVideoViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = CmsMediaVideoSerializer
    queryset = MediaVideo.objects.all()
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
