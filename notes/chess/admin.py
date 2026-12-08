__all__ = [
    "ChessRatingAdmin",
    "ChessPuzzleAdmin",
    "SpecialGameAdmin",
    "RatingHistoryAdmin",
]

import django.contrib.admin
import django.contrib.messages
import django.core.exceptions
import django.http
import django.urls
import django.utils.html

import chess.description_quota
import chess.lichess_ratings
import chess.models
import chess.tasks


@django.contrib.admin.register(chess.models.ChessRating)
class ChessRatingAdmin(django.contrib.admin.ModelAdmin):
    change_list_template = "admin/chess/chessrating/change_list.html"

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            django.urls.path(
                "sync-lichess/",
                self.admin_site.admin_view(self.sync_lichess_view),
                name="chess_chessrating_sync_lichess",
            ),
        ]
        return custom_urls + urls

    def sync_lichess_view(self, request):
        changelist_url = django.urls.reverse(
            "admin:chess_chessrating_changelist",
        )

        if request.method != "POST":
            return django.http.HttpResponseRedirect(changelist_url)

        if not self.has_change_permission(request):
            raise django.core.exceptions.PermissionDenied

        try:
            result = chess.lichess_ratings.sync_lichess_ratings()
        except chess.lichess_ratings.LichessRatingSyncError as exc:
            self.message_user(
                request,
                f"Не удалось обновить Lichess: {exc.message}",
                level=django.contrib.messages.ERROR,
            )
            return django.http.HttpResponseRedirect(changelist_url)

        changed = sum(1 for item in result.ratings if item.changed)
        if result.puzzle_changed:
            changed += 1

        if changed:
            message = f"Рейтинги Lichess обновлены. Изменений: {changed}."
        else:
            message = "Рейтинги Lichess уже актуальны."

        self.message_user(
            request,
            message,
            level=django.contrib.messages.SUCCESS,
        )
        return django.http.HttpResponseRedirect(changelist_url)

    readonly_fields = [
        chess.models.ChessRating.platform.field.name,
        chess.models.ChessRating.time_control.field.name,
        chess.models.ChessRating.last_updated.field.name,
    ]

    fieldsets = [
        (
            None,
            {
                "fields": [
                    chess.models.ChessRating.platform.field.name,
                    chess.models.ChessRating.time_control.field.name,
                    chess.models.ChessRating.rating.field.name,
                    chess.models.ChessRating.peak_rating.field.name,
                    chess.models.ChessRating.games_played.field.name,
                    chess.models.ChessRating.win_rate.field.name,
                    chess.models.ChessRating.is_active.field.name,
                    chess.models.ChessRating.last_updated.field.name,
                ],
                "description": (
                    "При изменении поля «Рейтинг» автоматически добавляется "
                    "новая запись в «Историю рейтингов». Существующие записи "
                    "истории не перезаписываются."
                ),
            },
        ),
    ]

    def platform_display(self, obj):
        return obj.get_platform_display()

    platform_display.short_description = "Платформа"

    def time_control_display(self, obj):
        return obj.get_time_control_display()

    time_control_display.short_description = "Контроль времени"

    def rating_display(self, obj):
        color = {
            "grandmaster": "#ff6b6b",
            "international-master": "#4ecdc4",
            "expert": "#45b7d1",
            "advanced": "#96ceb4",
            "intermediate": "#ffeaa7",
            "beginner": "#dfe6e9",
        }.get(obj.rating_class, "#dfe6e9")

        return django.utils.html.format_html(
            '<span style="font-weight: bold; color: {};">{}</span>',
            color,
            obj.rating,
        )

    rating_display.short_description = "Рейтинг"

    def win_rate_display(self, obj):
        if obj.win_rate:
            return f"{obj.win_rate:.1f}%"

        return "-"

    win_rate_display.short_description = "Процент побед"

    list_display = [
        platform_display.__name__,
        time_control_display.__name__,
        rating_display.__name__,
        chess.models.ChessRating.games_played.field.name,
        win_rate_display.__name__,
        chess.models.ChessRating.is_active.field.name,
        chess.models.ChessRating.last_updated.field.name,
    ]
    list_filter = [
        chess.models.ChessRating.platform.field.name,
        chess.models.ChessRating.time_control.field.name,
        chess.models.ChessRating.is_active.field.name,
    ]
    list_editable = [chess.models.ChessRating.is_active.field.name]
    search_fields = [
        chess.models.ChessRating.platform.field.name,
        chess.models.ChessRating.time_control.field.name,
    ]
    ordering = [
        chess.models.ChessRating.platform.field.name,
        chess.models.ChessRating.time_control.field.name,
    ]


@django.contrib.admin.register(chess.models.ChessPuzzle)
class ChessPuzzleAdmin(django.contrib.admin.ModelAdmin):
    def platform_display(self, obj):
        return obj.get_platform_display()

    platform_display.short_description = "Платформа"

    def puzzle_rating_display(self, obj):
        return django.utils.html.format_html(
            '<span style="font-weight: bold; color: #4ecdc4;">{}</span>',
            obj.puzzle_rating,
        )

    puzzle_rating_display.short_description = "Рейтинг в пазлах"

    def success_rate_display(self, obj):
        if obj.success_rate:
            return f"{obj.success_rate:.1f}%"

        return "-"

    success_rate_display.short_description = "Процент успеха"

    list_display = [
        platform_display.__name__,
        puzzle_rating_display.__name__,
        chess.models.ChessPuzzle.puzzles_solved.field.name,
        success_rate_display.__name__,
        chess.models.ChessPuzzle.last_updated.field.name,
    ]
    list_filter = ["platform"]
    search_fields = ["platform"]
    ordering = ["platform"]


@django.contrib.admin.register(chess.models.SpecialGame)
class SpecialGameAdmin(django.contrib.admin.ModelAdmin):
    def platform_display(self, obj):
        return obj.get_platform_display()

    platform_display.short_description = "Платформа"

    def time_control_display(self, obj):
        return obj.get_time_control_display()

    time_control_display.short_description = "Контроль времени"

    def result_display(self, obj):
        colors = {"win": "success", "loss": "danger", "draw": "warning"}
        color = colors.get(obj.result, "secondary")
        return django.utils.html.format_html(
            '<span class="badge bg-{}">{}</span>',
            color,
            obj.get_result_display(),
        )

    result_display.short_description = "Результат"

    list_display = [
        chess.models.SpecialGame.title.field.name,
        chess.models.SpecialGame.date_played.field.name,
        chess.models.SpecialGame.opponent.field.name,
        platform_display.__name__,
        time_control_display.__name__,
        result_display.__name__,
        chess.models.SpecialGame.my_rating.field.name,
        chess.models.SpecialGame.rating_delta.field.name,
        chess.models.SpecialGame.ready_to_publish.field.name,
        chess.models.SpecialGame.is_featured.field.name,
        chess.models.SpecialGame.show_on_home.field.name,
        chess.models.SpecialGame.order.field.name,
    ]
    list_filter = [
        chess.models.SpecialGame.platform.field.name,
        chess.models.SpecialGame.time_control.field.name,
        chess.models.SpecialGame.result.field.name,
        chess.models.SpecialGame.ready_to_publish.field.name,
        chess.models.SpecialGame.is_featured.field.name,
        chess.models.SpecialGame.show_on_home.field.name,
    ]
    search_fields = [
        chess.models.SpecialGame.title.field.name,
        chess.models.SpecialGame.opponent.field.name,
        chess.models.SpecialGame.opening.field.name,
        chess.models.SpecialGame.description.field.name,
        chess.models.SpecialGame.lichess_id.field.name,
    ]
    list_editable = [
        chess.models.SpecialGame.ready_to_publish.field.name,
        chess.models.SpecialGame.is_featured.field.name,
        chess.models.SpecialGame.show_on_home.field.name,
        chess.models.SpecialGame.order.field.name,
    ]
    prepopulated_fields = {"slug": [chess.models.SpecialGame.title.field.name]}
    readonly_fields = [
        chess.models.SpecialGame.description_status.field.name,
        chess.models.SpecialGame.description_error.field.name,
        chess.models.SpecialGame.created_at.field.name,
        chess.models.SpecialGame.updated_at.field.name,
    ]

    fieldsets = [
        (
            "Основная информация",
            {
                "fields": [
                    chess.models.SpecialGame.title.field.name,
                    chess.models.SpecialGame.slug.field.name,
                    chess.models.SpecialGame.date_played.field.name,
                    chess.models.SpecialGame.opponent.field.name,
                    chess.models.SpecialGame.opponent_rating.field.name,
                    chess.models.SpecialGame.my_rating.field.name,
                    chess.models.SpecialGame.rating_delta.field.name,
                    chess.models.SpecialGame.result.field.name,
                    chess.models.SpecialGame.game_url.field.name,
                    chess.models.SpecialGame.lichess_id.field.name,
                ],
            },
        ),
        (
            "Платформа и партия",
            {
                "fields": [
                    chess.models.SpecialGame.platform.field.name,
                    chess.models.SpecialGame.time_control.field.name,
                    chess.models.SpecialGame.opening.field.name,
                    chess.models.SpecialGame.moves.field.name,
                    chess.models.SpecialGame.my_accuracy.field.name,
                    chess.models.SpecialGame.opponent_accuracy.field.name,
                ],
            },
        ),
        (
            "Описание и медиа",
            {
                "description": (
                    "GigaChat вызывается только если описание пустое. "
                    "При сохранении партии с текстом генерация не "
                    "запускается повторно."
                ),
                "fields": [
                    chess.models.SpecialGame.description.field.name,
                    chess.models.SpecialGame.description_status.field.name,
                    chess.models.SpecialGame.description_error.field.name,
                    chess.models.SpecialGame.pgn.field.name,
                    chess.models.SpecialGame.main_image.field.name,
                    chess.models.SpecialGame.board_thumb.field.name,
                ],
            },
        ),
        (
            "Отображение",
            {
                "fields": [
                    chess.models.SpecialGame.ready_to_publish.field.name,
                    chess.models.SpecialGame.is_featured.field.name,
                    chess.models.SpecialGame.show_on_home.field.name,
                    chess.models.SpecialGame.order.field.name,
                ],
            },
        ),
        (
            "Системная информация",
            {
                "fields": [
                    chess.models.SpecialGame.created_at.field.name,
                    chess.models.SpecialGame.updated_at.field.name,
                ],
                "classes": ["collapse"],
            },
        ),
    ]

    def get_changeform_initial_data(self, request):
        initial = super().get_changeform_initial_data(request)
        initial[chess.models.SpecialGame.ready_to_publish.field.name] = True
        return initial

    def save_model(self, request, obj, form, change):
        is_full_form = (
            chess.models.SpecialGame.title.field.name in form.fields
            and chess.models.SpecialGame.ready_to_publish.field.name
            in form.fields
        )
        if is_full_form:
            obj.ready_to_publish = True

        super().save_model(request, obj, form, change)

        if not is_full_form:
            return

        self._enqueue_gigachat_if_description_empty(request, obj, form)

    def _submitted_description(self, obj, form):
        cleaned = getattr(form, "cleaned_data", None) or {}
        if "description" in cleaned:
            return (cleaned.get("description") or "").strip()

        return (obj.description or "").strip()

    def _enqueue_gigachat_if_description_empty(self, request, obj, form):
        if self._submitted_description(obj, form):
            return

        pending = chess.models.SpecialGame.DescriptionStatus.PENDING
        running = chess.models.SpecialGame.DescriptionStatus.RUNNING
        if obj.description_status in {pending, running}:
            return

        try:
            quotas = chess.description_quota.reserve_ai_description_quota(
                request.user,
            )
        except chess.description_quota.AiDescriptionQuotaExceeded as exc:
            django.contrib.messages.error(request, exc.message)
            return

        if chess.tasks.schedule_description_generation(
            obj,
            quota_user_id=request.user.pk,
        ):
            chess.description_quota.notify_ai_description_enqueued(
                request,
                obj,
                quotas=quotas,
            )
            django.contrib.messages.info(
                request,
                "Описание пустое — поставлено в очередь GigaChat.",
            )


@django.contrib.admin.register(chess.models.RatingHistory)
class RatingHistoryAdmin(django.contrib.admin.ModelAdmin):
    def platform_display(self, obj):
        return obj.get_platform_display()

    platform_display.short_description = "Платформа"

    def rating_type_display(self, obj):
        return obj.get_rating_type_display()

    rating_type_display.short_description = "Тип рейтинга"

    def event_type_display(self, obj):
        return obj.get_type_display

    event_type_display.short_description = "Тип события"

    list_display = [
        chess.models.RatingHistory.date.field.name,
        platform_display.__name__,
        rating_type_display.__name__,
        chess.models.RatingHistory.rating.field.name,
        event_type_display.__name__,
        chess.models.RatingHistory.event.field.name,
        chess.models.RatingHistory.games_played.field.name,
    ]
    list_filter = [
        chess.models.RatingHistory.platform.field.name,
        chess.models.RatingHistory.rating_type.field.name,
        chess.models.RatingHistory.event_type.field.name,
        chess.models.RatingHistory.date.field.name,
    ]
    search_fields = [
        chess.models.RatingHistory.event.field.name,
        chess.models.RatingHistory.notes.field.name,
    ]
    date_hierarchy = chess.models.RatingHistory.date.field.name
    ordering = [f"-{chess.models.RatingHistory.created_at.field.name}"]

    readonly_fields = [
        chess.models.RatingHistory.created_at.field.name,
    ]

    def get_readonly_fields(self, request, obj=None):
        readonly = list(self.readonly_fields)
        if obj is not None:
            readonly.extend(
                [
                    chess.models.RatingHistory.date.field.name,
                    chess.models.RatingHistory.platform.field.name,
                    chess.models.RatingHistory.rating_type.field.name,
                    chess.models.RatingHistory.rating.field.name,
                    chess.models.RatingHistory.games_played.field.name,
                    chess.models.RatingHistory.win_rate.field.name,
                    chess.models.RatingHistory.event_type.field.name,
                    chess.models.RatingHistory.event.field.name,
                    chess.models.RatingHistory.notes.field.name,
                ],
            )

        return readonly

    fieldsets = [
        (
            "Основная информация",
            {
                "fields": [
                    chess.models.RatingHistory.date.field.name,
                    chess.models.RatingHistory.platform.field.name,
                    chess.models.RatingHistory.rating_type.field.name,
                    chess.models.RatingHistory.rating.field.name,
                ],
            },
        ),
        (
            "Статистика",
            {
                "fields": [
                    chess.models.RatingHistory.games_played.field.name,
                    chess.models.RatingHistory.win_rate.field.name,
                ],
            },
        ),
        (
            "Событие",
            {
                "fields": [
                    chess.models.RatingHistory.event_type.field.name,
                    chess.models.RatingHistory.event.field.name,
                    chess.models.RatingHistory.notes.field.name,
                ],
            },
        ),
        (
            "Системная информация",
            {
                "fields": [
                    chess.models.RatingHistory.created_at.field.name,
                ],
                "classes": ["collapse"],
            },
        ),
    ]
