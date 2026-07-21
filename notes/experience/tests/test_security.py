__all__ = ["ExperienceSecurityTests"]

import django.conf
import django.contrib.auth.models
import django.core.files.uploadedfile
import django.test
import django.urls

import core.test_utils
import core.test_utils
import experience.models


@django.test.override_settings(
    AUTHENTICATION_BACKENDS=["django.contrib.auth.backends.ModelBackend"],
)
class ExperienceSecurityTests(django.test.TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.client = django.test.Client(HTTP_HOST="127.0.0.1")
        cls.experience = experience.models.Experience.objects.create(
            title="Security experience",
            company="Test Co",
            start_date="2020-01-01",
            experience_type="work",
            is_active=True,
        )
        cls.staff_user = django.contrib.auth.models.User.objects.create_user(
            username="staff_user",
            password="pass12345",
            is_staff=True,
        )
        cls.regular_user = django.contrib.auth.models.User.objects.create_user(
            username="regular_user",
            password="pass12345",
        )

    def test_non_staff_cannot_upload_document(self):
        self.client.login(username="regular_user", password="pass12345")
        url = django.urls.reverse(
            "experience:detail",
            kwargs={"pk": self.experience.pk},
        )
        before = self.experience.documents.count()
        response = self.client.post(
            url,
            {
                "title": "blocked",
                "document_file": django.core.files.uploadedfile.SimpleUploadedFile(
                    "blocked.pdf",
                    core.test_utils.MINIMAL_PDF_BYTES,
                    content_type="application/pdf",
                ),
            },
        )
        after = self.experience.documents.count()

        self.assertEqual(before, after)
        self.assertEqual(response.status_code, 200)

    def test_staff_can_upload_document(self):
        core.test_utils.otp_login_client(self.client, self.staff_user)
        url = django.urls.reverse(
            "experience:detail",
            kwargs={"pk": self.experience.pk},
        )
        before = self.experience.documents.count()
        response = self.client.post(
            url,
            {
                "title": "allowed",
                "document_file": django.core.files.uploadedfile.SimpleUploadedFile(
                    "allowed.pdf",
                    core.test_utils.MINIMAL_PDF_BYTES,
                    content_type="application/pdf",
                ),
            },
        )
        after = self.experience.documents.count()

        self.assertEqual(after, before + 1)
        self.assertEqual(response.status_code, 302)

    def test_staff_without_otp_cannot_upload_document(self):
        self.client.login(username="staff_user", password="pass12345")
        url = django.urls.reverse(
            "experience:detail",
            kwargs={"pk": self.experience.pk},
        )
        before = self.experience.documents.count()
        response = self.client.post(
            url,
            {
                "title": "blocked",
                "document_file": django.core.files.uploadedfile.SimpleUploadedFile(
                    "blocked.pdf",
                    core.test_utils.MINIMAL_PDF_BYTES,
                    content_type="application/pdf",
                ),
            },
        )
        after = self.experience.documents.count()

        self.assertEqual(before, after)
        self.assertEqual(response.status_code, 200)

    def test_staff_upload_rejects_mismatched_file_content(self):
        core.test_utils.otp_login_client(self.client, self.staff_user)
        url = django.urls.reverse(
            "experience:detail",
            kwargs={"pk": self.experience.pk},
        )
        before = self.experience.documents.count()
        response = self.client.post(
            url,
            {
                "title": "fake pdf",
                "document_file": django.core.files.uploadedfile.SimpleUploadedFile(
                    "fake.pdf",
                    core.test_utils.MINIMAL_PNG_BYTES,
                    content_type="application/pdf",
                ),
            },
        )
        after = self.experience.documents.count()

        self.assertEqual(before, after)
        self.assertEqual(response.status_code, 200)
        self.assertIn("document_file", response.context["document_form"].errors)

    def test_share_experience_xss_payload_not_breaking_js(self):
        xss_experience = experience.models.Experience.objects.create(
            title="';alert(1);//",
            company="XSS Co",
            start_date="2020-01-01",
            experience_type="work",
            is_active=True,
        )
        response = self.client.get(
            django.urls.reverse(
                "experience:detail",
                kwargs={"pk": xss_experience.pk},
            ),
        )
        body = response.content.decode("utf-8", errors="replace")

        self.assertEqual(response.status_code, 200)
        self.assertIn('id="experience-share-data"', body)
        self.assertIn('type="application/json"', body)
        self.assertNotIn("';alert(1);//", body.split("shareExperience")[1])
        xss_experience.delete()
