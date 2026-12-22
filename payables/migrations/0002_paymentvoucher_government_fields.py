from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("payables", "0001_initial"),
        ("budget", "0001_initial"),
    ]

    # Compatibility migration:
    # These fields are already represented in the repaired 0001 baseline.
    # Keeping this migration as a no-op preserves existing migration history
    # and prevents duplicate-column errors on fresh test databases.
    operations = []
