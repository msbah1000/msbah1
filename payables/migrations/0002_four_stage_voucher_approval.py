from django.conf import settings
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("payables", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    # Compatibility migration:
    # Four-stage voucher fields/status are already represented in repaired 0001.
    operations = []
