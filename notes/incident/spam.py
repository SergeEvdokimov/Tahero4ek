__all__ = [
    "QUARANTINE_NOTE_PREFIX",
    "is_auto_quarantined",
    "should_quarantine_incident",
]

import re

QUARANTINE_NOTE_PREFIX = "[auto-quarantine]"

# Score >= this → quarantine (skip Telegram). Tuned against false positives
# on real disclosure reports that cite several site/API URLs.
QUARANTINE_SCORE_THRESHOLD = 4

_URL_RE = re.compile(r"https?://[^\s]+|www\.[^\s]+", re.I)
_OWN_HOST_RE = re.compile(
    r"(tahero4ek\.ru|localhost|127\.0\.0\.1)",
    re.I,
)
_OWN_PATH_RE = re.compile(
    r"(^|\s)(/api/|/download/|/chess/|/admin/|/hacked|/security|/experience)",
    re.I,
)
_REPEAT_RE = re.compile(r"(.)\1{8,}")
_SPAM_PHRASE_RE = re.compile(
    r"("
    r"viagra|cialis|crypto\s*airdrop|free\s*nft|"
    r"make\s*money\s*fast|work\s*from\s*home|"
    r"секс\s*знаком|казино|ставки\s*онлайн|крипт\w*\s*дроп|"
    r"заработок\s*без\s*вложений|накрутка"
    r")",
    re.I,
)


def is_auto_quarantined(incident) -> bool:
    notes = (getattr(incident, "staff_notes", "") or "").lstrip()
    return notes.startswith(QUARANTINE_NOTE_PREFIX)


def _external_url_hits(text: str) -> list[str]:
    hits = []
    for match in _URL_RE.findall(text or ""):
        if _OWN_HOST_RE.search(match):
            continue

        hits.append(match)

    return hits


def should_quarantine_incident(
    *,
    title: str,
    description: str,
    login: str = "",
    contact: str = "",
) -> bool:
    """
    Cheap heuristics for obvious spam before Telegram alert.

    False positives stay in admin as NEW with [auto-quarantine] note;
    reporter still gets a normal status token (no spam leak).
    Site/API paths in repro steps are ignored for URL scoring.
    """
    blob = f"{title}\n{description}\n{login}\n{contact}"
    score = 0

    urls = _external_url_hits(blob)
    # Paths like "/download/..." without host are common in good reports.
    path_only = len(_OWN_PATH_RE.findall(description or ""))
    if len(urls) >= 4:
        score += 2
    elif len(urls) >= 2:
        score += 1

    if path_only >= 3 and not urls:
        # Many internal paths alone are fine — do not score.
        pass

    if _REPEAT_RE.search(blob):
        score += 2

    if _SPAM_PHRASE_RE.search(blob):
        score += 3

    letters = sum(1 for ch in description if ch.isalpha())
    if len(description) >= 40 and letters < max(8, len(description) // 8):
        score += 2

    title_urls = _external_url_hits(title)
    if title_urls and len(title.strip()) < 40:
        score += 1

    if len(_external_url_hits(contact)) >= 2:
        score += 2

    return score >= QUARANTINE_SCORE_THRESHOLD
