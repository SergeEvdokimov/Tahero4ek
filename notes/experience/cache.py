__all__ = [
    "EXPERIENCE_LIST_CACHE_PREFIX",
    "EXPERIENCE_LIST_CACHE_TTL",
    "experience_list_cache_key",
    "invalidate_experience_list_cache",
]

import django.core.cache

EXPERIENCE_LIST_CACHE_PREFIX = "experience:list:v5"
EXPERIENCE_LIST_CACHE_TTL = 600  # 10 minutes


def experience_list_cache_key(experience_type=None) -> str:
    """Cache key for page-1 list payloads (optional type filter)."""
    type_key = (experience_type or "").strip() or "all"
    return f"{EXPERIENCE_LIST_CACHE_PREFIX}:{type_key}"


def _experience_list_cache_keys():
    import experience.models

    types = [
        None,
        *[
            choice[0]
            for choice in experience.models.Experience.EXPERIENCE_TYPES
        ],
    ]
    return [experience_list_cache_key(t) for t in types]


def invalidate_experience_list_cache(**_kwargs):
    """Drop cached experience list page-1 payloads after related writes."""
    django.core.cache.cache.delete_many(_experience_list_cache_keys())
