from django.db import models
from apps.common.models import UUIDTimestampedModel


class Event(UUIDTimestampedModel):
    class Status(models.TextChoices):
        UPCOMING = "upcoming", "Upcoming"
        PAST = "past", "Past"

    class DisplayStatus(models.TextChoices):
        UPCOMING = "Upcoming", "Upcoming"
        COMPLETED = "Completed", "Completed"

    published = models.BooleanField(default=True)
    slug = models.SlugField(max_length=180, unique=True)
    title = models.CharField(max_length=255)
    content_type = models.CharField(max_length=40, default="Event")
    topic = models.CharField(max_length=160, blank=True, default="")
    start_date = models.DateField()
    end_date = models.DateField()
    display_date = models.CharField(max_length=80)
    location = models.CharField(max_length=160)
    display_status = models.CharField(
        max_length=20, choices=DisplayStatus.choices, default=DisplayStatus.UPCOMING
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.UPCOMING)
    categories = models.JSONField(default=list, blank=True)
    collaborating_organisation = models.CharField(max_length=200, blank=True, default="")
    george_role = models.CharField(max_length=200, blank=True, default="")
    summary = models.JSONField(default=list, blank=True)
    purpose = models.TextField(blank=True, default="")
    programme = models.TextField(blank=True, default="")
    role_description = models.TextField(blank=True, default="")
    beyond_event = models.TextField(blank=True, default="")
    source_url = models.URLField(max_length=500, blank=True, default="")
    cta_label = models.CharField(max_length=100, blank=True, default="")
    cta_href = models.CharField(max_length=300, blank=True, default="")
    feature_image = models.JSONField(null=True, blank=True)
    index_image = models.JSONField(null=True, blank=True)
    gallery = models.JSONField(default=list, blank=True)

    # Internal CMS-only field
    internal_notes = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-start_date", "-created_at"]

    def __str__(self) -> str:
        return self.title
