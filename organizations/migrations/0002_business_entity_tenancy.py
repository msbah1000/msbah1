from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [
        ("organizations", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="organizationunit",
            name="be_code",
            field=models.CharField(
                blank=True,
                help_text="Government Business Entity code. 00=Accountant General's Department; 01-36=MDAs.",
                max_length=2,
                null=True,
                unique=True,
            ),
        ),
        migrations.AddField(
            model_name="organizationunit",
            name="is_payment_centre",
            field=models.BooleanField(
                default=False,
                help_text="Only BE 00 / Accountant General's Department should be marked as the central Government payment centre.",
            ),
        ),
    ]
