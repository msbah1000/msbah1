"""Module: backup gifmis.
"""
import hashlib, os, shutil, subprocess
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone
from system_admin.models import BackupRecord

class Command(BaseCommand):
    """Command."""
    help = "Create a local development backup of the configured database."

    def add_arguments(self, parser):
        """add arguments."""
        parser.add_argument("--output-dir", default="backups")

    def handle(self, *args, **options):
        """handle."""
        outdir = Path(options["output_dir"])
        outdir.mkdir(parents=True, exist_ok=True)
        engine = settings.DATABASES["default"]["ENGINE"]
        stamp = timezone.now().strftime("%Y%m%d_%H%M%S")

        if engine.endswith("sqlite3"):
            src = Path(settings.DATABASES["default"]["NAME"])
            dest = outdir / f"gifmis_{stamp}.sqlite3"
            shutil.copy2(src, dest)
        else:
            self.stderr.write("Automated backup command currently supports SQLite only. Use pg_dump for PostgreSQL production.")
            return

        h = hashlib.sha256(dest.read_bytes()).hexdigest()
        BackupRecord.objects.create(
            backup_type="database",
            file_path=str(dest),
            checksum_sha256=h,
            size_bytes=dest.stat().st_size,
            status="completed",
            completed_at=timezone.now(),
        )
        self.stdout.write(self.style.SUCCESS(f"Backup created: {dest}"))
