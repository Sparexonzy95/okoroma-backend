from django.urls import path
from apps.enquiries.views import (
    CmsEnquiryDetailView,
    CmsEnquiryListView,
    CmsEnquiryReviewView,
    DashboardSummaryView,
    PublicEnquiryCreateView,
    PublicEnquiryInterestsView,
)

urlpatterns = [
    path("public/enquiries", PublicEnquiryCreateView.as_view(), name="public-enquiries-create"),
    path("public/enquiries/interests", PublicEnquiryInterestsView.as_view(), name="public-enquiries-interests"),
    path("enquiries", CmsEnquiryListView.as_view(), name="cms-enquiries-list"),
    path("enquiries/<uuid:id>", CmsEnquiryDetailView.as_view(), name="cms-enquiries-detail"),
    path("enquiries/<uuid:id>/review", CmsEnquiryReviewView.as_view(), name="cms-enquiries-review"),
    path("dashboard/summary", DashboardSummaryView.as_view(), name="cms-dashboard-summary"),
]
