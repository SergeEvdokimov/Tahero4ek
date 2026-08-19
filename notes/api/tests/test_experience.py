__all__ = ["ExperienceApiTests"]

import datetime

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

import experience.cache
import experience.models
import experience.tests.factories as experience_factories


class ExperienceApiTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_experience_list(self):
        experience = experience_factories.create_experience(
            title="Backend",
            company="ITMO",
            experience_type="work",
        )
        skill = experience_factories.create_skill("Django")
        experience.skills.add(skill)

        response = self.client.get(reverse("api:experience-list"))

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["active_types"]["work"], 1)
        self.assertEqual(payload["results"][0]["title"], "Backend")
        self.assertEqual(payload["results"][0]["skills"][0]["name"], "Django")

    def test_experience_list_invalid_type(self):
        response = self.client.get(
            reverse("api:experience-list"),
            {"type": "nope"},
        )
        self.assertEqual(response.status_code, 400)

    def test_experience_detail_with_document(self):
        item = experience_factories.create_experience(
            title="Security course",
            company="ITMO",
            description="Deep dive into web security topics.",
            start_date=datetime.date(2024, 1, 1),
        )
        document = experience.models.ExperienceDocument.objects.create(
            experience=item,
            title="Certificate",
            document_file=SimpleUploadedFile(
                "certificate.pdf",
                b"%PDF-1.4 test",
                content_type="application/pdf",
            ),
        )

        response = self.client.get(
            reverse("api:experience-detail", kwargs={"pk": item.pk}),
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["id"], item.pk)
        self.assertEqual(payload["card_accent"], "ordinary")
        self.assertEqual(len(payload["documents"]), 1)
        self.assertEqual(payload["documents"][0]["id"], document.id)
        self.assertIn(
            f"/download/experience-document/{document.id}/",
            payload["documents"][0]["download_url"],
        )
        self.assertIn(
            f"/download/experience-document/{document.id}/view/",
            payload["documents"][0]["view_url"],
        )
        self.assertIn("?t=", payload["documents"][0]["download_url"])
        self.assertIn("?t=", payload["documents"][0]["view_url"])
        self.assertNotIn(
            "inline=",
            payload["documents"][0]["download_url"],
        )
        self.assertTrue(
            payload["share"]["text"].startswith("Deep dive into web"),
        )

    def test_experience_detail_inactive_not_found(self):
        experience = experience_factories.create_experience(is_active=False)
        response = self.client.get(
            reverse("api:experience-detail", kwargs={"pk": experience.pk}),
        )
        self.assertEqual(response.status_code, 404)

    def test_experience_list_default_page_cache_hit_and_invalidation(self):
        item = experience_factories.create_experience(
            title="Cached work",
            company="ITMO",
            experience_type="work",
        )
        default_key = experience.cache.experience_list_cache_key()
        work_key = experience.cache.experience_list_cache_key("work")

        response = self.client.get(reverse("api:experience-list"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 1)
        self.assertIsNotNone(cache.get(default_key))

        cached = cache.get(default_key)
        cached = {
            **cached,
            "results": [{**cached["results"][0], "title": "FROM_CACHE"}],
        }
        cache.set(
            default_key,
            cached,
            experience.cache.EXPERIENCE_LIST_CACHE_TTL,
        )

        cached_response = self.client.get(reverse("api:experience-list"))
        self.assertEqual(
            cached_response.json()["results"][0]["title"],
            "FROM_CACHE",
        )

        typed = self.client.get(
            reverse("api:experience-list"),
            {"type": "work"},
        )
        self.assertEqual(typed.status_code, 200)
        self.assertEqual(typed.json()["results"][0]["title"], "Cached work")
        self.assertIsNotNone(cache.get(work_key))
        # typed page-1 must not overwrite the default-page cache
        self.assertEqual(
            cache.get(default_key)["results"][0]["title"],
            "FROM_CACHE",
        )

        page2 = self.client.get(
            reverse("api:experience-list"),
            {"page": 2},
        )
        self.assertEqual(page2.status_code, 200)
        self.assertEqual(
            cache.get(default_key)["results"][0]["title"],
            "FROM_CACHE",
        )

        item.title = "Updated work"
        item.save()
        self.assertIsNone(cache.get(default_key))
        self.assertIsNone(cache.get(work_key))

        refreshed = self.client.get(reverse("api:experience-list"))
        self.assertEqual(
            refreshed.json()["results"][0]["title"],
            "Updated work",
        )

    def test_experience_list_page2_not_cached(self):
        experience_factories.create_experience(title="Only page")

        response = self.client.get(
            reverse("api:experience-list"),
            {"page": 2},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(
            cache.get(experience.cache.experience_list_cache_key()),
        )

    def test_experience_list_pagination_stable_with_tied_order(self):
        """Same display order must not duplicate/skip rows across pages."""
        created = []
        for index in range(8):
            created.append(
                experience_factories.create_experience(
                    title=f"Tied {index}",
                    company="ITMO",
                    experience_type="certification",
                    order=0,
                    start_date=datetime.date(2024, 1, index + 1),
                ),
            )

        page1 = self.client.get(reverse("api:experience-list")).json()
        page2 = self.client.get(
            reverse("api:experience-list"),
            {"page": 2},
        ).json()

        ids1 = [item["id"] for item in page1["results"]]
        ids2 = [item["id"] for item in page2["results"]]
        self.assertEqual(page1["count"], 8)
        self.assertEqual(len(ids1), 6)
        self.assertEqual(len(ids2), 2)
        self.assertEqual(len(ids1) + len(ids2), 8)
        self.assertEqual(set(ids1) & set(ids2), set())
        self.assertEqual(set(ids1) | set(ids2), {item.pk for item in created})

        # Deterministic: newer start_date first within the same order.
        expected = [
            item.pk
            for item in sorted(
                created,
                key=lambda item: (-item.start_date.toordinal(), item.pk),
            )
        ]
        self.assertEqual(ids1 + ids2, expected)

    def test_experience_list_document_save_invalidates_cache(self):
        item = experience_factories.create_experience(title="With docs")
        default_key = experience.cache.experience_list_cache_key()

        self.client.get(reverse("api:experience-list"))
        self.assertIsNotNone(cache.get(default_key))

        experience.models.ExperienceDocument.objects.create(
            experience=item,
            title="Certificate",
            document_file=SimpleUploadedFile(
                "certificate.pdf",
                b"%PDF-1.4 test",
                content_type="application/pdf",
            ),
        )
        self.assertIsNone(cache.get(default_key))

        refreshed = self.client.get(reverse("api:experience-list"))
        self.assertEqual(refreshed.json()["results"][0]["document_count"], 1)

    def test_experience_detail_card_accents(self):
        for accent in ("ordinary", "blue", "red"):
            with self.subTest(card_accent=accent):
                item = experience_factories.create_experience(
                    title=f"Accent {accent}",
                    company="ITMO",
                    card_accent=accent,
                )
                response = self.client.get(
                    reverse("api:experience-detail", kwargs={"pk": item.pk}),
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["card_accent"], accent)

    def test_experience_list_typed_page1_cache_hit(self):
        experience_factories.create_experience(
            title="Typed work",
            experience_type="work",
        )
        work_key = experience.cache.experience_list_cache_key("work")

        response = self.client.get(
            reverse("api:experience-list"),
            {"type": "work"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(cache.get(work_key))

        cached = cache.get(work_key)
        cache.set(
            work_key,
            {
                **cached,
                "results": [{**cached["results"][0], "title": "FROM_CACHE"}],
            },
            experience.cache.EXPERIENCE_LIST_CACHE_TTL,
        )

        cached_response = self.client.get(
            reverse("api:experience-list"),
            {"type": "work"},
        )
        self.assertEqual(
            cached_response.json()["results"][0]["title"],
            "FROM_CACHE",
        )

        # unfiltered page1 uses a different key and must not be poisoned
        all_response = self.client.get(reverse("api:experience-list"))
        self.assertEqual(all_response.status_code, 200)
        self.assertEqual(
            all_response.json()["results"][0]["title"],
            "Typed work",
        )
        self.assertEqual(
            cache.get(work_key)["results"][0]["title"],
            "FROM_CACHE",
        )

    def test_experience_list_skill_m2m_invalidates_cache(self):
        item = experience_factories.create_experience(title="Needs skill")
        skill = experience_factories.create_skill("FastAPI")
        default_key = experience.cache.experience_list_cache_key()

        self.client.get(reverse("api:experience-list"))
        self.assertIsNotNone(cache.get(default_key))

        item.skills.add(skill)
        self.assertIsNone(cache.get(default_key))

        after_add = self.client.get(reverse("api:experience-list"))
        self.assertEqual(
            after_add.json()["results"][0]["skills"][0]["name"],
            "FastAPI",
        )
        self.assertIsNotNone(cache.get(default_key))

        item.skills.remove(skill)
        self.assertIsNone(cache.get(default_key))

        after_remove = self.client.get(reverse("api:experience-list"))
        self.assertEqual(after_remove.json()["results"][0]["skills"], [])

    def test_experience_list_skill_rename_invalidates_cache(self):
        item = experience_factories.create_experience(title="Named skill")
        skill = experience_factories.create_skill("OldName")
        item.skills.add(skill)
        default_key = experience.cache.experience_list_cache_key()

        self.client.get(reverse("api:experience-list"))
        self.assertIsNotNone(cache.get(default_key))

        skill.name = "NewName"
        skill.save()
        self.assertIsNone(cache.get(default_key))

        refreshed = self.client.get(reverse("api:experience-list"))
        self.assertEqual(
            refreshed.json()["results"][0]["skills"][0]["name"],
            "NewName",
        )

    def test_experience_list_document_delete_invalidates_cache(self):
        item = experience_factories.create_experience(title="Doc delete")
        document = experience.models.ExperienceDocument.objects.create(
            experience=item,
            title="Temp",
            document_file=SimpleUploadedFile(
                "temp.pdf",
                b"%PDF-1.4 test",
                content_type="application/pdf",
            ),
        )
        default_key = experience.cache.experience_list_cache_key()

        self.client.get(reverse("api:experience-list"))
        self.assertIsNotNone(cache.get(default_key))
        self.assertEqual(
            self.client.get(reverse("api:experience-list")).json()["results"][
                0
            ]["document_count"],
            1,
        )

        document.delete()
        self.assertIsNone(cache.get(default_key))

        refreshed = self.client.get(reverse("api:experience-list"))
        self.assertEqual(refreshed.json()["results"][0]["document_count"], 0)
