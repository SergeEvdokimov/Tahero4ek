"""Validate nginx TLS config owns HTTP->HTTPS (audit finding M-2).

Django keeps SECURE_SSL_REDIRECT=False so Next SSR can call http://web:8000.
Edge redirect must therefore stay in nginx ssl.conf.template / runtime.conf.
"""

from __future__ import annotations

import re
from typing import List, Sequence

__all__ = [
    "conf_is_tls_mode",
    "format_tls_redirect_errors",
    "validate_tls_https_redirect_conf",
]

# Port-80 server must force HTTPS for everything except ACME.
_LISTEN_80 = re.compile(r"listen\s+\[?::\]?:?80\b", re.IGNORECASE)
_LISTEN_80_DEFAULT = re.compile(
    r"listen\s+80\s+default_server\s*;",
    re.IGNORECASE,
)
_LISTEN_443_SSL = re.compile(
    r"listen\s+\[?::\]?:?443\s+ssl\b",
    re.IGNORECASE,
)
_RETURN_301_HTTPS = re.compile(
    r"return\s+301\s+https://\$host\$request_uri\s*;",
    re.IGNORECASE,
)
_ACME = re.compile(r"/\.well-known/acme-challenge/", re.IGNORECASE)


def validate_tls_https_redirect_conf(text: str) -> List[str]:
    """Return human-readable errors; empty list means conf is acceptable."""
    errors: List[str] = []
    if not text or not text.strip():
        return ["nginx TLS conf is empty"]

    if not _LISTEN_80.search(text):
        errors.append("missing listen 80 (HTTP->HTTPS server)")
    elif not _LISTEN_80_DEFAULT.search(text):
        errors.append("listen 80 must use default_server (catch-all :80)")

    if not _LISTEN_443_SSL.search(text):
        errors.append("missing listen 443 ssl")

    if not _RETURN_301_HTTPS.search(text):
        errors.append(
            "missing return 301 https://$host$request_uri "
            "(HTTP->HTTPS must not silently disappear)",
        )

    if not _ACME.search(text):
        errors.append("missing /.well-known/acme-challenge/ location")

    # Footgun: a :80 server that proxies app traffic instead of redirecting.
    http_block = _extract_listen_80_server_block(text)
    if http_block and re.search(r"proxy_pass\s+", http_block, re.IGNORECASE):
        errors.append(
            "listen 80 server must not proxy_pass "
            "(only ACME + return 301 https)",
        )

    return errors


def format_tls_redirect_errors(errors: Sequence[str]) -> str:
    if not errors:
        return ""

    return "; ".join(errors)


def _extract_listen_80_server_block(text: str) -> str:
    """Best-effort extract of the first server { ... } that listens on :80."""
    for match in re.finditer(r"server\s*\{", text, re.IGNORECASE):
        start = match.end()
        depth = 1
        i = start
        while i < len(text) and depth:
            char = text[i]
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1

            i += 1

        end = i - 1
        block = text[start:end]
        if _LISTEN_80.search(block) and not _LISTEN_443_SSL.search(block):
            return block

    return ""


def conf_is_tls_mode(text: str) -> bool:
    """True when conf looks like post-TLS (listen 443 ssl present)."""
    return bool(text and _LISTEN_443_SSL.search(text))
