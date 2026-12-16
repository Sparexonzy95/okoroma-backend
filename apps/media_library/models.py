from django.db import models
from apps.common.models import UUIDTimestampedModel


class MediaImage(UUIDTimestampedModel):
    file = models.ImageField(upload_to="images/%Y/%m/")
    purpose = models.CharField(max_length=80, blank=True, default="general")
    alt = models.CharField(max_length=255, blank=True, default="")
    width = models.PositiveIntegerField(default=0)
    height = models.PositiveIntegerField(default=0)
    uploaded_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uploaded_images",
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.purpose}: {self.alt or self.id}"
