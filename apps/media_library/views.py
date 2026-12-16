from io import BytesIO
import uuid
from PIL import Image, ImageOps
from django.core.files.base import ContentFile
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.exceptions import APIException
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.media_library.models import MediaImage

MAX_IMAGE_BYTES = 4 * 1024 * 1024
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}


class PayloadTooLargeError(APIException):
    status_code = status.HTTP_413_REQUEST_ENTITY_TOO_LARGE
    default_detail = "Uploaded file exceeds the 4 MB maximum size."
    default_code = "PAYLOAD_TOO_LARGE"


class ImageUploadSerializer(serializers.Serializer):
    file = serializers.ImageField()
    purpose = serializers.CharField(max_length=80, required=False, default="general")
    alt = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class MediaImageResponseSerializer(serializers.ModelSerializer):
    src = serializers.SerializerMethodField()

    class Meta:
        model = MediaImage
        fields = ("id", "src", "purpose", "alt", "width", "height", "created_at")

    def get_src(self, obj) -> str:
        request = self.context.get("request")
        url = obj.file.url
        return request.build_absolute_uri(url) if request else url


class ImageUploadView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(
        tags=["Media"],
        summary="Upload an image (JPEG, PNG, WebP up to 4 MB; re-encoded to WebP)",
        request=ImageUploadSerializer,
        responses={201: MediaImageResponseSerializer},
    )
    def post(self, request):
        uploaded = request.FILES.get("file")
        if uploaded and uploaded.size > MAX_IMAGE_BYTES:
            raise PayloadTooLargeError()

        serializer = ImageUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        image_file = serializer.validated_data["file"]
        try:
            with Image.open(image_file) as img:
                if img.format not in ALLOWED_FORMATS:
                    return Response(
                        {
                            "error": {
                                "code": "VALIDATION_ERROR",
                                "message": "Only JPEG, PNG, and WebP images are accepted.",
                            }
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                normalized = ImageOps.exif_transpose(img)
                if normalized.mode not in ("RGB", "RGBA"):
                    normalized = normalized.convert("RGBA" if "A" in normalized.getbands() else "RGB")
                width, height = normalized.size
                buffer = BytesIO()
                normalized.save(buffer, format="WEBP", quality=85, method=6)
        except Exception:
            return Response(
                {"error": {"code": "VALIDATION_ERROR", "message": "Invalid or corrupted image file."}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        webp_name = f"{uuid.uuid4().hex}.webp"
        media_obj = MediaImage(
            purpose=serializer.validated_data.get("purpose", "general"),
            alt=serializer.validated_data.get("alt", ""),
            width=width,
            height=height,
            uploaded_by=request.user,
        )
        media_obj.file.save(webp_name, ContentFile(buffer.getvalue()), save=True)
        out = MediaImageResponseSerializer(media_obj, context={"request": request})
        return Response(out.data, status=status.HTTP_201_CREATED)
