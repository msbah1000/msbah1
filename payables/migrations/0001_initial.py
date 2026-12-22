# Reconstructed GIFMIS Payables baseline migration.
# Purpose: restore the missing parent node required by Treasury and Payables branches.
# This baseline reflects the current Payables model state so a fresh test database
# can be built deterministically.

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("organizations", "0001_initial"),
        ("procurement", "0001_initial"),
        ("budget", "0001_initial"),
        ("ledger", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="SupplierInvoice",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("reference", models.CharField(max_length=50, unique=True)),
                ("supplier_invoice_number", models.CharField(max_length=100)),
                ("invoice_date", models.DateField()),
                ("due_date", models.DateField(blank=True, null=True)),
                ("gross_amount", models.DecimalField(decimal_places=2, max_digits=18)),
                ("tax_amount", models.DecimalField(decimal_places=2, default=0, max_digits=18)),
                ("retention_amount", models.DecimalField(decimal_places=2, default=0, max_digits=18)),
                ("other_deductions", models.DecimalField(decimal_places=2, default=0, max_digits=18)),
                ("status", models.CharField(
                    choices=[
                        ("draft","Draft"),("matched","Matched"),("exception","Match Exception"),
                        ("submitted","Submitted"),("approved","Approved"),("paid","Paid"),
                        ("rejected","Rejected"),("cancelled","Cancelled")
                    ],
                    default="draft", max_length=20
                )),
                ("match_notes", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("approved_at", models.DateTimeField(blank=True, null=True)),
                ("approved_by", models.ForeignKey(
                    blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                    related_name="supplier_invoices_approved", to=settings.AUTH_USER_MODEL
                )),
                ("created_by", models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="supplier_invoices_created", to=settings.AUTH_USER_MODEL
                )),
                ("organization", models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    to="organizations.organizationunit"
                )),
                ("purchase_order", models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="supplier_invoices", to="procurement.purchaseorder"
                )),
                ("recognition_journal", models.OneToOneField(
                    blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                    related_name="ap_invoice_recognition", to="ledger.journalentry"
                )),
                ("supplier", models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="invoices", to="procurement.supplier"
                )),
            ],
            options={
                "ordering": ["-created_at"],
                "unique_together": {("supplier", "supplier_invoice_number")},
            },
        ),

        migrations.CreateModel(
            name="InvoiceMatchResult",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("po_amount", models.DecimalField(decimal_places=2, default=0, max_digits=18)),
                ("received_value", models.DecimalField(decimal_places=2, default=0, max_digits=18)),
                ("invoice_amount", models.DecimalField(decimal_places=2, default=0, max_digits=18)),
                ("result", models.CharField(choices=[("passed","Passed"),("failed","Failed")], max_length=10)),
                ("message", models.TextField(blank=True)),
                ("checked_at", models.DateTimeField(auto_now=True)),
                ("invoice", models.OneToOneField(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="match_result", to="payables.supplierinvoice"
                )),
            ],
        ),

        migrations.CreateModel(
            name="PaymentVoucher",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("reference", models.CharField(max_length=50, unique=True)),
                ("purpose", models.CharField(max_length=500)),
                ("amount_excluding_tax", models.DecimalField(decimal_places=2, default=0, max_digits=18)),
                ("tax_vat_amount", models.DecimalField(decimal_places=2, default=0, max_digits=18)),
                ("amount_including_tax", models.DecimalField(decimal_places=2, default=0, max_digits=18)),
                ("payee_name", models.CharField(max_length=200)),
                ("gross_amount", models.DecimalField(decimal_places=2, max_digits=18)),
                ("total_deductions", models.DecimalField(decimal_places=2, default=0, max_digits=18)),
                ("net_amount", models.DecimalField(decimal_places=2, max_digits=18)),
                ("payment_method", models.CharField(
                    choices=[("bank_transfer","Bank Transfer"),("cheque","Cheque"),("other","Other")],
                    default="bank_transfer", max_length=30
                )),
                ("bank_name", models.CharField(blank=True, max_length=120)),
                ("bank_account_name", models.CharField(blank=True, max_length=150)),
                ("bank_account_number", models.CharField(blank=True, max_length=80)),
                ("status", models.CharField(
                    choices=[
                        ("draft","Draft"),
                        ("submitted","Submitted - Awaiting MDA Approver 1"),
                        ("mda_approved_1","MDA Approver 1 Approved"),
                        ("mda_approved_2","MDA Approved - Sent to AGD"),
                        ("agd_approved_1","AGD Approver 1 Approved"),
                        ("authorized","AGD Approver 2 Approved / Authorized"),
                        ("paid","Paid"),("rejected","Rejected"),("cancelled","Cancelled")
                    ],
                    default="draft", max_length=20
                )),
                ("mda_approved_1_at", models.DateTimeField(blank=True, null=True)),
                ("mda_approved_2_at", models.DateTimeField(blank=True, null=True)),
                ("agd_approved_1_at", models.DateTimeField(blank=True, null=True)),
                ("agd_approved_2_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("approved_at", models.DateTimeField(blank=True, null=True)),
                ("authorized_at", models.DateTimeField(blank=True, null=True)),
                ("paid_at", models.DateTimeField(blank=True, null=True)),
                ("payment_reference", models.CharField(blank=True, max_length=100)),

                ("agd_approver_1", models.ForeignKey(
                    blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                    related_name="payment_vouchers_agd_approved_1", to=settings.AUTH_USER_MODEL
                )),
                ("agd_approver_2", models.ForeignKey(
                    blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                    related_name="payment_vouchers_agd_approved_2", to=settings.AUTH_USER_MODEL
                )),
                ("approved_by", models.ForeignKey(
                    blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                    related_name="payment_vouchers_approved", to=settings.AUTH_USER_MODEL
                )),
                ("authorized_by", models.ForeignKey(
                    blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                    related_name="payment_vouchers_authorized", to=settings.AUTH_USER_MODEL
                )),
                ("budget_line", models.ForeignKey(
                    blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                    related_name="payment_vouchers", to="budget.budgetline"
                )),
                ("invoice", models.OneToOneField(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="payment_voucher", to="payables.supplierinvoice"
                )),
                ("mda_approver_1", models.ForeignKey(
                    blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                    related_name="payment_vouchers_mda_approved_1", to=settings.AUTH_USER_MODEL
                )),
                ("mda_approver_2", models.ForeignKey(
                    blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                    related_name="payment_vouchers_mda_approved_2", to=settings.AUTH_USER_MODEL
                )),
                ("organization", models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    to="organizations.organizationunit"
                )),
                ("prepared_by", models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="payment_vouchers_prepared", to=settings.AUTH_USER_MODEL
                )),
                ("settlement_journal", models.OneToOneField(
                    blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                    related_name="ap_voucher_settlement", to="ledger.journalentry"
                )),
            ],
        ),

        migrations.CreateModel(
            name="PaymentDeduction",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("deduction_type", models.CharField(
                    choices=[
                        ("withholding_tax","Withholding Tax"),
                        ("retention","Retention"),
                        ("other","Other")
                    ],
                    max_length=30
                )),
                ("description", models.CharField(max_length=150)),
                ("amount", models.DecimalField(decimal_places=2, max_digits=18)),
                ("voucher", models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="deductions", to="payables.paymentvoucher"
                )),
            ],
        ),
    ]
