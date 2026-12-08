__all__ = [
    "BotActionLog",
    "TelegramLink",
    "TelegramLinkCode",
]

from django.conf import settings
from django.db import models
from django.utils import timezone


class TelegramLink(models.Model):
    """Maps a Telegram account to a Django staff user (DM bot access)."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="telegram_link",
    )
    telegram_id = models.BigIntegerField(unique=True, db_index=True)
    telegram_username = models.CharField(
        max_length=255,
        blank=True,
        default="",
    )
    linked_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Telegram link"
        verbose_name_plural = "Telegram links"
        permissions = (
            (
                "operate_bot",
                "Can use Operator Telegram bot commands",
            ),
            (
                "own_bot",
                "Can use Owner Telegram bot commands",
            ),
        )

    def __str__(self):
        return f"{self.user_id} ↔ {self.telegram_id}"


class TelegramLinkCode(models.Model):
    """One-time code from Django admin to bind Telegram ↔ staff user."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="telegram_link_codes",
    )
    code = models.CharField(
        max_length=12,
        unique=True,
        db_index=True,
        blank=True,
        default="",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Telegram link code"
        verbose_name_plural = "Telegram link codes"
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.code} → {self.user_id}"

    @property
    def is_valid(self) -> bool:
        if self.used_at is not None:
            return False

        if not self.code or self.expires_at is None:
            return False

        return self.expires_at >= timezone.now()


class BotActionLog(models.Model):
    """Audit trail for bot commands."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="telegram_bot_actions",
    )
    telegram_id = models.BigIntegerField(db_index=True)
    command = models.CharField(max_length=64)
    arguments = models.TextField(blank=True, default="")
    success = models.BooleanField(default=True)
    detail = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "Bot action log"
        verbose_name_plural = "Bot action logs"
        ordering = ("-created_at",)

    def __str__(self):
        when = self.created_at.strftime("%Y-%m-%d %H:%M")
        return f"{self.command} @{self.telegram_id} ({when})"
