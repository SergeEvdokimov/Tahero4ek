__all__ = ["HomepageView", "HOMEPAGE_CONTENT"]

from rest_framework.response import Response
from rest_framework.views import APIView

from api.utils import absolute_static


HOMEPAGE_CONTENT = {
    "name": "Serge Evdokimov",
    "tagline": "Разработчик • Шахматист • Специалиаст по ИБ",
    "repo_url": "https://github.com/SergeEvdokimov/Tahero4ek",
    "stats": [
        {"value": "6+", "label": "Лет в разработке"},
        {"value": "5000+", "label": "Шахматных партий"},
        {"value": "10+", "label": "Проектов"},
    ],
    "profile_paragraphs": [
        "Full-stack разработчик с фокусом на Python и веб-технологиях.",
        "Учусь на специалиста по информационной безопасности в ИТМО.",
        "Люблю создавать чистый, эффективный код и решать сложные задачи.",
        (
            "В свободное время играю в шахматы, изучаю новые технологии "
            "и занимаюсь пет-проектами."
        ),
    ],
    "tech_stack": {
        "backend": ["Python", "Django", "PostgreSQL"],
        "frontend": ["HTML5/CSS3", "JavaScript", "Bootstrap", "Chart.js"],
        "tools": ["VPS reg.ru", "Git", "Linux", "Gunicorn", "Nginx"],
    },
    "interests": [
        "Шахматы",
        "Программирование",
        "ИБ",
        "Велоспорт",
    ],
    "facts": [
        "Люблю чистый код",
        "Играю в шахматы с 8 лет",
        "Учусь каждый день",
    ],
    "about_site": {
        "educational_title": "Учебный проект",
        "educational_text": (
            "Этот сайт создан в учебных целях для демонстрации "
            "навыков разработки."
        ),
        "security_title": "Безопасность и тестирование",
        "security_paragraphs": [
            (
                "Пентест приветствуется! Ищите уязвимости. "
                "Если вы нашли уязвимость или успешно провели атаку — "
                "поделитесь результатами!"
            ),
            (
                "Ваш фидбек поможет сделать проект более безопасным "
                "и интересным."
            ),
        ],
        "security_badges": [
            "SQL Injection",
            "XSS",
            "CSRF",
            "Rate Limiting",
        ],
    },
    "cta": {
        "title": "Давайте общаться!",
        "text": (
            "Нашли баг? Хотите предложить улучшение? Просто поздороваться?"
        ),
        "badge": "Свяжитесь со мной через ссылки в футере!",
    },
}


class HomepageView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        payload = {
            **HOMEPAGE_CONTENT,
            "avatar_url": absolute_static(request, "img/me.jpg"),
        }
        return Response(payload)
