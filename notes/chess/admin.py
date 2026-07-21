__all__ = [
    "ChessRatingAdmin",
    "ChessPuzzleAdmin",
    "GameScreenshotInline",
    "SpecialGameAdmin",
    "RatingHistoryAdmin",
]

import django.contrib.admin
import django.utils.html

import chess.models


@django.contrib.admin.register(chess.models.ChessRating)
class ChessRatingAdmin(django.contrib.admin.ModelAdmin):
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


class GameScreenshotInline(django.contrib.admin.TabularInline):
    """Инлайн для скриншотов партии"""

    def preview(self, obj):
        if obj.image:
            return django.utils.html.format_html(
                '<img src="{}" style="max-height: 100px;" />',
                obj.image.url,
            )

        return "-"

    preview.short_description = "Предпросмотр"

    model = chess.models.GameScreenshot
    extra = 1
    fields = [
        chess.models.GameScreenshot.image.field.name,
        chess.models.GameScreenshot.caption.field.name,
        chess.models.GameScreenshot.order.field.name,
    ]
    readonly_fields = [preview.__name__]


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
        chess.models.SpecialGame.is_featured.field.name,
        chess.models.SpecialGame.show_on_home.field.name,
        chess.models.SpecialGame.order.field.name,
    ]
    list_filter = [
        chess.models.SpecialGame.platform.field.name,
        chess.models.SpecialGame.time_control.field.name,
        chess.models.SpecialGame.result.field.name,
        chess.models.SpecialGame.is_featured.field.name,
        chess.models.SpecialGame.show_on_home.field.name,
    ]
    search_fields = [
        chess.models.SpecialGame.title.field.name,
        chess.models.SpecialGame.opponent.field.name,
        chess.models.SpecialGame.opening.field.name,
        chess.models.SpecialGame.description.field.name,
    ]
    list_editable = [
        chess.models.SpecialGame.is_featured.field.name,
        chess.models.SpecialGame.show_on_home.field.name,
        chess.models.SpecialGame.order.field.name,
    ]
    prepopulated_fields = {"slug": [chess.models.SpecialGame.title.field.name]}
    readonly_fields = [
        chess.models.SpecialGame.created_at.field.name,
        chess.models.SpecialGame.updated_at.field.name,
    ]
    inlines = [GameScreenshotInline]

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
                    chess.models.SpecialGame.result.field.name,
                    chess.models.SpecialGame.game_url.field.name,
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
                "fields": [
                    chess.models.SpecialGame.description.field.name,
                    chess.models.SpecialGame.pgn.field.name,
                    chess.models.SpecialGame.main_image.field.name,
                ],
            },
        ),
        (
            "Отображение",
            {
                "fields": [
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
