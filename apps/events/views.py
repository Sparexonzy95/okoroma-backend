from drf_spectacular.utils import extend_schema
from rest_framework import generics, viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated

from apps.events.models import Event
from apps.events.serializers import CmsEventSerializer, PublicEventSerializer


@extend_schema(tags=["Public - Events"])
class PublicEventListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = PublicEventSerializer

    def get_queryset(self):
        qs = Event.objects.filter(published=True)
        event_status = self.request.query_params.get("status")
        if event_status in (Event.Status.UPCOMING, Event.Status.PAST):
            qs = qs.filter(status=event_status)
        category = self.request.query_params.get("category")
        if category and category != "All":
            qs = qs.filter(categories__contains=[category])
        return qs


@extend_schema(tags=["Public - Events"])
class PublicEventDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = PublicEventSerializer
    lookup_field = "slug"

    def get_queryset(self):
        return Event.objects.filter(published=True)


@extend_schema(tags=["CMS - Events"])
class CmsEventViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = CmsEventSerializer
    queryset = Event.objects.all()
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
