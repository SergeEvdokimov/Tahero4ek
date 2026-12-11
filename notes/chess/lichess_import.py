__all__ = [
    "LICHESS_USERNAME_DEFAULT",
    "LichessImportError",
    "parse_pgn_tags",
    "infer_time_control_from_tags",
    "build_game_fields_from_pgn",
    "fetch_lichess_pgn",
    "import_lichess_game",
    "unique_slug_for",
    "title_needs_ascii_slug_fallback",
    "parse_lichess_paste_url",
    "build_lichess_game_url",
]

import datetime
import logging
import re
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.text import slugify

import chess.lichess_thumbs
import chess.models
import chess.templatetags.chess_filters as chess_filters

logger = logging.getLogger(__name__)

LICHESS_USERNAME_DEFAULT = "serge2k7"
LICHESS_PGN_TIMEOUT_SECONDS = 25
LICHESS_PGN_MAX_BYTES = 512 * 1024
USER_AGENT = "notes-portfolio/1.0 (+https://tahero4ek.ru)"

_TAG_RE = re.compile(r'\[(\w+)\s+"([^"]*)"\]')


def title_needs_ascii_slug_fallback(title: str) -> bool:
    title = (title or "").strip()
    return bool(title) and not bool(slugify(title))


def parse_lichess_paste_url(game_url: str) -> dict:
    """
    Accept staff-pasted Lichess links, including:
    https://lichess.org/{id}
    https://lichess.org/{id}/white
    https://lichess.org/{id}/black#42
    https://lichess.org/game/{id}/white
    """
    raw = (game_url or "").strip()
    lichess_id = chess_filters.get_lichess_id(raw)
    if not lichess_id:
        return {"lichess_id": "", "color": "", "ply": None}

    color = chess_filters.get_lichess_color(raw) or ""
    ply = None
    try:
        parsed = urllib.parse.urlparse(
            (
                raw
                if raw.startswith(("http://", "https://"))
                else f"https://{raw}"
            ),
        )
        fragment = (parsed.fragment or "").strip()
        if fragment.isdigit():
            ply = int(fragment)
    except ValueError:
        ply = None

    return {"lichess_id": lichess_id, "color": color, "ply": ply}


def build_lichess_game_url(
    lichess_id: str,
    *,
    color: str,
    ply: int | None = None,
) -> str:
    color = color if color in {"white", "black"} else "white"
    url = f"https://lichess.org/{lichess_id}/{color}"
    if ply is not None and ply >= 0:
        return f"{url}#{ply}"

    return url


class LichessImportError(Exception):
    """User-facing import failure."""

    def __init__(self, message, *, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def get_lichess_username() -> str:
    return (
        getattr(settings, "LICHESS_USERNAME", None) or LICHESS_USERNAME_DEFAULT
    ).strip()


def parse_pgn_tags(pgn: str) -> dict[str, str]:
    return dict(_TAG_RE.findall(pgn or ""))


def _parse_pgn_date(tags: dict[str, str]) -> datetime.date | None:
    raw = (tags.get("UTCDate") or tags.get("Date") or "").strip()
    if not raw or raw.startswith("?"):
        return None

    raw = raw.replace(".", "-")
    try:
        return datetime.date.fromisoformat(raw)
    except ValueError:
        return None


def _parse_rating(value: str | None) -> int | None:
    if value is None:
        return None

    value = value.strip()
    if not value or value == "?":
        return None

    try:
        return int(value)
    except ValueError:
        return None


def _parse_rating_diff(value: str | None) -> int | None:
    if value is None:
        return None

    value = value.strip()
    if not value:
        return None

    try:
        return int(value)
    except ValueError:
        return None


def _time_control_from_clock(raw: str) -> str | None:
    """Map PGN TimeControl base seconds to a portfolio bucket, or None."""
    value = (raw or "").strip()
    if not value or value == "-":
        return None

    base = value.split("+", 1)[0].strip()
    try:
        seconds = int(base)
    except ValueError:
        return None

    if seconds < 180:
        return chess.models.ChessRating.TimeControl.BULLET

    if seconds < 480:
        return chess.models.ChessRating.TimeControl.BLITZ

    if seconds < 1500:
        return chess.models.ChessRating.TimeControl.RAPID

    return chess.models.ChessRating.TimeControl.CLASSICAL


def _time_control_from_event(event: str) -> str | None:
    text = (event or "").lower()
    for key in ("bullet", "blitz", "rapid", "classical"):
        if key in text:
            return key

    return None


def infer_time_control_from_tags(tags: dict[str, str]) -> str:
    """Infer control from PGN tags.

    Prefer ``TimeControl`` (clocks) when it conflicts with ``Event``.
    That keeps bullet games out of the blitz ML queue when Event is stale
    or manually wrong in the DB copy.
    """
    from_event = _time_control_from_event(tags.get("Event") or "")
    from_clock = _time_control_from_clock(tags.get("TimeControl") or "")

    if from_clock and from_event and from_clock != from_event:
        return from_clock

    if from_event:
        return from_event

    if from_clock:
        return from_clock

    return chess.models.ChessRating.TimeControl.BLITZ


def _infer_time_control(tags: dict[str, str]) -> str:
    return infer_time_control_from_tags(tags)


def _count_moves(pgn: str) -> int | None:
    body = _TAG_RE.sub("", pgn or "").strip()
    if not body:
        return None

    numbers = re.findall(r"\b(\d+)\.(?:\.\.)?\s", body)
    if not numbers:
        return None

    try:
        return int(numbers[-1])
    except ValueError:
        return None


def _result_for_side(result_tag: str, i_am_white: bool) -> str:
    result_tag = (result_tag or "").strip()
    if result_tag in {"1/2-1/2", "½-½"}:
        return chess.models.SpecialGame.GameResult.DRAW

    if result_tag == "1-0":
        return (
            chess.models.SpecialGame.GameResult.WIN
            if i_am_white
            else chess.models.SpecialGame.GameResult.LOSS
        )

    if result_tag == "0-1":
        return (
            chess.models.SpecialGame.GameResult.LOSS
            if i_am_white
            else chess.models.SpecialGame.GameResult.WIN
        )

    raise LichessImportError(
        "Не удалось разобрать результат партии из PGN: "
        f"{result_tag or 'пусто'}.",
    )


def build_game_fields_from_pgn(
    pgn: str,
    *,
    username: str | None = None,
) -> dict:
    tags = parse_pgn_tags(pgn)
    me = (username or get_lichess_username()).lower()
    white = (tags.get("White") or "").strip()
    black = (tags.get("Black") or "").strip()
    if not white or not black:
        raise LichessImportError("В PGN нет игроков White/Black.")

    white_l = white.lower()
    black_l = black.lower()
    if me == white_l:
        i_am_white = True
    elif me == black_l:
        i_am_white = False
    else:
        raise LichessImportError(
            f"Ник «{me}» не найден в партии "
            f"(White={white}, Black={black}). "
            "Проверь LICHESS_USERNAME.",
        )

    date_played = _parse_pgn_date(tags)
    if date_played is None:
        raise LichessImportError("В PGN нет корректной даты (Date/UTCDate).")

    if i_am_white:
        opponent = black
        my_rating = _parse_rating(tags.get("WhiteElo"))
        opponent_rating = _parse_rating(tags.get("BlackElo"))
        rating_delta = _parse_rating_diff(tags.get("WhiteRatingDiff"))
    else:
        opponent = white
        my_rating = _parse_rating(tags.get("BlackElo"))
        opponent_rating = _parse_rating(tags.get("WhiteElo"))
        rating_delta = _parse_rating_diff(tags.get("BlackRatingDiff"))

    return {
        "date_played": date_played,
        "opponent": opponent[:100],
        "my_rating": my_rating,
        "opponent_rating": opponent_rating,
        "rating_delta": rating_delta,
        "result": _result_for_side(tags.get("Result", ""), i_am_white),
        "platform": chess.models.ChessRating.Platform.LICHESS,
        "time_control": infer_time_control_from_tags(tags),
        "opening": (tags.get("Opening") or "")[:100],
        "moves": _count_moves(pgn),
        "pgn": pgn.strip(),
        "my_color": "white" if i_am_white else "black",
    }


def fetch_lichess_pgn(lichess_id: str) -> str:
    url = (
        f"https://lichess.org/game/export/{lichess_id}"
        "?clocks=false&evals=false&literate=false"
    )
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/x-chess-pgn, text/plain, */*",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(
            request,
            timeout=LICHESS_PGN_TIMEOUT_SECONDS,
        ) as response:
            chunks = []
            total = 0
            while True:
                chunk = response.read(64 * 1024)
                if not chunk:
                    break

                total += len(chunk)
                if total > LICHESS_PGN_MAX_BYTES:
                    raise LichessImportError(
                        "PGN с Lichess слишком большой.",
                        status_code=502,
                    )

                chunks.append(chunk)

            payload = b"".join(chunks)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise LichessImportError(
                "Партия на Lichess не найдена.",
                status_code=404,
            ) from exc

        raise LichessImportError(
            f"Lichess вернул ошибку HTTP {exc.code}.",
            status_code=502,
        ) from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise LichessImportError(
            "Не удалось скачать PGN с Lichess.",
            status_code=502,
        ) from exc

    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise LichessImportError(
            "Некорректная кодировка PGN с Lichess.",
            status_code=502,
        ) from exc

    if "[White" not in text:
        raise LichessImportError(
            "Ответ Lichess не похож на PGN.",
            status_code=502,
        )

    return text


def unique_slug_for(
    base: str,
    *,
    fallback: str = "game",
    exclude_pk=None,
) -> str:
    slug = slugify(base)[:180]
    if not slug:
        slug = slugify(fallback)[:180] or "game"

    candidate = slug
    index = 2
    while True:
        qs = chess.models.SpecialGame.objects.filter(slug=candidate)
        if exclude_pk is not None:
            qs = qs.exclude(pk=exclude_pk)

        if not qs.exists():
            return candidate

        candidate = f"{slug}-{index}"[:200]
        index += 1


def import_lichess_game(
    *,
    game_url: str,
    title: str = "",
    description: str = "",
    is_featured: bool = False,
    show_on_home: bool = False,
    generate_description: bool = False,
    ready_to_publish: bool = True,
    quota_user_id=None,
) -> chess.models.SpecialGame:
    """Import a Lichess game and queue optional post-processing."""
    game_url = (game_url or "").strip()
    if not game_url:
        raise LichessImportError("Укажи ссылку на партию Lichess.")

    pasted = parse_lichess_paste_url(game_url)
    lichess_id = pasted["lichess_id"]
    if not lichess_id:
        raise LichessImportError(
            "Не удалось извлечь ID партии из ссылки Lichess.",
        )

    existing = (
        chess.models.SpecialGame.objects.filter(lichess_id=lichess_id)
        .order_by("pk")
        .first()
    )
    if existing is not None:
        raise LichessImportError(
            f"Партия с Lichess ID «{lichess_id}» уже есть в базе.",
            status_code=409,
        )

    pgn = fetch_lichess_pgn(lichess_id)
    fields = build_game_fields_from_pgn(pgn)
    my_color = fields.pop("my_color", None) or pasted["color"] or "white"

    title = (title or "").strip()
    description = (description or "").strip()
    if not title:
        title = chess.models.default_game_title(
            opponent=fields["opponent"],
            opening=fields.get("opening") or "",
            result=fields["result"],
        )

    # Empty description → GigaChat queue (same as staff/admin form).
    generate_description = not bool(description)
    ready_to_publish = bool(ready_to_publish)
    fallback_slug = f"lichess-{lichess_id}"
    slug_base = title or fallback_slug
    canonical_url = build_lichess_game_url(
        lichess_id,
        color=my_color,
        ply=pasted["ply"],
    )

    with transaction.atomic():
        game = chess.models.SpecialGame(
            title=title,
            slug=unique_slug_for(slug_base, fallback=fallback_slug),
            lichess_id=lichess_id,
            game_url=canonical_url,
            description=description,
            is_featured=bool(is_featured),
            show_on_home=bool(show_on_home),
            ready_to_publish=ready_to_publish,
            **fields,
        )

        try:
            game.save()
        except ValidationError as exc:
            messages = []
            if hasattr(exc, "message_dict"):
                for errs in exc.message_dict.values():
                    messages.extend(str(item) for item in errs)
            else:
                messages = [str(exc)]

            raise LichessImportError(
                "; ".join(messages) or "Не удалось сохранить партию.",
            ) from exc

        if generate_description:
            from chess.tasks import schedule_description_generation

            schedule_description_generation(
                game,
                quota_user_id=quota_user_id,
            )

    # Post-game ML: separate Lichess export with clocks; never blocks import.
    try:
        from chess.risk_tasks import schedule_risk_analysis

        schedule_risk_analysis(game)
    except Exception:
        logger.exception(
            "Risk analysis scheduling failed after import for %s",
            lichess_id,
        )

    try:
        chess.lichess_thumbs.fetch_lichess_board_thumb(game)
    except Exception:
        logger.exception(
            "Thumb fetch failed after import for %s",
            lichess_id,
        )

    return game
