import hashlib
from django.core.cache import cache
from django.utils import timezone
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import generics, serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.views import get_client_ip
from apps.enquiries.models import ContactEnquiry, INTEREST_CHOICES
from apps.enquiries.serializers import (
    CmsEnquiryReviewSerializer,
    CmsEnquirySerializer,
    PublicEnquiryCreateSerializer,
)
from apps.events.models import Event
from apps.journal.models import Article
from apps.news.models import MediaVideo, PressStory

ENQUIRY_RATE_LIMIT = 5
ENQUIRY_RATE_WINDOW_SECONDS = 60


def _check_enquiry_rate_limit(ip_address: str) -> bool:
    ip_hash = hashlib.sha256(ip_address.encode("utf-8")).hexdigest()
    key = f"public:enquiry:{ip_hash}"
    now_ts = timezone.now().timestamp()
    data = cache.get(key)
    if not isinstance(data, dict) or float(data.get("expires_at", 0)) <= now_ts:
        cache.set(key, {"count": 1, "expires_at": now_ts + ENQUIRY_RATE_WINDOW_SECONDS}, timeout=ENQUIRY_RATE_WINDOW_SECONDS)
        return True
    if int(data["count"]) >= ENQUIRY_RATE_LIMIT:
        return False
    data["count"] = int(data["count"]) + 1
    ttl = max(1, int(float(data["expires_at"]) - now_ts))
    cache.set(key, data, timeout=ttl)
    return True


class PublicEnquiryCreateView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        tags=["Public - Enquiries"],
        summary="Submit a contact / partnership enquiry",
        request=PublicEnquiryCreateSerializer,
        responses={
            201: inline_serializer(
                "PublicEnquiryCreated",
                fields={"ok": serializers.BooleanField(), "id": serializers.UUIDField(), "message": serializers.CharField()},
            ),
            429: inline_serializer("EnquiryRateLimited", fields={"error": serializers.DictField()}),
        },
    )
    def post(self, request):
        ip_address = get_client_ip(request)
        if not _check_enquiry_rate_limit(ip_address):
            resp = Response(
                {
                    "error": {
                        "code": "RATE_LIMITED",
                        "message": "Please wait before sending another enquiry.",
                    }
                },
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )
            resp["Retry-After"] = str(ENQUIRY_RATE_WINDOW_SECONDS)
            return resp

        serializer = PublicEnquiryCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        address_hash = hashlib.sha256((ip_address or "unknown").encode("utf-8")).hexdigest()
        enquiry = ContactEnquiry.objects.create(
            full_name=data["full_name"].strip(),
            work_email=data["work_email"],
            organisation=data["organisation"].strip(),
            job_title=data.get("job_title", "").strip(),
            country=data["country"].strip(),
            interest=data["interest"],
            message=data["message"].strip(),
            privacy_acknowledged=True,
            request_address_hash=address_hash,
        )
        return Response(
            {"ok": True, "id": str(enquiry.id), "message": "Your enquiry has been recorded."},
            status=status.HTTP_201_CREATED,
        )


class PublicEnquiryInterestsView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        tags=["Public - Enquiries"],
        summary="List valid contact enquiry interest options",
        responses={
            200: inline_serializer(
                "PublicEnquiryInterestsResponse",
                fields={"items": serializers.ListField(child=serializers.DictField())},
            )
        },
    )
    def get(self, request):
        return Response({"items": [{"value": v, "label": l} for v, l in INTEREST_CHOICES]})


@extend_schema(tags=["CMS - Enquiries"])
class CmsEnquiryListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CmsEnquirySerializer

    def get_queryset(self):
        qs = ContactEnquiry.objects.all()
        enquiry_status = self.request.query_params.get("status")
        if enquiry_status:
            qs = qs.filter(status=enquiry_status)
        return qs


@extend_schema(tags=["CMS - Enquiries"])
class CmsEnquiryDetailView(generics.RetrieveDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CmsEnquirySerializer
    queryset = ContactEnquiry.objects.all()
    lookup_field = "id"


@extend_schema(tags=["CMS - Enquiries"])
class CmsEnquiryReviewView(generics.UpdateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CmsEnquiryReviewSerializer
    queryset = ContactEnquiry.objects.all()
    lookup_field = "id"
    http_method_names = ["patch", "head", "options"]

    def perform_update(self, serializer):
        serializer.save(reviewed_by=self.request.user, reviewed_at=timezone.now())


class DashboardSummaryView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["CMS - Dashboard"],
        summary="Get CMS summary counts",
        responses={
            200: inline_serializer(
                "DashboardSummaryResponse",
                fields={
                    "articles": serializers.DictField(),
                    "events": serializers.DictField(),
                    "news": serializers.DictField(),
                    "videos": serializers.DictField(),
                    "enquiries": serializers.DictField(),
                },
            )
        },
    )
    def get(self, request):
        return Response(
            {
                "articles": {
                    "total": Article.objects.count(),
                    "published": Article.objects.filter(status=Article.Status.PUBLISHED).count(),
                },
                "events": {
                    "total": Event.objects.count(),
                    "upcoming": Event.objects.filter(status=Event.Status.UPCOMING).count(),
                },
                "news": {"total": PressStory.objects.count()},
                "videos": {"total": MediaVideo.objects.count()},
                "enquiries": {
                    "total": ContactEnquiry.objects.count(),
                    "new": ContactEnquiry.objects.filter(status=ContactEnquiry.ReviewStatus.NEW).count(),
                },
            }
        )
