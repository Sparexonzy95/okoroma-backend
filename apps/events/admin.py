from django.contrib import admin
from apps.events.models import Event


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("title", "status", "display_date", "location", "published")
    list_filter = ("status", "published")
    search_fields = ("title", "slug", "location", "topic")
    prepopulated_fields = {"slug": ("title",)}
