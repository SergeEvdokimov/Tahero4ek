__all__ = ["ChessAdminDisplayTests"]

import datetime

import django.contrib.admin
from django.contrib.auth.models import AnonymousUser
import django.test
from django.test import RequestFactory

import chess.admin
import chess.models
import chess.tests.factories as factories


class ChessAdminDisplayTests(django.test.TestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def test_chess_rating_admin_displays(self):
        rating = factories.create_chess_rating(
            rating=2450,
            win_rate=55.5,
            platform="lichess",
            time_control="blitz",
        )
        admin = chess.admin.ChessRatingAdmin(
            chess.models.ChessRating,
            django.contrib.admin.site,
        )
        self.assertEqual(
            admin.platform_display(rating),
            rating.get_platform_display(),
        )
        self.assertEqual(
            admin.time_control_display(rating),
            rating.get_time_control_display(),
        )
        html = admin.rating_display(rating)
        self.assertIn("2450", html)
        self.assertIn("#ff6b6b", html)
        self.assertEqual(admin.win_rate_display(rating), "55.5%")

        rating.win_rate = None
        self.assertEqual(admin.win_rate_display(rating), "-")

        beginner = factories.create_chess_rating(
            rating=1000,
            platform="chesscom",
            time_control="bullet",
        )
        self.assertIn("#dfe6e9", admin.rating_display(beginner))

    def test_chess_puzzle_admin_displays(self):
        puzzle = factories.create_chess_puzzle(
            puzzle_rating=2100,
            success_rate=80.0,
        )
        admin = chess.admin.ChessPuzzleAdmin(
            chess.models.ChessPuzzle,
            django.contrib.admin.site,
        )
        self.assertEqual(
            admin.platform_display(puzzle),
            puzzle.get_platform_display(),
        )
        self.assertIn("2100", admin.puzzle_rating_display(puzzle))
        self.assertEqual(admin.success_rate_display(puzzle), "80.0%")
        puzzle.success_rate = None
        self.assertEqual(admin.success_rate_display(puzzle), "-")

    def test_special_game_admin_displays(self):
        game = factories.create_special_game(result="win", platform="lichess")
        admin = chess.admin.SpecialGameAdmin(
            chess.models.SpecialGame,
            django.contrib.admin.site,
        )
        self.assertEqual(
            admin.platform_display(game),
            game.get_platform_display(),
        )
        self.assertEqual(
            admin.time_control_display(game),
            game.get_time_control_display(),
        )
        self.assertIn("badge bg-success", admin.result_display(game))

    def test_admin_changeform_forces_ready_to_publish(self):
        from django.contrib.auth.models import User
        from django.test import RequestFactory

        staff = User.objects.create_user(
            username="game_admin",
            password="pass12345",
            is_staff=True,
        )
        game = factories.create_special_game(
            ready_to_publish=False,
            description="Уже есть текст",
            slug="admin-publish",
        )
        admin = chess.admin.SpecialGameAdmin(
            chess.models.SpecialGame,
            django.contrib.admin.site,
        )
        request = RequestFactory().post("/admin/")
        request.user = staff

        class _ChangeForm:
            fields = {
                chess.models.SpecialGame.title.field.name: object(),
                chess.models.SpecialGame.ready_to_publish.field.name: object(),
            }

        admin.save_model(request, game, _ChangeForm(), change=True)
        game.refresh_from_db()
        self.assertTrue(game.ready_to_publish)

    def test_admin_changelist_does_not_force_publish(self):
        from django.contrib.auth.models import User
        from django.test import RequestFactory

        staff = User.objects.create_user(
            username="game_list_admin",
            password="pass12345",
            is_staff=True,
        )
        game = factories.create_special_game(
            ready_to_publish=False,
            description="Уже есть текст",
            slug="admin-list-publish",
        )
        admin = chess.admin.SpecialGameAdmin(
            chess.models.SpecialGame,
            django.contrib.admin.site,
        )
        request = RequestFactory().post("/admin/")
        request.user = staff

        class _ListForm:
            fields = {
                chess.models.SpecialGame.ready_to_publish.field.name: object(),
            }

        admin.save_model(request, game, _ListForm(), change=True)
        game.refresh_from_db()
        self.assertFalse(game.ready_to_publish)

    def test_admin_empty_description_enqueues_gigachat(self):
        from unittest import mock

        from django.contrib.auth.models import User
        from django.test import RequestFactory

        staff = User.objects.create_user(
            username="game_ai_admin",
            password="pass12345",
            is_staff=True,
        )
        game = factories.create_special_game(
            description="",
            slug="admin-ai-desc",
        )
        admin = chess.admin.SpecialGameAdmin(
            chess.models.SpecialGame,
            django.contrib.admin.site,
        )
        request = RequestFactory().post("/admin/")
        request.user = staff

        class _ChangeForm:
            fields = {
                chess.models.SpecialGame.title.field.name: object(),
                chess.models.SpecialGame.ready_to_publish.field.name: object(),
            }

        with (
            mock.patch(
                "chess.tasks.schedule_description_generation",
                return_value=True,
            ) as sched_mock,
            mock.patch(
                "chess.description_quota.notify_ai_description_enqueued",
            ),
            mock.patch(
                "django.contrib.messages.info",
            ),
            mock.patch(
                "django.contrib.messages.error",
            ),
        ):
            admin.save_model(request, game, _ChangeForm(), change=True)

        sched_mock.assert_called_once()
        self.assertTrue(game.ready_to_publish)

    def test_admin_existing_description_does_not_enqueue(self):
        from unittest import mock

        from django.contrib.auth.models import User
        from django.test import RequestFactory

        staff = User.objects.create_user(
            username="game_ai_skip",
            password="pass12345",
            is_staff=True,
        )
        game = factories.create_special_game(
            description="Уже написано вручную",
            slug="admin-ai-skip",
        )
        admin = chess.admin.SpecialGameAdmin(
            chess.models.SpecialGame,
            django.contrib.admin.site,
        )
        request = RequestFactory().post("/admin/")
        request.user = staff

        class _ChangeForm:
            fields = {
                chess.models.SpecialGame.title.field.name: object(),
                chess.models.SpecialGame.ready_to_publish.field.name: object(),
                chess.models.SpecialGame.description.field.name: object(),
            }
            cleaned_data = {
                "description": "Уже написано вручную",
            }

        with mock.patch(
            "chess.tasks.schedule_description_generation",
        ) as sched_mock:
            admin.save_model(request, game, _ChangeForm(), change=True)

        sched_mock.assert_not_called()

    def test_admin_cleared_description_enqueues_gigachat(self):
        from unittest import mock

        from django.contrib.auth.models import User
        from django.test import RequestFactory

        staff = User.objects.create_user(
            username="game_ai_cleared",
            password="pass12345",
            is_staff=True,
        )
        game = factories.create_special_game(
            description="Старый текст в базе",
            slug="admin-ai-cleared",
        )
        admin = chess.admin.SpecialGameAdmin(
            chess.models.SpecialGame,
            django.contrib.admin.site,
        )
        request = RequestFactory().post("/admin/")
        request.user = staff

        class _ChangeForm:
            fields = {
                chess.models.SpecialGame.title.field.name: object(),
                chess.models.SpecialGame.ready_to_publish.field.name: object(),
                chess.models.SpecialGame.description.field.name: object(),
            }
            cleaned_data = {"description": "   "}

        with (
            mock.patch(
                "chess.tasks.schedule_description_generation",
                return_value=True,
            ) as sched_mock,
            mock.patch(
                "chess.description_quota.notify_ai_description_enqueued",
            ),
            mock.patch("django.contrib.messages.info"),
        ):
            admin.save_model(request, game, _ChangeForm(), change=True)

        sched_mock.assert_called_once()

    def test_admin_pending_description_does_not_enqueue(self):
        from unittest import mock

        from django.contrib.auth.models import User
        from django.test import RequestFactory

        staff = User.objects.create_user(
            username="game_ai_pending",
            password="pass12345",
            is_staff=True,
        )
        game = factories.create_special_game(
            description="",
            slug="admin-ai-pending",
            description_status=(
                chess.models.SpecialGame.DescriptionStatus.PENDING
            ),
        )
        admin = chess.admin.SpecialGameAdmin(
            chess.models.SpecialGame,
            django.contrib.admin.site,
        )
        request = RequestFactory().post("/admin/")
        request.user = staff

        class _ChangeForm:
            fields = {
                chess.models.SpecialGame.title.field.name: object(),
                chess.models.SpecialGame.ready_to_publish.field.name: object(),
            }

        with mock.patch(
            "chess.tasks.schedule_description_generation",
        ) as sched_mock:
            admin.save_model(request, game, _ChangeForm(), change=True)

        sched_mock.assert_not_called()

    def test_description_help_text_mentions_gigachat_queue(self):
        help_text = chess.models.SpecialGame._meta.get_field(
            "description",
        ).help_text
        self.assertIn("GigaChat", help_text)
        self.assertIn("не перезаписывается", help_text)

    def test_special_game_result_display_variants(self):
        admin = chess.admin.SpecialGameAdmin(
            chess.models.SpecialGame,
            django.contrib.admin.site,
        )
        loss = factories.create_special_game(result="loss", slug="admin-loss")
        draw = factories.create_special_game(result="draw", slug="admin-draw")
        self.assertIn("badge bg-danger", admin.result_display(loss))
        self.assertIn("badge bg-warning", admin.result_display(draw))
        loss.result = "unknown"
        self.assertIn("badge bg-secondary", admin.result_display(loss))

    def test_rating_history_admin_displays_and_readonly(self):
        history = factories.create_rating_history(
            event_type="tournament",
            date=datetime.date(2024, 1, 1),
        )
        admin = chess.admin.RatingHistoryAdmin(
            chess.models.RatingHistory,
            django.contrib.admin.site,
        )
        self.assertEqual(
            admin.platform_display(history),
            history.get_platform_display(),
        )
        self.assertEqual(
            admin.rating_type_display(history),
            history.get_rating_type_display(),
        )
        self.assertEqual(
            admin.event_type_display(history),
            history.get_type_display,
        )

        request = self.factory.get("/admin/")
        request.user = AnonymousUser()
        self.assertEqual(
            admin.get_readonly_fields(request, obj=None),
            list(admin.readonly_fields),
        )
        readonly = admin.get_readonly_fields(request, obj=history)
        self.assertIn(chess.models.RatingHistory.date.field.name, readonly)
        self.assertIn(chess.models.RatingHistory.event.field.name, readonly)
