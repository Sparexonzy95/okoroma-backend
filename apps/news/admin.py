from django.contrib import admin
from apps.news.models import MediaVideo, PressStory


@admin.register(PressStory)
class PressStoryAdmin(admin.ModelAdmin):
    list_display = ("headline", "publisher", "date_iso", "published")
    list_filter = ("published", "publisher")
    search_fields = ("headline", "slug", "publisher")
    prepopulated_fields = {"slug": ("headline",)}


@admin.register(MediaVideo)
class MediaVideoAdmin(admin.ModelAdmin):
    list_display = ("title", "video_id", "date", "published")
    list_filter = ("published",)
    search_fields = ("title", "video_id")
