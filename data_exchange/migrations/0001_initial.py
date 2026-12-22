from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    initial = True
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(
            name="DataExchangeJob",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("reference", models.CharField(max_length=60, unique=True)),
                ("dataset", models.CharField(max_length=80)),
                ("direction", models.CharField(choices=[("import","Import"),("export","Export"),("template","Template Download")], max_length=20)),
                ("original_filename", models.CharField(blank=True, max_length=255)),
                ("status", models.CharField(choices=[("started","Started"),("completed","Completed"),("completed_errors","Completed with Errors"),("failed","Failed")], default="started", max_length=30)),
                ("total_rows", models.PositiveIntegerField(default=0)),
                ("successful_rows", models.PositiveIntegerField(default=0)),
                ("failed_rows", models.PositiveIntegerField(default=0)),
                ("error_report", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                ("performed_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="data_exchange_jobs", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering":["-created_at"]},
        ),
    ]
