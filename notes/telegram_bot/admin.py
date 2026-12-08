__all__ = [
    "BotActionLogAdmin",
    "TelegramLinkAdmin",
    "TelegramLinkCodeAdmin",
]

from django.contrib import admin, messages

from telegram_bot.models import BotActionLog, TelegramLink, TelegramLinkCode
from telegram_bot.permissions import ensure_bot_groups
from telegram_bot.services import generate_link_code


@admin.register(TelegramLink)
class TelegramLinkAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "telegram_id",
        "telegram_username",
        "is_active",
        "linked_at",
    )
    list_filter = ("is_active",)
    search_fields = (
        "user__username",
        "telegram_username",
        "telegram_id",
    )
    raw_id_fields = ("user",)
    readonly_fields = ("linked_at",)
    actions = ("unlink_selected",)

    @admin.action(description="Отвязать Telegram (удалить link)")
    def unlink_selected(self, request, queryset):
        count = queryset.count()
        if count == 0:
            messages.warning(request, "Нечего отвязывать.")
            return

        ids = list(queryset.values_list("telegram_id", flat=True)[:20])
        queryset.delete()
        preview = ", ".join(str(tid) for tid in ids)
        extra = "" if count <= 20 else f" … (+{count - 20})"
        messages.success(
            request,
            f"Отвязано: {count}. telegram_id: {preview}{extra}",
        )


@admin.register(TelegramLinkCode)
class TelegramLinkCodeAdmin(admin.ModelAdmin):
    """Link codes are superuser-only (plaintext secrets)."""

    list_display = (
        "code",
        "user",
        "created_at",
        "expires_at",
        "used_at",
        "is_valid_display",
    )
    list_filter = ("used_at",)
    search_fields = ("code", "user__username")
    raw_id_fields = ("user",)
    readonly_fields = ("code", "created_at", "used_at", "expires_at")
    fields = ("user",)
    actions = ("issue_new_code_for_users",)

    @admin.display(boolean=True, description="valid")
    def is_valid_display(self, obj):
        return obj.is_valid

    def has_module_permission(self, request):
        return bool(
            request.user.is_active and request.user.is_superuser,
        )

    def has_view_permission(self, request, obj=None):
        return bool(
            request.user.is_active and request.user.is_superuser,
        )

    def has_add_permission(self, request):
        return bool(
            request.user.is_active and request.user.is_superuser,
        )

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return bool(
            request.user.is_active and request.user.is_superuser,
        )

    def save_model(self, request, obj, form, change):
        """Mint a fresh 15-minute code via the helper."""
        if not request.user.is_superuser:
            return

        ensure_bot_groups()
        if change:
            return

        fresh = generate_link_code(user=obj.user)
        # Point admin messages / redirect at the real row.
        obj.pk = fresh.pk
        obj.code = fresh.code
        obj.expires_at = fresh.expires_at
        obj.created_at = fresh.created_at
        obj.used_at = fresh.used_at
        messages.success(
            request,
            f"Код для Telegram: /link {fresh.code} "
            f"(до {fresh.expires_at:%H:%M %d.%m}, 15 минут)",
        )

    @admin.action(description="Выпустить новый код для user выбранных строк")
    def issue_new_code_for_users(self, request, queryset):
        if not request.user.is_superuser:
            messages.error(request, "Только суперпользователь.")
            return

        ensure_bot_groups()
        issued = []
        seen = set()
        for row in queryset.select_related("user"):
            if row.user_id in seen:
                continue

            seen.add(row.user_id)
            code = generate_link_code(user=row.user)
            issued.append(f"{row.user.get_username()}: {code.code}")

        if issued:
            messages.success(
                request,
                "Новые коды (15 мин): " + "; ".join(issued),
            )
        else:
            messages.warning(request, "Нечего выпускать.")


@admin.register(BotActionLog)
class BotActionLogAdmin(admin.ModelAdmin):
    """Action logs are superuser-only (commands/args across users)."""

    list_display = (
        "created_at",
        "command",
        "telegram_id",
        "user",
        "success",
        "arguments_short",
    )
    list_filter = ("success", "command")
    search_fields = ("telegram_id", "command", "arguments", "detail")
    readonly_fields = (
        "user",
        "telegram_id",
        "command",
        "arguments",
        "success",
        "detail",
        "created_at",
    )

    @admin.display(description="args")
    def arguments_short(self, obj):
        return (obj.arguments or "")[:60]

    def has_module_permission(self, request):
        return bool(
            request.user.is_active and request.user.is_superuser,
        )

    def has_view_permission(self, request, obj=None):
        return bool(
            request.user.is_active and request.user.is_superuser,
        )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return bool(
            request.user.is_active and request.user.is_superuser,
        )
