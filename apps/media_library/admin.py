from django.contrib import admin
from apps.media_library.models import MediaImage


@admin.register(MediaImage)
class MediaImageAdmin(admin.ModelAdmin):
    list_display = ("id", "purpose", "alt", "width", "height", "created_at")
    list_filter = ("purpose",)
    search_fields = ("alt", "purpose")
