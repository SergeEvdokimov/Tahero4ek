__all__ = ["PrivateExperienceDocumentStorage", "private_document_storage"]

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.utils.deconstruct import deconstructible


@deconstructible
class PrivateExperienceDocumentStorage(FileSystemStorage):
    """
    Store experience documents outside MEDIA_URL / public /media/.

    Files are served only via download.views (is_active + rate limit).
    """

    def __init__(self):
        super().__init__(
            location=str(settings.PRIVATE_MEDIA_ROOT),
            base_url=None,
        )

    def deconstruct(self):
        return (
            "experience.storage.PrivateExperienceDocumentStorage",
            [],
            {},
        )

    def url(self, name):
        """
        No public MEDIA URL (base_url=None).

        Return empty string instead of raising so Django admin widgets
        (ClearableFileInput / FieldFile.url) do not 500. Real access is
        only via download.views (+ HMAC token).
        """
        return ""


def private_document_storage():
    return PrivateExperienceDocumentStorage()
