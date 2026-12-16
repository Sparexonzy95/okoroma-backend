from django.contrib import admin
from apps.enquiries.models import ContactEnquiry


@admin.register(ContactEnquiry)
class ContactEnquiryAdmin(admin.ModelAdmin):
    list_display = ("full_name", "work_email", "organisation", "interest", "status", "created_at")
    list_filter = ("status", "interest", "country")
    search_fields = ("full_name", "work_email", "organisation", "message")
    readonly_fields = ("request_address_hash", "created_at", "updated_at")
