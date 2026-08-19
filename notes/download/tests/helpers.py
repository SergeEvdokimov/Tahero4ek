__all__ = ["download_url"]

import django.urls

import download.tokens


def download_url(document_id, *, inline=False):
    name = (
        "download:view_experience_document"
        if inline
        else "download:download_experience_document"
    )
    path = django.urls.reverse(name, args=[document_id])
    token = download.tokens.make_experience_document_token(document_id)
    return f"{path}?{download.tokens.DOWNLOAD_TOKEN_QUERY_PARAM}={token}"
