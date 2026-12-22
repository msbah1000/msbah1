"""Module: models.
"""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

class GovernmentBankAccount(models.Model):
    """GovernmentBankAccount."""
    ACCOUNT_TYPES = [
        ("tsa","Treasury Single Account"),
        ("operational","Operational"),
        ("project","Project"),
        ("revenue","Revenue"),
        ("payroll","Payroll"),
        ("other","Other"),
    ]
    STATUS = [("active","Active"),("suspended","Suspended"),("closed","Closed")]

    account_code = models.CharField(max_length=40, unique=True)
    bank_name = models.CharField(max_length=150)
    account_name = models.CharField(max_length=180)
    account_number = models.CharField(max_length=100)
    currency = models.CharField(max_length=10, default="GMD")
    account_type = models.CharField(max_length=20, choices=ACCOUNT_TYPES, default="operational")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, null=True, blank=True)
    opening_balance = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    current_balance = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="active")
    is_primary_treasury_account = models.BooleanField(default=False)
    is_tsa_member = models.BooleanField(default=False)
    parent_tsa_account = models.ForeignKey(
        "self", on_delete=models.PROTECT, null=True, blank=True,
        related_name="tsa_member_accounts"
    )
    gl_account = models.ForeignKey(
        "coa.Account", on_delete=models.PROTECT, null=True, blank=True,
        related_name="government_bank_accounts",
        help_text="Natural account representing this bank account in the General Ledger."
    )
    bank_identifier = models.CharField(max_length=50, blank=True, help_text="Bank/BIC/clearing identifier.")
    iban_or_local_code = models.CharField(max_length=100, blank=True)
    allow_payments = models.BooleanField(default=True)
    allow_receipts = models.BooleanField(default=True)
    minimum_operating_balance = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    last_reconciled_date = models.DateField(null=True, blank=True)
    opened_date = models.DateField(null=True, blank=True)
    closed_date = models.DateField(null=True, blank=True)

    class Meta:
        """Meta."""
        unique_together = ("bank_name", "account_number")
        ordering = ["bank_name","account_name"]

    def __str__(self):
        """str."""
        return f"{self.account_code} - {self.bank_name} / {self.account_name}"

    def clean(self):
        """clean."""
        if self.is_primary_treasury_account and self.account_type != "tsa":
            raise ValidationError("Primary Treasury account must be a Treasury Single Account.")
        if self.parent_tsa_account_id:
            if self.parent_tsa_account_id == self.pk:
                raise ValidationError("A bank account cannot be its own parent TSA account.")
            if self.parent_tsa_account.account_type != "tsa":
                raise ValidationError("Parent account must be a Treasury Single Account.")
        if self.closed_date and self.status != "closed":
            raise ValidationError("Closed date may only be entered for a closed bank account.")
        if self.minimum_operating_balance < 0:
            raise ValidationError("Minimum operating balance cannot be negative.")

class CashPosition(models.Model):
    """CashPosition."""
    position_date = models.DateField()
    bank_account = models.ForeignKey(GovernmentBankAccount, on_delete=models.PROTECT, related_name="cash_positions")
    opening_balance = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    inflows = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    outflows = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    closing_balance = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    prepared_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Meta."""
        unique_together = ("position_date","bank_account")
        ordering = ["-position_date"]

    def clean(self):
        """clean."""
        expected = self.opening_balance + self.inflows - self.outflows
        if self.closing_balance != expected:
            raise ValidationError(f"Closing balance must equal opening + inflows - outflows ({expected}).")

class PaymentBatch(models.Model):
    """PaymentBatch."""
    STATUS = [
        ("draft","Draft"),
        ("submitted","Submitted"),
        ("approved","Approved"),
        ("released","Released to Bank"),
        ("completed","Completed"),
        ("rejected","Rejected"),
        ("cancelled","Cancelled"),
    ]
    reference = models.CharField(max_length=50, unique=True)
    bank_account = models.ForeignKey(GovernmentBankAccount, on_delete=models.PROTECT, related_name="payment_batches")
    batch_date = models.DateField()
    description = models.CharField(max_length=250)
    total_amount = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    bank_reference = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    prepared_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="treasury_batches_prepared")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="treasury_batches_approved")
    released_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="treasury_batches_released")
    prepared_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    released_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        """str."""
        return self.reference

class PaymentBatchItem(models.Model):
    """PaymentBatchItem."""
    batch = models.ForeignKey(PaymentBatch, on_delete=models.CASCADE, related_name="items")
    voucher = models.OneToOneField("payables.PaymentVoucher", on_delete=models.PROTECT, related_name="treasury_batch_item")
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    bank_reference = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=20, choices=[
        ("pending","Pending"),
        ("released","Released"),
        ("paid","Paid"),
        ("failed","Failed"),
    ], default="pending")

    def clean(self):
        """clean."""
        if self.voucher_id and self.amount != self.voucher.net_amount:
            raise ValidationError("Batch item amount must equal the payment voucher net amount.")

class BankStatement(models.Model):
    """BankStatement."""
    STATUS = [("draft","Draft"),("imported","Imported"),("reconciled","Reconciled")]
    reference = models.CharField(max_length=50, unique=True)
    bank_account = models.ForeignKey(GovernmentBankAccount, on_delete=models.PROTECT, related_name="statements")
    statement_date = models.DateField()
    opening_balance = models.DecimalField(max_digits=20, decimal_places=2)
    closing_balance = models.DecimalField(max_digits=20, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    imported_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    imported_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """str."""
        return self.reference

class BankStatementLine(models.Model):
    """BankStatementLine."""
    statement = models.ForeignKey(BankStatement, on_delete=models.CASCADE, related_name="lines")
    transaction_date = models.DateField()
    value_date = models.DateField(null=True, blank=True)
    bank_reference = models.CharField(max_length=120, blank=True)
    description = models.CharField(max_length=250)
    debit = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    credit = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    matched = models.BooleanField(default=False)
    matched_payment = models.ForeignKey(PaymentBatchItem, on_delete=models.SET_NULL, null=True, blank=True, related_name="bank_lines")
    matched_source_module = models.CharField(max_length=60, blank=True)
    matched_source_reference = models.CharField(max_length=120, blank=True)

    def clean(self):
        """clean."""
        if self.debit < 0 or self.credit < 0:
            raise ValidationError("Debit and credit cannot be negative.")
        if self.debit > 0 and self.credit > 0:
            raise ValidationError("A statement line cannot have both debit and credit.")

    @property
    def amount(self):
        """amount."""
        return self.credit - self.debit

class BankReconciliation(models.Model):
    """BankReconciliation."""
    STATUS = [("draft","Draft"),("reviewed","Reviewed"),("approved","Approved")]
    reference = models.CharField(max_length=50, unique=True)
    bank_account = models.ForeignKey(GovernmentBankAccount, on_delete=models.PROTECT, related_name="reconciliations")
    statement = models.OneToOneField(BankStatement, on_delete=models.PROTECT, related_name="reconciliation")
    reconciliation_date = models.DateField()
    book_balance = models.DecimalField(max_digits=20, decimal_places=2)
    statement_balance = models.DecimalField(max_digits=20, decimal_places=2)
    outstanding_payments = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    deposits_in_transit = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    other_adjustments = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    adjusted_bank_balance = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    difference = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    prepared_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="bank_reconciliations_prepared")
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="bank_reconciliations_reviewed")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="bank_reconciliations_approved")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """str."""
        return self.reference

    def clean(self):
        """clean."""
        expected = self.statement_balance - self.outstanding_payments + self.deposits_in_transit + self.other_adjustments
        if self.adjusted_bank_balance != expected:
            raise ValidationError("Adjusted bank balance does not match reconciliation formula.")
        if self.difference != self.book_balance - self.adjusted_bank_balance:
            raise ValidationError("Difference must equal book balance minus adjusted bank balance.")


class TreasuryCashForecast(models.Model):
    """TreasuryCashForecast."""
    STATUS=[("draft","Draft"),("approved","Approved"),("locked","Locked")]
    reference=models.CharField(max_length=60,unique=True)
    fiscal_year=models.ForeignKey("ledger.FiscalYear",on_delete=models.PROTECT,related_name="treasury_cash_forecasts")
    forecast_date=models.DateField()
    horizon_days=models.PositiveIntegerField(default=90)
    organization=models.ForeignKey(
        "organizations.OrganizationUnit",on_delete=models.PROTECT,null=True,blank=True,
        related_name="treasury_cash_forecasts",
        help_text="Blank means consolidated Government forecast."
    )
    opening_cash=models.DecimalField(max_digits=22,decimal_places=2,default=0)
    expected_inflows=models.DecimalField(max_digits=22,decimal_places=2,default=0)
    expected_outflows=models.DecimalField(max_digits=22,decimal_places=2,default=0)
    minimum_cash_buffer=models.DecimalField(max_digits=22,decimal_places=2,default=0)
    status=models.CharField(max_length=20,choices=STATUS,default="draft")
    prepared_by = models.ForeignKey(
    settings.AUTH_USER_MODEL,
    on_delete=models.PROTECT,
    related_name="treasury_cash_forecasts_prepared",
)
    approved_by = models.ForeignKey(
    settings.AUTH_USER_MODEL,
    on_delete=models.PROTECT,
    null=True,
    blank=True,
    related_name="treasury_cash_forecasts_approved",
)
    created_at=models.DateTimeField(auto_now_add=True)
    approved_at=models.DateTimeField(null=True,blank=True)

    @property
    def projected_closing_cash(self):
        """projected closing cash."""
        return self.opening_cash+self.expected_inflows-self.expected_outflows

    @property
    def projected_surplus_deficit(self):
        """projected surplus deficit."""
        return self.projected_closing_cash-self.minimum_cash_buffer

    def __str__(self):
        """str."""
        return self.reference


class TreasuryCashForecastLine(models.Model):
    """TreasuryCashForecastLine."""
    TYPES=[("inflow","Inflow"),("outflow","Outflow")]
    forecast=models.ForeignKey(TreasuryCashForecast,on_delete=models.CASCADE,related_name="lines")
    cash_date=models.DateField()
    line_type=models.CharField(max_length=10,choices=TYPES)
    category=models.CharField(max_length=100)
    description=models.CharField(max_length=250)
    amount=models.DecimalField(max_digits=22,decimal_places=2)
    source_module=models.CharField(max_length=60,blank=True)
    source_reference=models.CharField(max_length=100,blank=True)

    def clean(self):
        """clean."""
        if self.amount <= 0:
            raise ValidationError("Forecast amount must be greater than zero.")


class PaymentSchedule(models.Model):
    """PaymentSchedule."""
    PRIORITY=[
        (1,"Critical / Statutory"),
        (2,"High"),
        (3,"Normal"),
        (4,"Low"),
    ]
    STATUS=[
        ("queued","Queued"),("approved","Approved"),("batched","Batched"),
        ("paid","Paid"),("deferred","Deferred"),("cancelled","Cancelled")
    ]
    reference=models.CharField(max_length=60,unique=True)
    voucher=models.OneToOneField("payables.PaymentVoucher",on_delete=models.PROTECT,related_name="treasury_schedule")
    scheduled_date=models.DateField()
    priority=models.PositiveSmallIntegerField(choices=PRIORITY,default=3)
    reason=models.CharField(max_length=250,blank=True)
    status=models.CharField(max_length=20,choices=STATUS,default="queued")
    scheduled_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="treasury_payments_scheduled")
    approved_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True,related_name="treasury_schedules_approved")
    created_at=models.DateTimeField(auto_now_add=True)

    class Meta:
        """Meta."""
        ordering=["scheduled_date","priority","id"]

    def clean(self):
        """clean."""
        if self.voucher_id and self.voucher.status != "authorized":
            raise ValidationError("Only fully authorized vouchers can enter the Treasury payment schedule.")


class TreasuryTransfer(models.Model):
    """TreasuryTransfer."""
    STATUS=[
        ("draft","Draft"),("submitted","Submitted"),("approved","Approved"),
        ("executed","Executed"),("rejected","Rejected"),("cancelled","Cancelled")
    ]
    reference=models.CharField(max_length=60,unique=True)
    transfer_date=models.DateField()
    from_account=models.ForeignKey(GovernmentBankAccount,on_delete=models.PROTECT,related_name="outgoing_treasury_transfers")
    to_account=models.ForeignKey(GovernmentBankAccount,on_delete=models.PROTECT,related_name="incoming_treasury_transfers")
    amount=models.DecimalField(max_digits=22,decimal_places=2)
    purpose=models.CharField(max_length=250)
    status=models.CharField(max_length=20,choices=STATUS,default="draft")
    prepared_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="treasury_transfers_prepared")
    approved_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True,related_name="treasury_transfers_approved")
    executed_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True,related_name="treasury_transfers_executed")
    submitted_at=models.DateTimeField(null=True,blank=True)
    approved_at=models.DateTimeField(null=True,blank=True)
    executed_at=models.DateTimeField(null=True,blank=True)
    journal=models.OneToOneField("ledger.JournalEntry",on_delete=models.PROTECT,null=True,blank=True,related_name="treasury_transfer")

    def clean(self):
        """clean."""
        if self.from_account_id == self.to_account_id:
            raise ValidationError("Source and destination bank accounts must be different.")
        if self.amount <= 0:
            raise ValidationError("Transfer amount must be greater than zero.")
        if self.from_account_id and self.amount > self.from_account.current_balance:
            raise ValidationError("Transfer exceeds available source-account cash.")


class BankStatementImport(models.Model):
    """BankStatementImport."""
    FORMATS=[("csv","CSV"),("manual","Manual"),("api","Bank API")]
    STATUS=[("uploaded","Uploaded"),("validated","Validated"),("processed","Processed"),("failed","Failed")]
    reference=models.CharField(max_length=60,unique=True)
    bank_account=models.ForeignKey(GovernmentBankAccount,on_delete=models.PROTECT,related_name="statement_imports")
    source_format=models.CharField(max_length=20,choices=FORMATS,default="csv")
    source_file=models.FileField(upload_to="treasury/bank_statements/",null=True,blank=True)
    source_hash=models.CharField(max_length=64,blank=True,db_index=True)
    row_count=models.PositiveIntegerField(default=0)
    status=models.CharField(max_length=20,choices=STATUS,default="uploaded")
    error_message=models.TextField(blank=True)
    imported_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    imported_at=models.DateTimeField(auto_now_add=True)
    processed_at=models.DateTimeField(null=True,blank=True)


class ReconciliationException(models.Model):
    """ReconciliationException."""
    TYPES=[
        ("unmatched_bank","Unmatched Bank Transaction"),
        ("unmatched_book","Unmatched Book Transaction"),
        ("amount_mismatch","Amount Mismatch"),
        ("duplicate","Possible Duplicate"),
        ("date_mismatch","Date Mismatch"),
        ("other","Other"),
    ]
    STATUS=[("open","Open"),("investigating","Investigating"),("resolved","Resolved"),("waived","Waived")]
    bank_account=models.ForeignKey(GovernmentBankAccount,on_delete=models.PROTECT,related_name="reconciliation_exceptions")
    statement_line=models.ForeignKey(BankStatementLine,on_delete=models.CASCADE,null=True,blank=True,related_name="exceptions")
    exception_type=models.CharField(max_length=30,choices=TYPES)
    description=models.CharField(max_length=300)
    amount=models.DecimalField(max_digits=22,decimal_places=2,default=0)
    status=models.CharField(max_length=20,choices=STATUS,default="open")
    assigned_to=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True,related_name="treasury_reconciliation_exceptions")
    resolution=models.TextField(blank=True)
    created_at=models.DateTimeField(auto_now_add=True)
    resolved_at=models.DateTimeField(null=True,blank=True)


class DailyTreasuryPosition(models.Model):
    """DailyTreasuryPosition."""
    position_date=models.DateField(unique=True)
    total_bank_cash=models.DecimalField(max_digits=22,decimal_places=2,default=0)
    scheduled_payments=models.DecimalField(max_digits=22,decimal_places=2,default=0)
    forecast_inflows=models.DecimalField(max_digits=22,decimal_places=2,default=0)
    forecast_outflows=models.DecimalField(max_digits=22,decimal_places=2,default=0)
    minimum_buffer=models.DecimalField(max_digits=22,decimal_places=2,default=0)
    available_cash=models.DecimalField(max_digits=22,decimal_places=2,default=0)
    calculated_at=models.DateTimeField(auto_now=True)

    def __str__(self):
        """str."""
        return str(self.position_date)
