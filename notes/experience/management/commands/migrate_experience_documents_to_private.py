__all__ = ["Command"]

from pathlib import Path
import shutil

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = (  # noqa: A003
        "Move experience_documents from MEDIA_ROOT into PRIVATE_MEDIA_ROOT "
        "so nginx /media/ cannot serve them."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what would be moved without writing.",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        src_root = Path(settings.MEDIA_ROOT) / "experience_documents"
        dst_root = Path(settings.PRIVATE_MEDIA_ROOT) / "experience_documents"

        if not src_root.exists():
            self.stdout.write(
                self.style.WARNING(f"Nothing to move: {src_root}"),
            )
            return

        moved = 0
        for src in src_root.rglob("*"):
            if not src.is_file():
                continue

            rel = src.relative_to(src_root)
            dst = dst_root / rel
            if dry_run:
                self.stdout.write(f"DRY {src} -> {dst}")
            else:
                dst.parent.mkdir(parents=True, exist_ok=True)
                if dst.exists():
                    self.stdout.write(
                        self.style.WARNING(f"Skip existing: {dst}"),
                    )
                    continue

                shutil.move(str(src), str(dst))
                moved += 1

        if not dry_run:
            # Remove empty dirs left under public media.
            for path in sorted(src_root.rglob("*"), reverse=True):
                if path.is_dir():
                    try:
                        path.rmdir()
                    except OSError:
                        pass

            try:
                src_root.rmdir()
            except OSError:
                pass

        self.stdout.write(
            self.style.SUCCESS(
                f"Done. moved={moved} dry_run={dry_run} dest={dst_root}",
            ),
        )
