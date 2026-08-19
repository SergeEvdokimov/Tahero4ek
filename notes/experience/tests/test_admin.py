__all__ = ["ExperienceAdminTests"]

import django.contrib.admin
import django.contrib.auth.models
from django.core.files.uploadedfile import SimpleUploadedFile
import django.test
from django.test import RequestFactory

import experience.admin
import experience.models
import experience.tests.factories as factories


class ExperienceAdminTests(django.test.TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.user = django.contrib.auth.models.User.objects.create_superuser(
            username="exp_admin",
            email="exp@example.com",
            password="pass12345",
        )
        self.experience = factories.create_experience(title="Admin Exp")
        self.skill = factories.create_skill("Django")
        self.skill.experiences.add(self.experience)

    def test_experience_admin_queryset_prefetches(self):
        admin = experience.admin.ExperienceAdmin(
            experience.models.Experience,
            django.contrib.admin.site,
        )
        request = self.factory.get("/admin/experience/experience/")
        request.user = self.user
        qs = admin.get_queryset(request)
        obj = qs.get(pk=self.experience.pk)
        self.assertTrue(hasattr(obj, "_prefetched_objects_cache"))
        self.assertIn("skills", obj._prefetched_objects_cache)
        self.assertIn("documents", obj._prefetched_objects_cache)

    def test_document_admin_queryset_select_related(self):
        doc = experience.models.ExperienceDocument.objects.create(
            experience=self.experience,
            title="Doc",
            document_file=SimpleUploadedFile(
                "doc.pdf",
                b"%PDF-1.4 test",
                content_type="application/pdf",
            ),
        )
        admin = experience.admin.ExperienceDocumentAdmin(
            experience.models.ExperienceDocument,
            django.contrib.admin.site,
        )
        request = self.factory.get("/admin/experience/experiencedocument/")
        request.user = self.user
        qs = admin.get_queryset(request)
        fetched = qs.get(pk=doc.pk)
        with self.assertNumQueries(0):
            _ = fetched.experience.title

    def test_skill_admin_count_and_queryset(self):
        admin = experience.admin.SkillAdmin(
            experience.models.Skill,
            django.contrib.admin.site,
        )
        request = self.factory.get("/admin/experience/skill/")
        request.user = self.user
        self.assertEqual(admin.get_experiences_count(self.skill), 1)
        qs = admin.get_queryset(request)
        skill = qs.get(pk=self.skill.pk)
        self.assertTrue(hasattr(skill, "_prefetched_objects_cache"))
        self.assertIn("experiences", skill._prefetched_objects_cache)
