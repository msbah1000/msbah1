"""Module: models."""
from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Sum

class FiscalYear(models.Model):
    """Class: FiscalYear."""
    name=models.CharField(max_length=20,unique=True)
    start_date=models.DateField()
    end_date=models.DateField()
    is_current=models.BooleanField(default=False)
    is_closed=models.BooleanField(default=False)
    """Handle str."""
    def __str__(self): return self.name

class AccountingPeriod(models.Model):
    """Class: AccountingPeriod."""
    fiscal_year=models.ForeignKey(FiscalYear,on_delete=models.PROTECT,related_name="periods")
    period_no=models.PositiveSmallIntegerField()
    name=models.CharField(max_length=30)
    start_date=models.DateField()
    end_date=models.DateField()
    is_open=models.BooleanField(default=True)
    class Meta:
        """Class: Meta."""
        unique_together=("fiscal_year","period_no")
        ordering=["fiscal_year","period_no"]
    """Handle str."""
    def __str__(self): return f"{self.fiscal_year} - {self.name}"

class PostingConfiguration(models.Model):
    """
    Accounting control accounts used by AP, AR and Treasury.
    One configuration can be Government-wide or specific to an MDA.
    """
    organization=models.OneToOneField(
        "organizations.OrganizationUnit",on_delete=models.PROTECT,
        null=True,blank=True,related_name="ledger_posting_configuration"
    )
    accounts_payable_account=models.ForeignKey(
        "coa.Account",on_delete=models.PROTECT,related_name="cfg_accounts_payable"
    )
    accounts_receivable_account=models.ForeignKey(
        "coa.Account",on_delete=models.PROTECT,related_name="cfg_accounts_receivable"
    )
    input_tax_account=models.ForeignKey(
        "coa.Account",on_delete=models.PROTECT,null=True,blank=True,related_name="cfg_input_tax"
    )
    output_tax_account=models.ForeignKey(
        "coa.Account",on_delete=models.PROTECT,null=True,blank=True,related_name="cfg_output_tax"
    )
    withholding_tax_account=models.ForeignKey(
        "coa.Account",on_delete=models.PROTECT,null=True,blank=True,related_name="cfg_withholding_tax"
    )
    retention_payable_account=models.ForeignKey(
        "coa.Account",on_delete=models.PROTECT,null=True,blank=True,related_name="cfg_retention"
    )
    default_bank_account=models.ForeignKey(
        "coa.Account",on_delete=models.PROTECT,related_name="cfg_default_bank"
    )
    default_expense_account=models.ForeignKey(
        "coa.Account",on_delete=models.PROTECT,null=True,blank=True,
        related_name="cfg_default_expense",
        help_text="Default expense account for payroll posting when no module-specific account is configured.",
    )
    default_liability_account=models.ForeignKey(
        "coa.Account",on_delete=models.PROTECT,null=True,blank=True,
        related_name="cfg_default_liability",
        help_text="Default liability account for payroll posting when no module-specific account is configured.",
    )
    active=models.BooleanField(default=True)
    def __str__(self):
        """Handle str."""
        return f"Posting Configuration - {self.organization or 'Government Default'}"

class JournalEntry(models.Model):
    """Class: JournalEntry."""
    STATUS=[
        ("draft","Draft"),("submitted","Submitted"),("approved","Approved"),
        ("posted","Posted"),("reversed","Reversed"),("cancelled","Cancelled")
    ]
    reference=models.CharField(max_length=50,unique=True)
    date=models.DateField()
    period=models.ForeignKey(AccountingPeriod,on_delete=models.PROTECT)
    description=models.CharField(max_length=250)
    organization=models.ForeignKey("organizations.OrganizationUnit",on_delete=models.PROTECT)
    status=models.CharField(max_length=20,choices=STATUS,default="draft")
    source_module=models.CharField(max_length=50,default="ledger")
    source_reference=models.CharField(max_length=80,blank=True)
    batch_reference=models.CharField(max_length=80,blank=True)
    created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="journals_created")
    approved_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="journals_approved",null=True,blank=True)
    posted_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="journals_posted",null=True,blank=True)
    created_at=models.DateTimeField(auto_now_add=True)
    approved_at=models.DateTimeField(null=True,blank=True)
    posted_at=models.DateTimeField(null=True,blank=True)
    reversal_of=models.OneToOneField("self",on_delete=models.PROTECT,null=True,blank=True,related_name="reversal_entry")
    reversed_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True,related_name="journals_reversed")
    reversal_reason=models.TextField(blank=True)

    class Meta:
        """Class: Meta."""
        ordering=["-date","-id"]

    """Handle str."""
    def __str__(self): return self.reference

    @property
    def total_debit(self):
        """Handle total debit."""
        return self.lines.aggregate(v=Sum("debit"))["v"] or Decimal("0.00")

    @property
    def total_credit(self):
        """Handle total credit."""
        return self.lines.aggregate(v=Sum("credit"))["v"] or Decimal("0.00")

    @property
    def is_balanced(self):
        """Handle is balanced."""
        return self.total_debit == self.total_credit and self.total_debit > 0

    def clean(self):
        """Handle clean."""
        if self.date < self.period.start_date or self.date > self.period.end_date:
            raise ValidationError("Journal date must fall within the selected accounting period.")
        if self.status == "posted" and not self.period.is_open:
            raise ValidationError("Cannot post into a closed accounting period.")

    def save(self,*args,**kwargs):
        """Handle save."""
        if self.pk:
            original=JournalEntry.objects.filter(pk=self.pk).first()
            if original and original.status in {"posted","reversed"}:
                # A posted journal is immutable. The only permitted state transition
                # on the original record is posted -> reversed by the reversal service.
                permitted = (
                    original.status=="posted"
                    and self.status=="reversed"
                    and self.date==original.date
                    and self.period_id==original.period_id
                    and self.description==original.description
                    and self.organization_id==original.organization_id
                    and self.source_module==original.source_module
                    and self.source_reference==original.source_reference
                )
                if not permitted:
                    raise ValidationError("Posted/reversed journals are immutable. Use a reversal journal.")
        return super().save(*args,**kwargs)

    def delete(self,*args,**kwargs):
        """Handle delete."""
        if self.status in {"posted","reversed"}:
            raise ValidationError("Posted/reversed journals cannot be deleted.")
        return super().delete(*args,**kwargs)

class JournalLine(models.Model):
    """Class: JournalLine."""
    journal=models.ForeignKey(JournalEntry,on_delete=models.CASCADE,related_name="lines")
    account=models.ForeignKey("coa.Account",on_delete=models.PROTECT)
    description=models.CharField(max_length=250,blank=True)
    debit=models.DecimalField(max_digits=22,decimal_places=2,default=0)
    credit=models.DecimalField(max_digits=22,decimal_places=2,default=0)
    fund=models.ForeignKey("coa.AccountingDimension",on_delete=models.PROTECT,null=True,blank=True,related_name="journal_fund_lines")
    programme=models.ForeignKey("coa.AccountingDimension",on_delete=models.PROTECT,null=True,blank=True,related_name="journal_programme_lines")
    project=models.ForeignKey("coa.AccountingDimension",on_delete=models.PROTECT,null=True,blank=True,related_name="journal_project_lines")
    funding_source=models.ForeignKey("coa.AccountingDimension",on_delete=models.PROTECT,null=True,blank=True,related_name="journal_funding_lines")
    cost_centre=models.ForeignKey("coa.AccountingDimension",on_delete=models.PROTECT,null=True,blank=True,related_name="journal_cost_centre_lines")
    function=models.ForeignKey("coa.AccountingDimension",on_delete=models.PROTECT,null=True,blank=True,related_name="journal_function_lines")
    economic=models.ForeignKey("coa.AccountingDimension",on_delete=models.PROTECT,null=True,blank=True,related_name="journal_economic_lines")
    location=models.ForeignKey("coa.AccountingDimension",on_delete=models.PROTECT,null=True,blank=True,related_name="journal_location_lines")
    counterparty=models.ForeignKey("coa.AccountingDimension",on_delete=models.PROTECT,null=True,blank=True,related_name="journal_counterparty_lines")

    def clean(self):
        """Handle clean."""
        if self.debit < 0 or self.credit < 0:
            raise ValidationError("Debit and credit cannot be negative.")
        if self.debit > 0 and self.credit > 0:
            raise ValidationError("A journal line cannot contain both debit and credit.")
        if self.debit == 0 and self.credit == 0:
            raise ValidationError("Enter a debit or credit amount.")
        if not self.account.posting_allowed:
            raise ValidationError("Posting is not allowed to this account.")
        from coa.services import validate_coding_block
        validate_coding_block(
            account=self.account,
            organization=self.journal.organization,
            module=self.journal.source_module or "ledger",
            transaction_type="journal",
            fund=self.fund,
            programme=self.programme,
            project=self.project,
            function=self.function,
            economic=self.economic,
            funding_source=self.funding_source,
            location=self.location,
            cost_centre=self.cost_centre,
            counterparty=self.counterparty,
        )

    def save(self,*args,**kwargs):
        """Handle save."""
        if self.journal_id:
            status=JournalEntry.objects.filter(pk=self.journal_id).values_list("status",flat=True).first()
            if status in {"posted","reversed"}:
                raise ValidationError("Journal lines cannot be changed after posting.")
        return super().save(*args,**kwargs)

    def delete(self,*args,**kwargs):
        """Handle delete."""
        if self.journal_id and self.journal.status in {"posted","reversed"}:
            raise ValidationError("Journal lines cannot be deleted after posting.")
        return super().delete(*args,**kwargs)

class LedgerCloseChecklist(models.Model):
    """Class: LedgerCloseChecklist."""
    period=models.OneToOneField(AccountingPeriod,on_delete=models.PROTECT,related_name="close_checklist")
    bank_reconciled=models.BooleanField(default=False)
    ap_reconciled=models.BooleanField(default=False)
    ar_reconciled=models.BooleanField(default=False)
    payroll_posted=models.BooleanField(default=False)
    revenue_reconciled=models.BooleanField(default=False)
    suspense_cleared=models.BooleanField(default=False)
    reviewed_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True)
    reviewed_at=models.DateTimeField(null=True,blank=True)
    @property
    def ready_to_close(self):
        """Handle ready to close."""
        return all([
            self.bank_reconciled,self.ap_reconciled,self.ar_reconciled,
            self.payroll_posted,self.revenue_reconciled,self.suspense_cleared
        ])
