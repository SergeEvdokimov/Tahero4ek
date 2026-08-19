__all__ = [
    "json_dumps",
    "reversed_list",
    "format_platform",
    "format_time_control",
    "format_result",
    "get_lichess_id",
    "get_lichess_color",
    "safe_http_url",
]

import json
import re
import urllib.parse

import django.core.serializers.json
import django.template
import django.utils.safestring

register = django.template.Library()

_JSON_SCRIPT_ESCAPES = {
    ord(">"): "\\u003e",
    ord("<"): "\\u003c",
    ord("&"): "\\u0026",
}


@register.filter
def json_dumps(value):
    """JSON для inline <script>: экранирует </script> и HTML-символы."""
    json_str = json.dumps(
        value,
        cls=django.core.serializers.json.DjangoJSONEncoder,
    )
    json_str = json_str.translate(_JSON_SCRIPT_ESCAPES)
    return django.utils.safestring.mark_safe(json_str)


@register.filter
def safe_http_url(value):
    """Возвращает URL только для http/https; иначе пустая строка."""
    if not value:
        return ""

    try:
        parsed = urllib.parse.urlparse(str(value).strip())
    except (ValueError, AttributeError):
        return ""

    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        return ""

    return str(value).strip()


@register.filter
def reversed_list(value):
    if value:
        return list(reversed(value))

    return value


@register.filter
def format_platform(value):
    """Форматирует название платформы"""
    platform_map = {
        "lichess": "Lichess",
        "chesscom": "Chess.com",
    }
    return platform_map.get(value, value)


@register.filter
def format_time_control(value):
    """Форматирует контроль времени"""
    time_control_map = {
        "bullet": "Bullet",
        "blitz": "Blitz",
        "rapid": "Rapid",
        "classical": "Classical",
    }
    return time_control_map.get(value, value)


@register.filter
def format_result(value):
    """Форматирует результат"""
    result_map = {
        "win": "Победа",
        "loss": "Поражение",
        "draw": "Ничья",
    }
    return result_map.get(value, value)


@register.filter
def get_lichess_id(value):
    """Извлекает ID игры из URL Lichess с поддержкой всех форматов"""
    if value is None:
        return ""

    try:
        if not isinstance(value, str):
            str_value = str(value)
        else:
            str_value = value

        str_value = str_value.strip()
        if not str_value:
            return ""

        # Ограничение длины URL
        if len(str_value) > 2048:
            return ""

    except (UnicodeDecodeError, ValueError, AttributeError):
        return ""

    try:
        # Добавляем схему если ее нет
        if not str_value.startswith(("http://", "https://")):
            str_value = "https://" + str_value

        parsed_url = urllib.parse.urlparse(str_value)

        # Строгая проверка домена
        allowed_domains = ["lichess.org", "www.lichess.org"]
        domain = parsed_url.netloc.lower()

        domain_match = False
        for allowed in allowed_domains:
            if domain == allowed or domain.endswith("." + allowed):
                domain_match = True
                break

        if not domain_match:
            return ""

        # Нормализуем путь
        path = parsed_url.path
        path = re.sub(r"/+", "/", path)
        path = path.strip("/")

        if not path:
            return ""

        # Разбираем путь на компоненты
        parts = path.split("/")

        # ID игры - первый компонент после домена
        if not parts:
            return ""

        game_id = parts[0]

        # Lichess game IDs are exactly 8 alphanumeric chars.
        # Longer first segments (e.g. id + opaque suffix in a pasted URL)
        # still start with the real game id.
        if not re.match(r"^[a-zA-Z0-9]{8,12}$", game_id):
            return ""

        return game_id[:8]

    except Exception:
        return ""


@register.filter
def get_lichess_color(value):
    """Определяет сторону для отображения из URL Lichess"""
    if value is None:
        return ""

    try:
        if not isinstance(value, str):
            str_value = str(value)
        else:
            str_value = value

        str_value = str_value.strip()
        if not str_value or len(str_value) > 2048:
            return ""

    except (UnicodeDecodeError, ValueError, AttributeError):
        return ""

    try:
        # Добавляем схему если ее нет
        if not str_value.startswith(("http://", "https://")):
            str_value = "https://" + str_value

        parsed_url = urllib.parse.urlparse(str_value)

        # Строгая проверка домена
        allowed_domains = ["lichess.org", "www.lichess.org"]
        domain = parsed_url.netloc.lower()

        domain_match = False
        for allowed in allowed_domains:
            if domain == allowed or domain.endswith("." + allowed):
                domain_match = True
                break

        if not domain_match:
            return ""

        # Нормализуем путь
        path = parsed_url.path
        path = re.sub(r"/+", "/", path)
        path = path.strip("/")

        if not path:
            return ""

        parts = path.split("/")

        # Если есть второй компонент и это "white" или "black"
        if len(parts) >= 2:
            color_part = parts[1].lower()

            # Удаляем возможный хэш/якорь (#) и все после него
            # (но не удаляем color часть до хэша)
            color_part = (
                color_part.split("#")[0] if "#" in color_part else color_part
            )

            # СТРОГАЯ проверка - только "white" или "black"
            if color_part in ["white", "black"]:
                return color_part

        return ""  # Если цвет не указан, возвращаем пустую строку

    except Exception:
        return ""
