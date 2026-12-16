from django.db import models
from apps.common.models import UUIDTimestampedModel


class Category(UUIDTimestampedModel):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self) -> str:
        return self.name


class Article(UUIDTimestampedModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    slug = models.SlugField(max_length=180, unique=True)
    title = models.CharField(max_length=255)
    author = models.CharField(max_length=120, default="George Okoroma")
    published = models.CharField(max_length=64, blank=True, default="")
    published_iso = models.DateField(null=True, blank=True)
    content_type = models.CharField(max_length=40, default="Article")
    category = models.CharField(max_length=120, blank=True, default="")
    topic = models.CharField(max_length=160, blank=True, default="")
    filter_categories = models.JSONField(default=list, blank=True)
    categories = models.ManyToManyField(Category, related_name="articles", blank=True)
    card_excerpt = models.TextField(blank=True, default="")
    reading_time = models.CharField(max_length=40, blank=True, default="4 min read")
    summary = models.JSONField(default=list, blank=True)
    source_url = models.URLField(max_length=500, blank=True, default="")
    image = models.JSONField(null=True, blank=True)
    magazine = models.JSONField(null=True, blank=True)
    source_note = models.TextField(blank=True, default="")
    key_themes = models.JSONField(default=list, blank=True)
    pull_quote = models.TextField(blank=True, default="")
    featured = models.BooleanField(default=False)
    site_author = models.CharField(max_length=120, blank=True, default="")
    source_publication = models.CharField(max_length=160, blank=True, default="")
    source_author = models.CharField(max_length=120, blank=True, default="")
    source_published_at = models.CharField(max_length=64, blank=True, default="")
    sources = models.JSONField(default=list, blank=True)

    # Internal CMS-only fields (never exposed publicly)
    internal_notes = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-published_iso", "-created_at"]

    def __str__(self) -> str:
        return self.title
