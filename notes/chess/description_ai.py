__all__ = [
    "DescriptionAIError",
    "DescriptionAIRetryableError",
    "build_description_prompt",
    "generate_description_text",
]

import json
import logging
from pathlib import Path
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

import django.conf

logger = logging.getLogger(__name__)

HTTP_TIMEOUT_SECONDS = 25
MAX_PGN_CHARS = 8000
MAX_SEED_CHARS = 1500
MAX_OUTPUT_CHARS = 1200
DESCRIPTION_RULES = (
    "Правила:\n"
    "Напиши короткое описание шахматной партии для портфолио "
    "на русском языке: 2–4 предложения, спокойный фактический тон, "
    "без markdown, без списков, без заголовка.\n"
    "Пиши только как было на самом деле по PGN и его заголовкам "
    "(игроки, рейтинг, результат, дебют, ходы). Ничего не выдумывай.\n"
    "Не усиливай и не «заостряй» рассказ: без драмы, эпитетов, "
    "домыслов о давлении, угрозах, цейтноте, мотивах и оценке позиции.\n"
    "Не придумывай жертвы, комбинации и маты, которых нет в нотации.\n"
    "Не называй мат, если в нотации нет символа #.\n"
    "Не называй жертву: взятие фигуры — не жертва.\n"
    "Если ход есть в PGN — можно назвать его; если нет — молчи.\n"
    "Если ниже есть заметки автора — учти тон и акцент, "
    "но не добавляй факты сверх PGN."
)
GIGACHAT_SYSTEM_PROMPT = (
    "Следуй правилам в сообщении пользователя буквально. "
    "Отвечай только готовым текстом описания, без преамбулы."
)
DEFAULT_GIGACHAT_AUTH_URL = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
DEFAULT_GIGACHAT_API_URL = "https://api.giga.chat/v1/chat/completions"

_GIGACHAT_TOKEN = {"access_token": "", "expires_at": 0.0}


class DescriptionAIError(Exception):
    """Non-retryable description AI / config failure."""


class DescriptionAIRetryableError(DescriptionAIError):
    """Rate-limit, timeout, or transient upstream / network error."""


def build_description_prompt(game, *, seed=""):
    """Rules + optional author notes + PGN. Model parses headers itself."""
    seed = (seed or "").strip()[:MAX_SEED_CHARS]
    pgn = (game.pgn or "").strip()[:MAX_PGN_CHARS] or "(PGN отсутствует)"
    parts = [DESCRIPTION_RULES]
    if seed:
        parts.append(f"Заметки автора:\n{seed}")

    parts.append(f"PGN:\n{pgn}")
    return "\n\n".join(parts)


def _strip_fences(text):
    text = (text or "").strip()
    if not text.startswith("```"):
        return text

    lines = text.splitlines()
    if lines and lines[0].startswith("```"):
        lines = lines[1:]

    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]

    return "\n".join(lines).strip()


def _extract_chat_text(payload, provider):
    choices = payload.get("choices") or []
    if not choices:
        raise DescriptionAIError(f"Пустой ответ {provider}.")

    message = choices[0].get("message") or {}
    text = _strip_fences(str(message.get("content") or ""))
    if not text:
        raise DescriptionAIError(f"{provider} вернул пустой текст.")

    return text[:MAX_OUTPUT_CHARS]


def _http_error_detail(exc):
    try:
        raw = exc.read().decode("utf-8", errors="replace")
        payload = json.loads(raw)
        error = payload.get("error")
        if isinstance(error, dict):
            message = str(error.get("message") or "")
        else:
            message = str(
                payload.get("message") or error or payload.get("status") or "",
            )

        return message.strip()[:180]
    except (OSError, json.JSONDecodeError, TypeError, AttributeError):
        return ""


def _raise_http(provider, exc):
    status = getattr(exc, "code", 0)
    detail = _http_error_detail(exc)
    suffix = f": {detail}" if detail else ""
    if status in (408, 429, 500, 502, 503, 504):
        raise DescriptionAIRetryableError(
            f"{provider}: HTTP {status}{suffix}",
        ) from exc

    raise DescriptionAIError(f"{provider}: HTTP {status}{suffix}") from exc


def _raise_network(provider, exc):
    raise DescriptionAIRetryableError(
        f"{provider}: сеть недоступна ({exc}). "
        "Проверь egress с VPS к API провайдера.",
    ) from exc


def _extra_ca_files():
    configured = (
        getattr(django.conf.settings, "GIGACHAT_CA_BUNDLE", "") or ""
    ).strip()
    candidates = []
    if configured:
        candidates.append(Path(configured))

    packaged = Path(__file__).resolve().parent / "certs"
    candidates.extend(sorted(packaged.glob("*.pem")))
    candidates.extend(sorted(packaged.glob("*.crt")))
    system_dir = Path("/usr/local/share/ca-certificates/russian-trusted")
    candidates.extend(sorted(system_dir.glob("*.crt")))
    seen = set()
    files = []
    for path in candidates:
        resolved = path.resolve()
        if resolved in seen or not path.is_file():
            continue

        seen.add(resolved)
        files.append(path)

    return files


def _ssl_context(verify):
    if not verify:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        return context

    context = ssl.create_default_context()
    for ca_file in _extra_ca_files():
        context.load_verify_locations(cafile=str(ca_file))

    return context


def _urlopen(request, *, context=None):
    kwargs = {"timeout": HTTP_TIMEOUT_SECONDS}
    if context is not None:
        kwargs["context"] = context

    return urllib.request.urlopen(request, **kwargs)


def _gigachat_ssl_context():
    verify = getattr(django.conf.settings, "GIGACHAT_VERIFY_SSL", True)
    return _ssl_context(bool(verify))


def _clear_gigachat_token_cache():
    _GIGACHAT_TOKEN["access_token"] = ""
    _GIGACHAT_TOKEN["expires_at"] = 0.0


def _gigachat_credentials():
    return (django.conf.settings.GIGACHAT_CREDENTIALS or "").strip()


def _fetch_gigachat_token():
    credentials = _gigachat_credentials()
    if not credentials:
        raise DescriptionAIError("Не задан GIGACHAT_CREDENTIALS.")

    scope = (
        django.conf.settings.GIGACHAT_SCOPE or "GIGACHAT_API_PERS"
    ).strip()
    auth_url = (
        django.conf.settings.GIGACHAT_AUTH_URL or DEFAULT_GIGACHAT_AUTH_URL
    ).strip()
    body = urllib.parse.urlencode({"scope": scope}).encode("utf-8")
    request = urllib.request.Request(
        auth_url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
            "Authorization": f"Basic {credentials}",
            "RqUID": str(uuid.uuid4()),
        },
    )
    try:
        with _urlopen(request, context=_gigachat_ssl_context()) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except ssl.SSLError as exc:
        raise DescriptionAIRetryableError(
            "GigaChat: ошибка SSL (сертификат НУЦ Минцифры). " f"{exc}",
        ) from exc
    except urllib.error.HTTPError as exc:
        _raise_http("GigaChat OAuth", exc)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        _raise_network("GigaChat OAuth", exc)

    token = str(payload.get("access_token") or "").strip()
    if not token:
        raise DescriptionAIError("GigaChat OAuth: пустой access_token.")

    expires_at = payload.get("expires_at")
    try:
        expires_at = float(expires_at)
        if expires_at > 10_000_000_000:
            expires_at = expires_at / 1000.0
    except (TypeError, ValueError):
        expires_at = time.time() + 25 * 60

    _GIGACHAT_TOKEN["access_token"] = token
    _GIGACHAT_TOKEN["expires_at"] = expires_at
    return token


def _gigachat_access_token(*, force=False):
    now = time.time()
    token = _GIGACHAT_TOKEN["access_token"]
    if not force and token and _GIGACHAT_TOKEN["expires_at"] > now + 60:
        return token

    if force:
        _clear_gigachat_token_cache()

    return _fetch_gigachat_token()


def _call_gigachat_chat(prompt, access_token):
    model = (django.conf.settings.GIGACHAT_MODEL or "GigaChat-3-Ultra").strip()
    api_url = (
        django.conf.settings.GIGACHAT_API_URL or DEFAULT_GIGACHAT_API_URL
    ).strip()
    body = json.dumps(
        {
            "model": model,
            "temperature": 0.4,
            "max_tokens": 400,
            "messages": [
                {"role": "system", "content": GIGACHAT_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
        },
        ensure_ascii=False,
    ).encode("utf-8")
    request = urllib.request.Request(
        api_url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": f"Bearer {access_token}",
        },
    )
    try:
        with _urlopen(request, context=_gigachat_ssl_context()) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except ssl.SSLError as exc:
        raise DescriptionAIRetryableError(
            "GigaChat: ошибка SSL (сертификат НУЦ Минцифры). " f"{exc}",
        ) from exc
    except urllib.error.HTTPError as exc:
        _raise_http("GigaChat", exc)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        _raise_network("GigaChat", exc)

    return _extract_chat_text(payload, "GigaChat")


def _call_gigachat(prompt):
    if not _gigachat_credentials():
        raise DescriptionAIError("Не задан GIGACHAT_CREDENTIALS.")

    try:
        return _call_gigachat_chat(prompt, _gigachat_access_token())
    except DescriptionAIError as exc:
        message = str(exc)
        if "HTTP 401" not in message:
            raise

        logger.warning("GigaChat token rejected, refreshing once")
        return _call_gigachat_chat(
            prompt,
            _gigachat_access_token(force=True),
        )


def generate_description_text(game, *, seed=""):
    """Generate description via GigaChat."""
    prompt = build_description_prompt(game, seed=seed)
    return _call_gigachat(prompt)
