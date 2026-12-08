__all__ = [
    "SergeBotClientError",
    "request_move",
]

import json
import logging
import urllib.error
import urllib.request

import chess.sergebot_config

logger = logging.getLogger(__name__)

MAX_RESPONSE_BYTES = 64 * 1024


class SergeBotClientError(Exception):
    def __init__(self, message: str, *, status_code: int = 502):
        super().__init__(message)
        self.status_code = status_code


def request_move(
    *,
    fen: str,
    mode: str,
    bot_color: str,
    time_control: str,
    bot_rating: float | None = None,
    opponent_rating: float | None = None,
) -> dict:
    url = f"{chess.sergebot_config.service_url()}/move"
    payload = {
        "fen": fen,
        "mode": mode,
        "bot_color": bot_color,
        "time_control": time_control,
        "bot_rating": (
            bot_rating
            if bot_rating is not None
            else chess.sergebot_config.DEFAULT_BOT_RATING
        ),
        "opponent_rating": (
            opponent_rating
            if opponent_rating is not None
            else chess.sergebot_config.DEFAULT_OPPONENT_RATING
        ),
    }
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "notes-sergebot-client/1.0",
        },
    )
    timeout = chess.sergebot_config.service_timeout_seconds()

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read(MAX_RESPONSE_BYTES + 1)
            if len(raw) > MAX_RESPONSE_BYTES:
                raise SergeBotClientError("SergeBot response too large")

            status = getattr(response, "status", 200)
    except urllib.error.HTTPError as exc:
        detail = "SergeBot request failed"
        try:
            err_body = exc.read(MAX_RESPONSE_BYTES).decode(
                "utf-8",
                errors="replace",
            )
            parsed = json.loads(err_body)
            if isinstance(parsed, dict) and parsed.get("detail"):
                detail = str(parsed["detail"])
        except Exception:
            pass

        status_code = (
            503 if exc.code == 503 else (400 if exc.code == 400 else 502)
        )
        raise SergeBotClientError(detail, status_code=status_code) from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        logger.warning("SergeBot service unreachable: %s", exc)
        raise SergeBotClientError(
            "SergeBot is temporarily unavailable",
            status_code=503,
        ) from exc

    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SergeBotClientError("SergeBot returned invalid JSON") from exc

    if not isinstance(data, dict) or not data.get("move"):
        raise SergeBotClientError("SergeBot returned an invalid payload")

    if status >= 400:
        raise SergeBotClientError(
            str(data.get("detail") or "SergeBot request failed"),
            status_code=502,
        )

    return data
