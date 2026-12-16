from django.db import models
from apps.common.models import UUIDTimestampedModel


class PressStory(UUIDTimestampedModel):
    published = models.BooleanField(default=True)
    slug = models.SlugField(max_length=180, unique=True)
    content_type = models.CharField(max_length=40, default="News")
    category = models.CharField(max_length=120, blank=True, default="Media Coverage")
    publisher = models.CharField(max_length=160)
    author = models.CharField(max_length=120, default="")
    date = models.CharField(max_length=64, blank=True, default="")
    date_iso = models.DateField(null=True, blank=True)
    headline = models.CharField(max_length=255)
    topic = models.CharField(max_length=160, blank=True, default="")
    card_excerpt = models.TextField(blank=True, default="")
    summary = models.TextField(blank=True, default="")
    editorial_summary = models.JSONField(default=list, blank=True)
    image = models.JSONField(null=True, blank=True)
    logo = models.JSONField(null=True, blank=True)
    source_url = models.URLField(max_length=500, blank=True, default="")
    site_author = models.CharField(max_length=120, blank=True, default="")
    source_publication = models.CharField(max_length=160, blank=True, default="")
    source_author = models.CharField(max_length=120, blank=True, default="")
    source_published_at = models.CharField(max_length=64, blank=True, default="")
    sources = models.JSONField(default=list, blank=True)
    internal_notes = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-date_iso", "-created_at"]
        verbose_name_plural = "press stories"

    def __str__(self) -> str:
        return self.headline


class MediaVideo(UUIDTimestampedModel):
    published = models.BooleanField(default=True)
    video_id = models.SlugField(max_length=120, unique=True)
    content_type = models.CharField(max_length=40, default="Video")
    category = models.CharField(max_length=120, default="Media & Interviews")
    title = models.CharField(max_length=255)
    topic = models.CharField(max_length=160, blank=True, default="")
    video_url = models.URLField(max_length=500)
    date = models.CharField(max_length=64, blank=True, default="")
    summary = models.TextField(blank=True, default="")
    editorial_introduction = models.JSONField(default=list, blank=True)
    verification_note = models.TextField(blank=True, default="")
    thumbnail = models.JSONField(null=True, blank=True)
    internal_notes = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.title
