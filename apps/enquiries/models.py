from django.db import models
from apps.common.models import UUIDTimestampedModel

INTEREST_CHOICES = [
    ("strategic-business-development", "Strategic Business Development"),
    ("market-access-representation", "Market Access & Representation"),
    ("energy-technology-partnerships", "Energy & Technology Partnerships"),
    ("energy-corridor", "Scotland-West Africa Energy Corridor"),
    ("investment-vision", "Investment Vision Enquiry"),
    ("events", "Events & Delegations"),
    ("media", "Media & Speaking"),
    ("general-enquiry", "General Enquiry"),
]


class ContactEnquiry(UUIDTimestampedModel):
    class ReviewStatus(models.TextChoices):
        NEW = "new", "New"
        IN_REVIEW = "in_review", "In Review"
        RESOLVED = "resolved", "Resolved"
        ARCHIVED = "archived", "Archived"

    full_name = models.CharField(max_length=120)
    work_email = models.EmailField(max_length=160)
    organisation = models.CharField(max_length=160)
    job_title = models.CharField(max_length=120, blank=True, default="")
    country = models.CharField(max_length=100)
    interest = models.CharField(max_length=100, choices=INTEREST_CHOICES)
    message = models.TextField(max_length=4000)
    privacy_acknowledged = models.BooleanField(default=True)
    request_address_hash = models.CharField(max_length=64, blank=True, default="")
    source = models.CharField(max_length=64, default="website-contact-form")

    # CMS Review Fields (never exposed on public POST response)
    status = models.CharField(max_length=20, choices=ReviewStatus.choices, default=ReviewStatus.NEW)
    internal_notes = models.TextField(blank=True, default="")
    reviewed_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_enquiries",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "contact enquiries"

    def __str__(self) -> str:
        return f"{self.full_name} ({self.organisation}) - {self.interest}"
