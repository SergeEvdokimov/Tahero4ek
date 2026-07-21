__all__ = ["ChessRating", "ChessPuzzle", "SpecialGame", "GameScreenshot"]

import pathlib

import django.core.validators
import django.db.models
import django.utils.text
import django.utils.timezone

import chess.managers


class ChessRating(django.db.models.Model):
    """Рейтинги на разных платформах"""

    objects = chess.managers.ChessRatingManager()

    class Platform(django.db.models.TextChoices):
        LICHESS = "lichess", "Lichess"
        CHESSCOM = "chesscom", "Chess.com"

    class TimeControl(django.db.models.TextChoices):
        BULLET = "bullet", "Bullet"
        BLITZ = "blitz", "Blitz"
        RAPID = "rapid", "Rapid"
        CLASSICAL = "classical", "Classical"

    platform = django.db.models.CharField(
        "Платформа",
        max_length=20,
        choices=Platform.choices,
        default=Platform.LICHESS,
    )

    time_control = django.db.models.CharField(
        "Контроль времени",
        max_length=20,
        choices=TimeControl.choices,
        default=TimeControl.BLITZ,
    )

    rating = django.db.models.PositiveSmallIntegerField(
        "Рейтинг",
        validators=[django.core.validators.MaxValueValidator(3500)],
    )
    peak_rating = django.db.models.PositiveSmallIntegerField(
        "Пиковый рейтинг",
        validators=[django.core.validators.MaxValueValidator(3500)],
        null=True,
        blank=True,
    )
    games_played = django.db.models.PositiveIntegerField(
        "Сыграно партий",
        default=0,
    )

    # Для статистики
    win_rate = django.db.models.FloatField(
        "Процент побед",
        validators=[
            django.core.validators.MinValueValidator(0),
            django.core.validators.MaxValueValidator(100),
        ],
        null=True,
        blank=True,
    )

    last_updated = django.db.models.DateTimeField(
        "Последнее обновление",
        auto_now=True,
    )
    is_active = django.db.models.BooleanField("Активно", default=True)

    class Meta:
        verbose_name = "Шахматный рейтинг"
        verbose_name_plural = "Шахматные рейтинги"
        unique_together = ["platform", "time_control"]
        ordering = ["platform", "time_control"]

    def __str__(self):
        return (
            f"{self.get_platform_display()} "
            f"{self.get_time_control_display()}: {self.rating}"
        )

    @property
    def rating_class(self):
        """Класс рейтинга для стилизации"""
        rating = self.rating
        if rating >= 2400:
            return "grandmaster"

        if rating >= 2200:
            return "international-master"

        if rating >= 2000:
            return "expert"

        if rating >= 1800:
            return "advanced"

        if rating >= 1600:
            return "intermediate"

        return "beginner"

    def append_rating_history(self, previous_rating):
        rating_diff = self.rating - previous_rating

        if rating_diff > 0:
            event = f"Рост рейтинга на +{rating_diff}"
        elif rating_diff < 0:
            event = f"Падение рейтинга на {rating_diff}"
        else:
            event = "Обновление рейтинга"

        milestones = [1600, 1800, 2000, 2100, 2200, 2300, 2400]
        milestone_achieved = None

        for milestone in milestones:
            if previous_rating < milestone <= self.rating:
                milestone_achieved = milestone
                break

        if milestone_achieved:
            event_type = "milestone"
            notes = (
                f"Достигнут рубеж {milestone_achieved}! "
                f"Рейтинг изменился с {previous_rating} на {self.rating}"
            )
        else:
            event_type = "practice"
            notes = (
                f"Рейтинг изменился с {previous_rating} на {self.rating}"
            )

        return RatingHistory.objects.create(
            platform=self.platform,
            rating_type=self.time_control,
            rating=self.rating,
            date=django.utils.timezone.now().date(),
            games_played=self.games_played,
            win_rate=self.win_rate,
            event=event,
            event_type=event_type,
            notes=notes,
        )

    def save(self, *args, **kwargs):
        if self.pk is not None:
            try:
                old_instance = ChessRating.objects.get(pk=self.pk)
                if old_instance.rating != self.rating:
                    self.append_rating_history(old_instance.rating)
            except ChessRating.DoesNotExist:
                pass

        super().save(*args, **kwargs)


class ChessPuzzle(django.db.models.Model):
    """Рейтинги в пазлах"""

    objects = chess.managers.ChessPuzzleManager()

    class Platform(django.db.models.TextChoices):
        LICHESS = "lichess", "Lichess"
        CHESSCOM = "chesscom", "Chess.com"

    platform = django.db.models.CharField(
        "Платформа",
        max_length=20,
        choices=Platform.choices,
        default=Platform.LICHESS,
    )

    puzzle_rating = django.db.models.PositiveSmallIntegerField(
        "Рейтинг в пазлах",
        validators=[django.core.validators.MaxValueValidator(3500)],
    )
    peak_puzzle_rating = django.db.models.PositiveSmallIntegerField(
        "Пиковый рейтинг",
        validators=[django.core.validators.MaxValueValidator(3500)],
        null=True,
        blank=True,
    )
    puzzles_solved = django.db.models.PositiveIntegerField(
        "Решено пазлов",
        default=0,
    )
    success_rate = django.db.models.FloatField(
        "Процент успеха",
        validators=[
            django.core.validators.MinValueValidator(0),
            django.core.validators.MaxValueValidator(100),
        ],
        null=True,
        blank=True,
    )

    last_updated = django.db.models.DateTimeField(
        "Последнее обновление",
        auto_now=True,
    )

    class Meta:
        verbose_name = "Рейтинг в пазлах"
        verbose_name_plural = "Рейтинги в пазлах"
        ordering = ["platform"]

    def __str__(self):
        return f"{self.get_platform_display()} Пазлы: {self.puzzle_rating}"


def game_screenshot_path(instance, filename):
    """Путь для сохранения скриншотов партий"""
    ext = filename.split(".")[-1]
    filename = f"screenshot_{instance.game.id}_{instance.order}.{ext}"
    return pathlib.Path("chess/games/screenshots/") / filename


class SpecialGame(django.db.models.Model):
    """Особая/запомнившаяся партия"""

    objects = chess.managers.SpecialGameManager()

    class GameResult(django.db.models.TextChoices):
        WIN = "win", "Победа"
        LOSS = "loss", "Поражение"
        DRAW = "draw", "Ничья"

    title = django.db.models.CharField("Название партии", max_length=200)
    slug = django.db.models.SlugField(
        "Slug",
        max_length=200,
        unique=True,
        help_text="Уникальный идентификатор для URL",
    )

    # Основная информация
    date_played = django.db.models.DateField(
        "Дата партии",
        default=django.utils.timezone.now,
    )
    opponent = django.db.models.CharField("Соперник", max_length=100)
    opponent_rating = django.db.models.IntegerField(
        "Рейтинг соперника",
        null=True,
        blank=True,
    )
    my_rating = django.db.models.IntegerField(
        "Мой рейтинг",
        null=True,
        blank=True,
    )
    result = django.db.models.CharField(
        "Результат",
        max_length=10,
        choices=GameResult.choices,
    )

    # Платформа и контроль времени
    platform = django.db.models.CharField(
        "Платформа",
        max_length=20,
        choices=ChessRating.Platform.choices,
        default=ChessRating.Platform.LICHESS,
    )

    time_control = django.db.models.CharField(
        "Контроль времени",
        max_length=20,
        choices=ChessRating.TimeControl.choices,
        default=ChessRating.TimeControl.BLITZ,
    )

    # Детали партии
    pgn = django.db.models.TextField(
        "PGN записи",
        blank=True,
        help_text="PGN запись партии в стандартном формате",
    )
    description = django.db.models.TextField("Описание партии", blank=True)
    opening = django.db.models.CharField("Дебют", max_length=100, blank=True)
    moves = django.db.models.IntegerField(
        "Количество ходов",
        null=True,
        blank=True,
    )

    # Статистика
    my_accuracy = django.db.models.FloatField(
        "Моя точность (%)",
        null=True,
        blank=True,
        validators=[
            django.core.validators.MinValueValidator(0),
            django.core.validators.MaxValueValidator(100),
        ],
    )
    opponent_accuracy = django.db.models.FloatField(
        "Точность соперника (%)",
        null=True,
        blank=True,
        validators=[
            django.core.validators.MinValueValidator(0),
            django.core.validators.MaxValueValidator(100),
        ],
    )

    # Медиа
    main_image = django.db.models.ImageField(
        "Главное изображение",
        upload_to="chess/games/main/",
        null=True,
        blank=True,
    )

    # Флаги
    is_featured = django.db.models.BooleanField("Избранная", default=False)
    show_on_home = django.db.models.BooleanField(
        "Показывать на главной",
        default=False,
    )
    order = django.db.models.IntegerField("Порядок отображения", default=0)

    # Даты
    created_at = django.db.models.DateTimeField(
        "Дата создания",
        auto_now_add=True,
    )
    updated_at = django.db.models.DateTimeField(
        "Дата обновления",
        auto_now=True,
    )
    game_url = django.db.models.URLField(
        "Ссылка на игру",
        max_length=100,
        blank=True,
        help_text="Ссылка на оригинальную игру на Chess.com, Lichess и т.д.",
        null=True,
        validators=[
            django.core.validators.URLValidator(schemes=["http", "https"]),
        ],
    )

    class Meta:
        verbose_name = "Особая партия"
        verbose_name_plural = "Особые партии"
        ordering = ["-date_played", "order"]
        indexes = [
            django.db.models.Index(fields=["is_featured", "show_on_home"]),
            django.db.models.Index(fields=["-date_played"]),
        ]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = django.utils.text.slugify(self.title)

        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def result_color(self):
        """Цвет для отображения результата"""
        colors = {"win": "success", "loss": "danger", "draw": "warning"}
        return colors.get(self.result, "secondary")

    @property
    def short_description(self):
        """Короткое описание для плитки"""
        if self.description:
            if len(self.description) > 150:
                return self.description[:147] + "..."

            return self.description

        return ""


class GameScreenshot(django.db.models.Model):
    """Скриншоты для особых партий"""

    game = django.db.models.ForeignKey(
        SpecialGame,
        on_delete=django.db.models.CASCADE,
        related_name="screenshots",
        verbose_name="Партия",
    )

    image = django.db.models.ImageField(
        "Скриншот",
        upload_to=game_screenshot_path,
    )

    caption = django.db.models.CharField("Подпись", max_length=200, blank=True)
    order = django.db.models.IntegerField("Порядок", default=0)

    created_at = django.db.models.DateTimeField(
        "Дата создания",
        auto_now_add=True,
    )

    class Meta:
        verbose_name = "Скриншот партии"
        verbose_name_plural = "Скриншоты партий"
        ordering = ["order", "created_at"]

    def __str__(self):
        return f"Скриншот для {self.game.title}"


class RatingHistory(django.db.models.Model):
    """История изменений рейтинга"""

    class RatingType(django.db.models.TextChoices):
        BULLET = "bullet", "Bullet"
        BLITZ = "blitz", "Blitz"
        RAPID = "rapid", "Rapid"
        CLASSICAL = "classical", "Classical"
        PUZZLE = "puzzle", "Пазлы"

    platform = django.db.models.CharField(
        "Платформа",
        max_length=20,
        choices=ChessRating.Platform.choices,
        default=ChessRating.Platform.LICHESS,
    )

    rating_type = django.db.models.CharField(
        "Тип рейтинга",
        max_length=20,
        choices=RatingType.choices,
        default=RatingType.BLITZ,
    )

    rating = django.db.models.PositiveSmallIntegerField(
        "Рейтинг",
        validators=[django.core.validators.MaxValueValidator(3500)],
    )
    date = django.db.models.DateField("Дата измерения")

    # Дополнительная информация
    games_played = django.db.models.IntegerField("Сыграно партий", default=0)
    win_rate = django.db.models.FloatField(
        "Процент побед",
        validators=[
            django.core.validators.MinValueValidator(0),
            django.core.validators.MaxValueValidator(100),
        ],
        null=True,
        blank=True,
    )

    # Событие/причина изменения
    event = django.db.models.CharField(
        "Событие",
        max_length=200,
        blank=True,
        help_text="Турнир, изучение дебюта и т.д.",
    )

    event_type = django.db.models.CharField(
        "Тип события",
        max_length=20,
        choices=[
            ("milestone", "Веха"),
            ("tournament", "Турнир"),
            ("practice", "Практика"),
            ("study", "Изучение"),
            ("current", "Текущий"),
            ("achievement", "Достижение"),
        ],
        default="practice",
    )

    notes = django.db.models.TextField("Заметки", blank=True)

    created_at = django.db.models.DateTimeField(
        "Дата создания",
        auto_now_add=True,
    )

    class Meta:
        verbose_name = "История рейтинга"
        verbose_name_plural = "История рейтингов"
        ordering = ["-date", "platform", "rating_type"]
        indexes = [
            django.db.models.Index(
                fields=["platform", "rating_type", "-date"],
            ),
        ]

    def __str__(self):
        return (
            f"{self.get_platform_display()} "
            f"{self.get_rating_type_display()}: {self.rating} ({self.date})"
        )

    @property
    def get_type_display(self):
        """Отображение типа события"""
        type_dict = {
            "milestone": "Веха",
            "tournament": "Турнир",
            "practice": "Практика",
            "study": "Изучение",
            "current": "Текущий",
            "achievement": "Достижение",
        }
        return type_dict.get(self.event_type, self.event_type)
