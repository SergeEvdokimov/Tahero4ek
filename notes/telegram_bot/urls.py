from django.urls import path

from telegram_bot.views import TelegramWebhookView

app_name = "telegram_bot"

urlpatterns = [
    path(
        "webhook/<str:webhook_secret>/",
        TelegramWebhookView.as_view(),
        name="webhook",
    ),
]
