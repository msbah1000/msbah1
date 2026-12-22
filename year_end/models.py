"""Module: models.
"""
from django.conf import settings
from django.db import models
from django.core.exceptions import ValidationError

class YearEndChecklist(models.Model):
    """YearEndChecklist."""
    STATUS = [("draft","Draft"),("submitted","Submitted"),("certified","Certified")]
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT)
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT)
    trial_balance_agreed = models.BooleanField(default=False)
    journals_complete = models.BooleanField(default=False)
    bank_reconciliations_complete = models.BooleanField(default=False)
    ap_ar_reconciled = models.BooleanField(default=False)
    payroll_reconciled = models.BooleanField(default=False)
    assets_reconciled = models.BooleanField(default=False)
    debt_reconciled = models.BooleanField(default=False)
    commitments_reviewed = models.BooleanField(default=False)
    advances_reviewed = models.BooleanField(default=False)
    budget_actual_agreed = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    prepared_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="year_end_checklists_prepared")
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="year_end_checklists_reviewed")
    certified_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="year_end_checklists_certified")
    certified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        """Meta."""
        unique_together = ("fiscal_year", "organization")

    def complete(self):
        """complete."""
        names = [
            "trial_balance_agreed","journals_complete","bank_reconciliations_complete",
            "ap_ar_reconciled","payroll_reconciled","assets_reconciled","debt_reconciled",
            "commitments_reviewed","advances_reviewed","budget_actual_agreed"
        ]
        return all(getattr(self, x) for x in names)


class PeriodCloseRecord(models.Model):
    """PeriodCloseRecord."""
    ACTIONS = [("soft_close","Soft Close"),("final_close","Final Close"),("reopen","Reopen")]
    period = models.ForeignKey("ledger.AccountingPeriod", on_delete=models.PROTECT, related_name="close_records")
    action = models.CharField(max_length=20, choices=ACTIONS)
    reason = models.TextField(blank=True)
    performed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="period_close_actions")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="period_close_approvals")
    performed_at = models.DateTimeField(auto_now_add=True)


class FiscalYearCloseRecord(models.Model):
    """FiscalYearCloseRecord."""
    STATUS = [("draft","Draft"),("validated","Validated"),("closed","Closed"),("reopened","Reopened")]
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT, related_name="year_close_records")
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    reason = models.TextField(blank=True)
    validation_results = models.JSONField(default=dict, blank=True)
    performed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="fiscal_year_close_actions")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="fiscal_year_close_approvals")
    performed_at = models.DateTimeField(auto_now_add=True)


class AppropriationSnapshot(models.Model):
    """AppropriationSnapshot."""
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT)
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT)
    generated_at = models.DateTimeField(auto_now_add=True)
    generated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    data = models.JSONField(default=list)
    certified = models.BooleanField(default=False)
    certification_reference = models.CharField(max_length=100, blank=True)


class FinancialStatementNote(models.Model):
    """FinancialStatementNote."""
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT)
    organization = models.ForeignKey("organizations.OrganizationUnit", null=True, blank=True, on_delete=models.PROTECT)
    note_number = models.CharField(max_length=30)
    title = models.CharField(max_length=250)
    accounting_policy = models.TextField(blank=True)
    narrative = models.TextField(blank=True)
    disclosure_data = models.JSONField(default=dict, blank=True)
    prepared_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="financial_notes_prepared")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="financial_notes_approved")
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        """Meta."""
        unique_together = ("fiscal_year", "organization", "note_number")


class FinancialStatementSnapshot(models.Model):
    """FinancialStatementSnapshot."""
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT)
    organization = models.ForeignKey("organizations.OrganizationUnit", null=True, blank=True, on_delete=models.PROTECT)
    statement_type = models.CharField(max_length=50)
    version = models.PositiveIntegerField(default=1)
    payload = models.JSONField(default=dict)
    certified = models.BooleanField(default=False)
    certified_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT)
    certified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Meta."""
        unique_together = ("fiscal_year", "organization", "statement_type", "version")
