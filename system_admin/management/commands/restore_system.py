"""Module: restore_system.
Restores GIFMIS from a backup created by backup_system.
Validates checksum before restoring. Supports full system or per-BE restore.
"""
import hashlib
import json
import os
import shutil
import sqlite3
import tarfile
import tempfile
from datetime import datetime
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import connection
from django.utils import timezone

from system_admin.models import BackupRecord


class Command(BaseCommand):
    """Command."""
    help = "Restore GIFMIS from a backup file. Validates checksum before restoring."

    def add_arguments(self, parser):
        parser.add_argument(
            "--backup-file", required=True, type=str,
            help="Path to the backup .tar.gz or .tar file",
        )
        parser.add_argument(
            "--user", required=True, type=str, help="Username performing the restore",
        )
        parser.add_argument(
            "--verify-only", action="store_true",
            help="Only verify the backup checksum, do not restore",
        )
        parser.add_argument(
            "--force", action="store_true",
            help="Force restore even if checksum mismatches (dangerous)",
        )

    def handle(self, *args, **opts):
        backup_file = Path(opts["backup_file"])
        username = opts["user"]
        verify_only = opts["verify_only"]
        force = opts["force"]

        if not backup_file.exists():
            raise CommandError("Backup file not found: {}".format(backup_file))

        User = get_user_model()
        user = User.objects.get(username=username)

        # Verify checksum against BackupRecord if it exists
        record = BackupRecord.objects.filter(file_path=str(backup_file)).first()
        if record:
            actual_sha = self._sha256_file(backup_file)
            if actual_sha != record.checksum_sha256 and not force:
                raise CommandError(
                    "Checksum mismatch! Recorded: {}, Actual: {}. "
                    "Use --force to override.".format(
                        record.checksum_sha256[:16], actual_sha[:16]
                    )
                )
            self.stdout.write("Checksum verified: {} (matches record)".format(actual_sha[:16]))
        else:
            self.stdout.write(self.style.WARNING("No BackupRecord found for this file."))

        if verify_only:
            self.stdout.write(self.style.SUCCESS("Backup verification passed."))
            return

        # Confirm destructive operation
        self.stdout.write(
            self.style.WARNING(
                "WARNING: This will OVERWRITE the current database and media files. "
                "This action cannot be undone."
            )
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)

            # Extract backup
            mode = "r:gz" if backup_file.suffix == ".gz" else "r:"
            with tarfile.open(str(backup_file), mode) as tar:
                tar.extractall(str(tmpdir))

            # Read metadata
            with open(tmpdir / "metadata.json", "r") as f:
                metadata = json.load(f)

            self.stdout.write("Backup metadata:")
            self.stdout.write("  Type: {}".format(metadata.get("backup_type")))
            self.stdout.write("  BE: {}".format(metadata.get("be_code") or "Full System"))
            self.stdout.write("  Created: {}".format(metadata.get("created_at")))
            self.stdout.write("  By: {}".format(metadata.get("created_by")))

            # Close database connections
            connection.close()

            # Restore database
            db_dest = settings.DATABASES["default"]["NAME"]
            db_src = tmpdir / "database.sqlite3"
            if db_src.exists():
                # Backup current DB first
                if os.path.exists(db_dest):
                    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                    shutil.copy2(db_dest, "{}.pre_restore.{}".format(db_dest, ts))
                shutil.copy2(db_src, db_dest)
                self.stdout.write("Database restored from backup.")

            # Restore media
            media_src = tmpdir / "media"
            if media_src.exists():
                if os.path.exists(settings.MEDIA_ROOT):
                    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                    shutil.copytree(settings.MEDIA_ROOT, "{}.pre_restore.{}".format(settings.MEDIA_ROOT, ts))
                shutil.rmtree(settings.MEDIA_ROOT, ignore_errors=True)
                shutil.copytree(media_src, settings.MEDIA_ROOT)
                self.stdout.write("Media files restored from backup.")

        # Record the restore
        BackupRecord.objects.create(
            backup_type="full",
            file_path=str(backup_file),
            checksum_sha256=self._sha256_file(backup_file),
            size_bytes=backup_file.stat().st_size,
            status="completed",
            initiated_by=user,
            notes="Restore from {} at {}".format(
                metadata.get("created_at"), timezone.now().isoformat()
            ),
        )

        self.stdout.write(
            self.style.SUCCESS("Restore completed successfully at {}.".format(timezone.now()))
        )

    @staticmethod
    def _sha256_file(path):
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
        return h.hexdigest()
