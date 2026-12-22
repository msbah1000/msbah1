"""Module: models.
"""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

class KPIModel(models.Model):
    """KPIModel."""
    TYPES=[("financial","Financial"),("budget","Budget"),("revenue","Revenue"),("treasury","Treasury"),("procurement","Procurement"),("payroll","Payroll"),("debt","Debt"),("project","Project"),("hr","Human Resources"),("compliance","Compliance")]
    code=models.CharField(max_length=60,unique=True)
    name=models.CharField(max_length=200)
    kpi_type=models.CharField(max_length=30,choices=TYPES)
    description=models.TextField(blank=True)
    unit=models.CharField(max_length=40,default="number")
    target_value=models.DecimalField(max_digits=24,decimal_places=4,null=True,blank=True)
    warning_threshold=models.DecimalField(max_digits=24,decimal_places=4,null=True,blank=True)
    critical_threshold=models.DecimalField(max_digits=24,decimal_places=4,null=True,blank=True)
    active=models.BooleanField(default=True)

class AnalyticsSnapshot(models.Model):
    """AnalyticsSnapshot."""
    TYPES=[("daily","Daily"),("monthly","Monthly"),("quarterly","Quarterly"),("annual","Annual"),("ad_hoc","Ad Hoc")]
    reference=models.CharField(max_length=80,unique=True)
    snapshot_type=models.CharField(max_length=20,choices=TYPES)
    snapshot_date=models.DateField()
    fiscal_year=models.ForeignKey("ledger.FiscalYear",on_delete=models.PROTECT,null=True,blank=True,related_name="analytics_snapshots")
    organization=models.ForeignKey("organizations.OrganizationUnit",on_delete=models.PROTECT,null=True,blank=True,related_name="analytics_snapshots")
    generated_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True,related_name="analytics_snapshots_generated")
    generated_at=models.DateTimeField(auto_now_add=True)
    payload=models.JSONField(default=dict)
    certified=models.BooleanField(default=False)
    class Meta:
        """Meta."""
        ordering=["-snapshot_date","-generated_at"]

class KPIResult(models.Model):
    """KPIResult."""
    snapshot=models.ForeignKey(AnalyticsSnapshot,on_delete=models.CASCADE,related_name="kpi_results")
    kpi=models.ForeignKey(KPIModel,on_delete=models.PROTECT,related_name="results")
    value=models.DecimalField(max_digits=24,decimal_places=4)
    numerator=models.DecimalField(max_digits=24,decimal_places=4,null=True,blank=True)
    denominator=models.DecimalField(max_digits=24,decimal_places=4,null=True,blank=True)
    status=models.CharField(max_length=20,blank=True)
    notes=models.CharField(max_length=300,blank=True)
    class Meta:
        """Meta."""
        unique_together=("snapshot","kpi")

class FiscalDataMart(models.Model):
    """FiscalDataMart."""
    snapshot=models.ForeignKey(AnalyticsSnapshot,on_delete=models.CASCADE,related_name="fiscal_rows")
    organization=models.ForeignKey("organizations.OrganizationUnit",on_delete=models.PROTECT,null=True,blank=True)
    account_code=models.CharField(max_length=40)
    fund_code=models.CharField(max_length=30,blank=True)
    programme_code=models.CharField(max_length=30,blank=True)
    project_code=models.CharField(max_length=30,blank=True)
    function_code=models.CharField(max_length=30,blank=True)
    economic_code=models.CharField(max_length=30,blank=True)
    funding_source_code=models.CharField(max_length=30,blank=True)
    location_code=models.CharField(max_length=30,blank=True)
    cost_centre_code=models.CharField(max_length=30,blank=True)
    counterparty_code=models.CharField(max_length=30,blank=True)
    debit=models.DecimalField(max_digits=24,decimal_places=2,default=0)
    credit=models.DecimalField(max_digits=24,decimal_places=2,default=0)
    balance=models.DecimalField(max_digits=24,decimal_places=2,default=0)
    class Meta:
        """Meta."""
        indexes=[models.Index(fields=["snapshot","organization"]),models.Index(fields=["account_code"]),models.Index(fields=["economic_code"]),models.Index(fields=["programme_code"])]

class BudgetExecutionMart(models.Model):
    """BudgetExecutionMart."""
    snapshot=models.ForeignKey(AnalyticsSnapshot,on_delete=models.CASCADE,related_name="budget_rows")
    organization=models.ForeignKey("organizations.OrganizationUnit",on_delete=models.PROTECT)
    budget_line_id=models.PositiveBigIntegerField()
    fund_code=models.CharField(max_length=30,blank=True)
    project_code=models.CharField(max_length=30,blank=True)
    economic_code=models.CharField(max_length=30,blank=True)
    funding_source_code=models.CharField(max_length=30,blank=True)
    original_budget=models.DecimalField(max_digits=24,decimal_places=2,default=0)
    revised_budget=models.DecimalField(max_digits=24,decimal_places=2,default=0)
    commitments=models.DecimalField(max_digits=24,decimal_places=2,default=0)
    actual=models.DecimalField(max_digits=24,decimal_places=2,default=0)
    available=models.DecimalField(max_digits=24,decimal_places=2,default=0)
    execution_percent=models.DecimalField(max_digits=10,decimal_places=4,default=0)

class PublicDataExtract(models.Model):
    """PublicDataExtract."""
    STATUS=[("draft","Draft"),("approved","Approved"),("published","Published"),("withdrawn","Withdrawn")]
    reference=models.CharField(max_length=80,unique=True)
    title=models.CharField(max_length=250)
    description=models.TextField(blank=True)
    fiscal_year=models.ForeignKey("ledger.FiscalYear",on_delete=models.PROTECT,null=True,blank=True)
    data=models.JSONField(default=list)
    status=models.CharField(max_length=20,choices=STATUS,default="draft")
    contains_personal_data=models.BooleanField(default=False)
    contains_bank_details=models.BooleanField(default=False)
    contains_security_data=models.BooleanField(default=False)
    prepared_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="public_data_extracts_prepared")
    approved_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True,related_name="public_data_extracts_approved")
    created_at=models.DateTimeField(auto_now_add=True)
    published_at=models.DateTimeField(null=True,blank=True)
    def clean(self):
        """clean."""
        if self.status in {"approved","published"} and (self.contains_personal_data or self.contains_bank_details or self.contains_security_data):
            raise ValidationError("Sensitive data extract cannot be approved or published.")

class DashboardDefinition(models.Model):
    """DashboardDefinition."""
    AUDIENCE=[("mda","MDA"),("agd","Accountant General"),("mofea","Ministry of Finance"),("executive","Executive"),("public","Public")]
    code=models.CharField(max_length=60,unique=True)
    name=models.CharField(max_length=200)
    audience=models.CharField(max_length=20,choices=AUDIENCE)
    description=models.TextField(blank=True)
    kpis=models.ManyToManyField(KPIModel,blank=True,related_name="dashboards")
    active=models.BooleanField(default=True)
