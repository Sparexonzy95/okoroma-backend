from django.urls import path
from apps.media_library.views import ImageUploadView

urlpatterns = [
    path("images", ImageUploadView.as_view(), name="media-image-upload"),
]
