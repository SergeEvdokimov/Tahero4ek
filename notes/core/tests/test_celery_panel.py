__all__ = [
    "CeleryPanelAccessTests",
    "CeleryPanelBackendTests",
    "CeleryPanelDisplayTests",
    "CeleryPanelHelpersTests",
]

import json
from types import SimpleNamespace

from django.conf import settings
from django.contrib.auth.models import User
from django.template import Context, Template
from django.test import override_settings, TestCase
from django.urls import reverse
from django_celery_results.models import TaskResult

import chess.tests.factories as factories
import core.celery_panel
import core.templatetags.celery_panel_tags as celery_panel_tags
import core.test_utils
from notes.celery import app as celery_app

_TEST_AUTH_BACKENDS = ["django.contrib.auth.backends.ModelBackend"]


@override_settings(AUTHENTICATION_BACKENDS=_TEST_AUTH_BACKENDS)
class CeleryPanelAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff_user = User.objects.create_user(
            username="celery_staff",
            password="pass12345",
            is_staff=True,
        )

    def test_guest_is_redirected(self):
        response = self.client.get("/admin/dj-celery-panel/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/account/login/", response["Location"])

    def test_staff_without_otp_is_redirected(self):
        self.client.login(username="celery_staff", password="pass12345")
        response = self.client.get("/admin/dj-celery-panel/")
        self.assertEqual(response.status_code, 302)

    def test_verified_staff_can_open_overview(self):
        core.test_utils.otp_login_client(self.client, self.staff_user)
        response = self.client.get(reverse("dj_celery_panel:index"))
        self.assertEqual(response.status_code, 200, response.content)
        self.assertContains(response, "Celery")

    def test_control_room_placeholder_is_unregistered(self):
        from django.contrib import admin
        from dj_celery_panel.models import CeleryPanelPlaceholder
        from dj_control_room_base.models import BasePanelPlaceholder
        from django_celery_results.models import GroupResult, TaskResult

        self.assertFalse(admin.site.is_registered(BasePanelPlaceholder))
        self.assertFalse(admin.site.is_registered(TaskResult))
        self.assertFalse(admin.site.is_registered(GroupResult))
        self.assertTrue(admin.site.is_registered(CeleryPanelPlaceholder))

    def test_control_room_placeholder_url_is_gone(self):
        core.test_utils.otp_login_client(self.client, self.staff_user)
        response = self.client.get(
            "/admin/dj_control_room_base/basepanelplaceholder/",
        )
        self.assertEqual(response.status_code, 404)

    def test_celery_results_admin_is_hidden(self):
        core.test_utils.otp_login_client(self.client, self.staff_user)
        response = self.client.get("/admin/django_celery_results/taskresult/")
        self.assertEqual(response.status_code, 404)

    def test_control_room_namespace_resolves(self):
        core.test_utils.otp_login_client(self.client, self.staff_user)
        response = self.client.get(reverse("dj_control_room_base:index"))
        self.assertEqual(response.status_code, 200, response.content)


@override_settings(AUTHENTICATION_BACKENDS=_TEST_AUTH_BACKENDS)
class CeleryPanelDisplayTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff_user = User.objects.create_user(
            username="celery_display_staff",
            password="pass12345",
            is_staff=True,
        )

    def test_parse_jsonish_handles_nested_strings(self):
        self.assertEqual(core.celery_panel.parse_jsonish("[42]"), [42])
        self.assertEqual(
            core.celery_panel.parse_jsonish('"[42]"'),
            [42],
        )
        self.assertEqual(
            core.celery_panel.parse_jsonish('{"quota_user_id": 7}'),
            {"quota_user_id": 7},
        )

    def test_enrich_task_uses_game_title(self):
        game = factories.create_special_game(
            title="Французская vs kire",
            slug="french-vs-kire",
            description="Короткий текст описания.",
        )
        task = core.celery_panel.enrich_task(
            {
                "id": "abcdef12-3456-7890",
                "name": "chess.tasks.generate_game_description",
                "status": "SUCCESS",
                "worker": "celery@deadbeef",
                "args": json.dumps([game.pk]),
                "kwargs": json.dumps({"quota_user_id": 1}),
                "result": None,
            },
            games={game.pk: game},
        )
        self.assertEqual(task["display_name"], "GigaChat: описание партии")
        self.assertIn("Французская vs kire", task["subject"])
        self.assertEqual(task["status_label"], "Готово")
        self.assertEqual(task["worker_label"], "воркер")
        self.assertIn("Короткий текст", task["result_summary"])
        self.assertEqual(task["short_id"], "abcdef12")

    def test_tasks_page_shows_human_labels(self):
        game = factories.create_special_game(
            title="Партия для панели",
            slug="panel-game",
            description="AI текст",
        )
        TaskResult.objects.create(
            task_id="11111111-2222-3333-4444-555555555555",
            task_name="chess.tasks.generate_game_description",
            status="SUCCESS",
            task_args=json.dumps([game.pk]),
            task_kwargs=json.dumps({"quota_user_id": 1}),
            content_type="application/json",
            content_encoding="utf-8",
            worker="celery@abc123",
        )
        core.test_utils.otp_login_client(self.client, self.staff_user)
        response = self.client.get(reverse("dj_celery_panel:tasks"))
        self.assertEqual(response.status_code, 200, response.content)
        self.assertContains(response, "GigaChat: описание партии")
        self.assertContains(response, "Партия для панели")
        self.assertContains(response, "Готово")
        self.assertContains(response, "11111111")
        html = response.content.decode()
        self.assertIn("<strong>GigaChat: описание партии</strong>", html)
        self.assertNotIn(
            "<strong>chess.tasks.generate_game_description</strong>",
            html,
        )

    def test_task_detail_shows_human_labels(self):
        game = factories.create_special_game(
            title="Деталь задачи",
            slug="detail-game",
            description="Текст описания",
        )
        TaskResult.objects.create(
            task_id="aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
            task_name="chess.tasks.generate_game_description",
            status="FAILURE",
            task_args=json.dumps([game.pk]),
            task_kwargs=json.dumps({}),
            content_type="application/json",
            content_encoding="utf-8",
            worker="worker@notes",
            result="SSL error",
        )
        core.test_utils.otp_login_client(self.client, self.staff_user)
        response = self.client.get(
            reverse(
                "dj_celery_panel:task_detail",
                args=["aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"],
            ),
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertContains(response, "GigaChat: описание партии")
        self.assertContains(response, "Деталь задачи")
        self.assertContains(response, "Ошибка")
        self.assertContains(response, "worker@notes")
        self.assertContains(response, "SSL error")

    def test_overview_shows_task_label(self):
        core.test_utils.otp_login_client(self.client, self.staff_user)
        response = self.client.get(reverse("dj_celery_panel:index"))
        self.assertEqual(response.status_code, 200, response.content)
        self.assertContains(response, "GigaChat: описание партии")
        self.assertContains(response, "chess.tasks.generate_game_description")

    def test_tasks_page_links_to_game_admin(self):
        game = factories.create_special_game(
            title="Ссылка в админку",
            slug="admin-link-game",
            description="Текст",
        )
        TaskResult.objects.create(
            task_id="99999999-aaaa-bbbb-cccc-dddddddddddd",
            task_name="chess.tasks.generate_game_description",
            status="SUCCESS",
            task_args=json.dumps([game.pk]),
            task_kwargs="{}",
            content_type="application/json",
            content_encoding="utf-8",
        )
        core.test_utils.otp_login_client(self.client, self.staff_user)
        response = self.client.get(reverse("dj_celery_panel:tasks"))
        self.assertContains(
            response,
            reverse("admin:chess_specialgame_change", args=[game.pk]),
        )

    def test_settings_use_human_tasks_backend(self):
        self.assertEqual(
            settings.DJ_CELERY_PANEL_SETTINGS["tasks_backend"],
            "core.celery_panel.HumanCeleryTasksBackend",
        )


class CeleryPanelHelpersTests(TestCase):
    def test_parse_jsonish_empty_and_passthrough(self):
        self.assertIsNone(core.celery_panel.parse_jsonish(None))
        self.assertIsNone(core.celery_panel.parse_jsonish(""))
        self.assertIsNone(core.celery_panel.parse_jsonish("null"))
        self.assertEqual(core.celery_panel.parse_jsonish([3]), [3])
        self.assertEqual(
            core.celery_panel.parse_jsonish("not-json"),
            "not-json",
        )
        self.assertEqual(
            core.celery_panel.parse_jsonish("(1, 2)"),
            (1, 2),
        )

    def test_task_and_status_labels(self):
        self.assertEqual(
            core.celery_panel.task_display_name(""),
            "Неизвестная задача",
        )
        self.assertEqual(
            core.celery_panel.task_display_name(None),
            "Неизвестная задача",
        )
        self.assertEqual(
            core.celery_panel.task_display_name("pkg.unknown_task"),
            "unknown_task",
        )
        self.assertEqual(
            core.celery_panel.task_display_name("celery.backend_cleanup"),
            "Очистка старых результатов Celery",
        )
        self.assertEqual(core.celery_panel.status_display_name(""), "—")
        self.assertEqual(
            core.celery_panel.status_display_name("weird"),
            "weird",
        )
        self.assertEqual(
            core.celery_panel.status_display_name("pending"),
            "В очереди",
        )

    def test_celery_task_label_filter(self):
        self.assertEqual(
            celery_panel_tags.celery_task_label(
                "chess.tasks.generate_game_description",
            ),
            "GigaChat: описание партии",
        )
        html = Template(
            "{% load celery_panel_tags %}" "{{ name|celery_task_label }}",
        ).render(
            Context({"name": "celery.backend_cleanup"}),
        )
        self.assertEqual(html, "Очистка старых результатов Celery")

    def test_enrich_reads_game_id_from_kwargs(self):
        game = factories.create_special_game(
            title="Через kwargs",
            slug="via-kwargs",
            description="",
        )
        task = core.celery_panel.enrich_task(
            {
                "id": "abcd",
                "name": "chess.tasks.generate_game_description",
                "status": "SUCCESS",
                "args": json.dumps(["not-an-id"]),
                "kwargs": json.dumps({"game_id": game.pk}),
            },
            games={game.pk: game},
        )
        self.assertIn("Через kwargs", task["subject"])
        self.assertEqual(task["result_summary"], "Выполнено")
        self.assertEqual(task["game_admin_id"], game.pk)

    def test_enrich_missing_game_and_empty_worker(self):
        task = core.celery_panel.enrich_task(
            {
                "id": None,
                "name": "",
                "status": "REVOKED",
                "worker": "  ",
                "args": json.dumps([404]),
                "kwargs": "[1, 2]",
            },
        )
        self.assertEqual(task["display_name"], "Неизвестная задача")
        self.assertEqual(task["subject"], "Игра #404")
        self.assertEqual(task["worker_label"], "—")
        self.assertEqual(task["result_summary"], "")
        self.assertEqual(task["short_id"], "")
        self.assertNotIn("game_admin_id", task)

    def test_result_summary_failure_and_pending(self):
        failed = SimpleNamespace(
            pk=1,
            title="Fail",
            slug="fail",
            description="",
            description_error="quota exceeded",
        )
        long_game = SimpleNamespace(
            pk=2,
            title="Long",
            slug="",
            description="я" * 200,
            description_error="",
        )
        failure = core.celery_panel.enrich_task(
            {
                "id": "f1",
                "name": "chess.tasks.generate_game_description",
                "status": "FAILURE",
                "args": [1],
                "result": "ignored because description_error",
            },
            games={1: failed},
        )
        self.assertEqual(failure["result_summary"], "quota exceeded")
        bare_failure = core.celery_panel.enrich_task(
            {
                "id": "f2",
                "status": "FAILURE",
                "args": [],
                "kwargs": {},
            },
        )
        self.assertEqual(
            bare_failure["result_summary"],
            "Задача завершилась с ошибкой",
        )
        pending = core.celery_panel.enrich_task(
            {"id": "p1", "status": "STARTED", "args": []},
        )
        self.assertEqual(pending["result_summary"], "Ещё нет результата")
        truncated = core.celery_panel.enrich_task(
            {"id": "ok", "status": "SUCCESS", "args": [2]},
            games={2: long_game},
        )
        self.assertTrue(truncated["result_summary"].endswith("…"))
        self.assertEqual(len(truncated["result_summary"]), 138)
        self.assertEqual(truncated["subject"], "Long")

    def test_game_id_from_invalid_kwargs(self):
        task = core.celery_panel.enrich_task(
            {
                "id": "x",
                "status": "SUCCESS",
                "args": "[]",
                "kwargs": json.dumps({"game_id": "nope"}),
                "worker": "worker@notes",
            },
        )
        self.assertEqual(task["subject"], "")
        self.assertEqual(task["worker_label"], "worker@notes")
        self.assertEqual(task["result_summary"], "Выполнено")


class CeleryPanelBackendTests(TestCase):
    def setUp(self):
        self.backend = core.celery_panel.HumanCeleryTasksBackend(celery_app)

    def test_get_tasks_enriches_from_database(self):
        game = factories.create_special_game(
            title="Из бэкенда",
            slug="from-backend",
            description="Готовый текст",
        )
        TaskResult.objects.create(
            task_id="backend-task-1",
            task_name="chess.tasks.generate_game_description",
            status="SUCCESS",
            task_args="[]",
            task_kwargs=repr({"game_id": game.pk}),
            content_type="application/json",
            content_encoding="utf-8",
            worker="celery@cafe",
        )
        page = self.backend.get_tasks()
        self.assertEqual(page.total_count, 1)
        task = page.tasks[0]
        self.assertEqual(task["display_name"], "GigaChat: описание партии")
        self.assertIn("Из бэкенда", task["subject"])
        self.assertEqual(task["status_label"], "Готово")
        self.assertEqual(task["worker_label"], "воркер")
        self.assertEqual(task["game_admin_id"], game.pk)

    def test_get_task_detail_missing_and_found(self):
        missing = self.backend.get_task_detail("no-such-task")
        self.assertIsNone(missing.task)

        TaskResult.objects.create(
            task_id="detail-task-1",
            task_name="pkg.other_task",
            status="RETRY",
            task_args="not-json",
            task_kwargs="[1]",
            content_type="application/json",
            content_encoding="utf-8",
        )
        detail = self.backend.get_task_detail("detail-task-1")
        self.assertIsNotNone(detail.task)
        self.assertEqual(detail.task["display_name"], "other_task")
        self.assertEqual(detail.task["status_label"], "Повтор")
        self.assertEqual(detail.task["result_summary"], "Ещё нет результата")
        self.assertNotIn("game_admin_id", detail.task)
