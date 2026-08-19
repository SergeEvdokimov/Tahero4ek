__all__ = [
    "DOWNLOAD_TOKEN_QUERY_PARAM",
    "make_experience_document_token",
    "verify_experience_document_token",
]

import hashlib
import hmac

import django.conf

DOWNLOAD_TOKEN_QUERY_PARAM = "t"


def make_experience_document_token(document_id) -> str:
    """Stable HMAC so API links are not guessable by numeric ID alone."""
    secret = django.conf.settings.SECRET_KEY.encode("utf-8")
    message = f"experience-document:{int(document_id)}".encode("utf-8")
    return hmac.new(secret, message, hashlib.sha256).hexdigest()


def verify_experience_document_token(document_id, token: str) -> bool:
    if not token or not isinstance(token, str):
        return False

    expected = make_experience_document_token(document_id)
    return hmac.compare_digest(expected, token.strip())
