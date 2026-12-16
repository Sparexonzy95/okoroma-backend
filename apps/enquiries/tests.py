from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.journal.models import Article


class PublicAndCmsTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.admin = User.objects.create_superuser(
            email="editor@okoroma.com",
            password="StrongPass!12345",
            name="Editor",
        )
        self.article = Article.objects.create(
            status=Article.Status.PUBLISHED,
            slug="scotland-west-africa-corridor",
            title="Scotland West Africa Corridor",
            internal_notes="CONFIDENTIAL_INTERNAL_NOTE",
        )
        self.draft = Article.objects.create(
            status=Article.Status.DRAFT,
            slug="draft-article",
            title="Draft Article",
        )

    def test_public_articles_hides_drafts_and_internal_notes(self):
        resp = self.client.get("/v1/public/articles")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        body = resp.json()
        self.assertEqual(body["pagination"]["total"], 1)
        self.assertEqual(body["items"][0]["slug"], "scotland-west-africa-corridor")
        self.assertNotIn("internalNotes", body["items"][0])

    def test_public_enquiry_submission_and_honeypot(self):
        payload = {
            "fullName": "Jane Doe",
            "workEmail": "jane@example.com",
            "organisation": "Aberdeen Energy Ltd",
            "country": "United Kingdom",
            "interest": "energy-corridor",
            "message": "Interested in discussing partnership.",
            "privacyAcknowledged": True,
        }
        resp = self.client.post("/v1/public/enquiries", payload, format="json")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertTrue(resp.json()["ok"])

        # Honeypot triggers 400
        bad = {**payload, "website": "https://spam.invalid"}
        bad_resp = self.client.post("/v1/public/enquiries", bad, format="json")
        self.assertEqual(bad_resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_optimistic_concurrency_conflict_on_stale_patch(self):
        self.client.force_login(self.admin)
        resp = self.client.patch(
            f"/v1/articles/{self.article.id}",
            {"title": "Updated Title", "updatedAt": "2020-01-01T00:00:00Z"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_409_CONFLICT)
