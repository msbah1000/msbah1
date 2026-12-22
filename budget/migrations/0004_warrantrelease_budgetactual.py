# Generated manually for CBMS actuals/releases import
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('budget', '0003_budgetline_loan_grant_budgetline_subprogramme'),
        ('coa', '0002_alter_accountingdimension_options_and_more'),
        ('ledger', '0001_initial'),
        ('organizations', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='WarrantRelease',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('reference', models.CharField(max_length=80, unique=True)),
                ('month', models.CharField(blank=True, max_length=20)),
                ('release_date', models.DateField(blank=True, null=True)),
                ('amount', models.DecimalField(decimal_places=2, default=0, max_digits=20)),
                ('funds_available', models.DecimalField(decimal_places=2, default=0, max_digits=20)),
                ('release_balance', models.DecimalField(decimal_places=2, default=0, max_digits=20)),
                ('status', models.CharField(choices=[('draft', 'Draft'), ('posted', 'Posted'), ('cancelled', 'Cancelled')], default='posted', max_length=20)),
                ('source_system', models.CharField(default='cbms', max_length=30)),
                ('source_id', models.CharField(blank=True, max_length=60)),
                ('notes', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('budget_line', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='warrant_releases', to='budget.budgetline')),
                ('fiscal_year', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='warrant_releases', to='ledger.fiscalyear')),
                ('organization', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='warrant_releases', to='organizations.organizationunit')),
            ],
            options={'ordering': ['-release_date', '-id']},
        ),
        migrations.CreateModel(
            name='BudgetActual',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('period_month', models.PositiveSmallIntegerField(default=0)),
                ('transaction_type', models.CharField(choices=[('GEXP', 'General Expenditure'), ('REVE', 'Revenue'), ('ACCY', 'Accumulated'), ('OTHER', 'Other')], default='GEXP', max_length=10)),
                ('amount', models.DecimalField(decimal_places=2, default=0, max_digits=20)),
                ('source_system', models.CharField(default='cbms', max_length=30)),
                ('source_ref', models.CharField(blank=True, max_length=120)),
                ('notes', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('account', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='budget_actuals', to='coa.account')),
                ('budget_line', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='budget_actuals', to='budget.budgetline')),
                ('fiscal_year', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='budget_actuals', to='ledger.fiscalyear')),
                ('organization', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='budget_actuals', to='organizations.organizationunit')),
            ],
            options={'ordering': ['-fiscal_year_id', 'period_month', 'id']},
        ),
    ]
