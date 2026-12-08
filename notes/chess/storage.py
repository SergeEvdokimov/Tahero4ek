__all__ = [
    "ChessGameMediaStorage",
    "chess_game_media_storage",
    "sync_chess_game_media_visibility",
]

import logging
import pathlib
import shutil

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.utils.deconstruct import deconstructible

logger = logging.getLogger(__name__)


@deconstructible
class ChessGameMediaStorage(FileSystemStorage):
    """
    Chess game images use MEDIA_URL paths for published games (nginx).

    Unpublished copies are moved under PRIVATE_MEDIA_ROOT with the same
    relative name so /media/chess/... 404s while staff/DB still resolve
    the file via storage.path / exists.
    """

    def __init__(self):
        super().__init__(
            location=str(settings.MEDIA_ROOT),
            base_url=settings.MEDIA_URL,
        )

    def deconstruct(self):
        return (
            "chess.storage.ChessGameMediaStorage",
            [],
            {},
        )

    def _private_path(self, name: str) -> pathlib.Path:
        return pathlib.Path(settings.PRIVATE_MEDIA_ROOT) / name

    def _public_path(self, name: str) -> pathlib.Path:
        return pathlib.Path(self.location) / name

    def path(self, name):
        private = self._private_path(name)
        if private.is_file():
            return str(private)

        return str(self._public_path(name))

    def exists(self, name):
        return (
            self._private_path(name).is_file()
            or self._public_path(
                name,
            ).is_file()
        )

    def delete(self, name):
        for candidate in (self._private_path(name), self._public_path(name)):
            if candidate.is_file():
                candidate.unlink()


def chess_game_media_storage():
    return ChessGameMediaStorage()


def sync_chess_game_media_visibility(game) -> None:
    """
    Keep unpublished chess images off the nginx media volume.
    """
    for field_name in ("main_image", "board_thumb"):
        field = getattr(game, field_name, None)
        if field is None:
            continue

        name = getattr(field, "name", None) or ""
        if not name:
            continue

        storage = getattr(field, "storage", None) or chess_game_media_storage()
        if not isinstance(storage, ChessGameMediaStorage):
            storage = chess_game_media_storage()

        public = storage._public_path(name)
        private = storage._private_path(name)

        try:
            if game.ready_to_publish:
                if private.is_file() and not public.is_file():
                    public.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(private), str(public))
                elif private.is_file() and public.is_file():
                    private.unlink()
            else:
                if public.is_file():
                    private.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(public), str(private))
        except OSError:
            logger.exception(
                "Failed to sync chess media visibility game=%s field=%s",
                getattr(game, "pk", None),
                field_name,
            )
