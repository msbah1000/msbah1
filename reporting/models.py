"""Module: models."""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

class ReportDefinition(models.Model):
    """Class: ReportDefinition."""
    TYPES=[('financial','Financial Statement'),('budget','Budget'),('treasury','Treasury'),('revenue','Revenue'),('payroll','Payroll'),('assets','Assets'),('projects','Projects'),('debt','Debt'),('audit','Audit'),('management','Management'),('statutory','Statutory / Consolidated')]
    code=models.CharField(max_length=50,unique=True)
    name=models.CharField(max_length=180)
    report_type=models.CharField(max_length=30,choices=TYPES)
    description=models.TextField(blank=True)
    active=models.BooleanField(default=True)
    """Handle str."""
    def __str__(self): return f'{self.code} - {self.name}'

class ReportRun(models.Model):
    """Class: ReportRun."""
    FORMATS=[('screen','Screen'),('pdf','PDF'),('excel','Excel'),('csv','CSV')]
    report=models.ForeignKey(ReportDefinition,on_delete=models.PROTECT,related_name='runs')
    fiscal_year=models.ForeignKey('ledger.FiscalYear',on_delete=models.PROTECT,null=True,blank=True)
    period=models.ForeignKey('ledger.AccountingPeriod',on_delete=models.PROTECT,null=True,blank=True)
    organization=models.ForeignKey('organizations.OrganizationUnit',on_delete=models.PROTECT,null=True,blank=True)
    output_format=models.CharField(max_length=20,choices=FORMATS,default='screen')
    parameters=models.JSONField(default=dict,blank=True)
    generated_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    generated_at=models.DateTimeField(auto_now_add=True)
    """Class: Meta."""
    class Meta: ordering=['-generated_at']

class ConsolidationGroup(models.Model):
    """Class: ConsolidationGroup."""
    code=models.CharField(max_length=40,unique=True)
    name=models.CharField(max_length=180)
    organizations=models.ManyToManyField('organizations.OrganizationUnit',related_name='consolidation_groups')
    active=models.BooleanField(default=True)
    """Handle str."""
    def __str__(self): return f'{self.code} - {self.name}'

class FinancialStatementLine(models.Model):
    """Class: FinancialStatementLine."""
    STATEMENTS=[('sfp','Statement of Financial Position'),('sfp_perf','Statement of Financial Performance'),('cashflow','Cash Flow Statement'),('netassets','Statement of Changes in Net Assets'),('budget','Budget vs Actual'),('appropriation','Appropriation Accounts')]
    statement_type=models.CharField(max_length=20,choices=STATEMENTS)
    code=models.CharField(max_length=40)
    name=models.CharField(max_length=220)
    sequence=models.PositiveIntegerField(default=10)
    parent=models.ForeignKey('self',on_delete=models.PROTECT,null=True,blank=True,related_name='children')
    sign=models.SmallIntegerField(default=1,help_text='Use 1 or -1 to control presentation sign.')
    active=models.BooleanField(default=True)
    class Meta:
        """Class: Meta."""
        unique_together=('statement_type','code')
        ordering=['statement_type','sequence','code']
    """Handle str."""
    def __str__(self): return f'{self.get_statement_type_display()} / {self.code} - {self.name}'

class FinancialStatementAccountMap(models.Model):
    """Class: FinancialStatementAccountMap."""
    line=models.ForeignKey(FinancialStatementLine,on_delete=models.CASCADE,related_name='account_maps')
    account=models.ForeignKey('coa.Account',on_delete=models.PROTECT,related_name='financial_statement_maps')
    include=models.BooleanField(default=True)
    """Class: Meta."""
    class Meta: unique_together=('line','account')

class InterEntityTransaction(models.Model):
    """Class: InterEntityTransaction."""
    STATUS=[('unmatched','Unmatched'),('matched','Matched'),('disputed','Disputed'),('eliminated','Eliminated')]
    reference=models.CharField(max_length=80,unique=True)
    fiscal_year=models.ForeignKey('ledger.FiscalYear',on_delete=models.PROTECT,related_name='inter_entity_transactions')
    period=models.ForeignKey('ledger.AccountingPeriod',on_delete=models.PROTECT,related_name='inter_entity_transactions')
    source_organization=models.ForeignKey('organizations.OrganizationUnit',on_delete=models.PROTECT,related_name='inter_entity_outgoing')
    counterparty_organization=models.ForeignKey('organizations.OrganizationUnit',on_delete=models.PROTECT,related_name='inter_entity_incoming')
    source_journal=models.ForeignKey('ledger.JournalEntry',on_delete=models.PROTECT,related_name='inter_entity_source_transactions')
    source_account=models.ForeignKey('coa.Account',on_delete=models.PROTECT,related_name='inter_entity_source_accounts')
    counterparty_account=models.ForeignKey('coa.Account',on_delete=models.PROTECT,null=True,blank=True,related_name='inter_entity_counterparty_accounts')
    debit=models.DecimalField(max_digits=22,decimal_places=2,default=0)
    credit=models.DecimalField(max_digits=22,decimal_places=2,default=0)
    status=models.CharField(max_length=20,choices=STATUS,default='unmatched')
    matched_transaction=models.OneToOneField('self',on_delete=models.PROTECT,null=True,blank=True,related_name='matched_by')
    notes=models.TextField(blank=True)
    created_at=models.DateTimeField(auto_now_add=True)
    def clean(self):
        """Handle clean."""
        if self.source_organization_id==self.counterparty_organization_id: raise ValidationError('Inter-entity transaction requires two different Business Entities.')
        if self.debit and self.credit: raise ValidationError('Inter-entity transaction cannot contain both debit and credit.')

class ConsolidationRun(models.Model):
    """Class: ConsolidationRun."""
    STATUS=[('draft','Draft'),('prepared','Prepared'),('reviewed','Reviewed'),('approved','Approved'),('locked','Locked')]
    reference=models.CharField(max_length=60,unique=True)
    group=models.ForeignKey(ConsolidationGroup,on_delete=models.PROTECT,related_name='runs')
    fiscal_year=models.ForeignKey('ledger.FiscalYear',on_delete=models.PROTECT,related_name='consolidation_runs')
    period=models.ForeignKey('ledger.AccountingPeriod',on_delete=models.PROTECT,null=True,blank=True,related_name='consolidation_runs')
    status=models.CharField(max_length=20,choices=STATUS,default='draft')
    prepared_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='consolidations_prepared')
    reviewed_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True,related_name='consolidations_reviewed')
    approved_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True,related_name='consolidations_approved')
    created_at=models.DateTimeField(auto_now_add=True)
    reviewed_at=models.DateTimeField(null=True,blank=True)
    approved_at=models.DateTimeField(null=True,blank=True)
    """Class: Meta."""
    class Meta: unique_together=('group','fiscal_year','period')

class ConsolidationAdjustment(models.Model):
    """Class: ConsolidationAdjustment."""
    TYPES=[('elimination','Inter-entity Elimination'),('reclassification','Reclassification'),('alignment','Accounting Policy Alignment'),('other','Other')]
    run=models.ForeignKey(ConsolidationRun,on_delete=models.CASCADE,related_name='adjustments')
    adjustment_type=models.CharField(max_length=30,choices=TYPES,default='elimination')
    description=models.CharField(max_length=300)
    organization=models.ForeignKey('organizations.OrganizationUnit',on_delete=models.PROTECT,null=True,blank=True)
    account=models.ForeignKey('coa.Account',on_delete=models.PROTECT)
    debit=models.DecimalField(max_digits=22,decimal_places=2,default=0)
    credit=models.DecimalField(max_digits=22,decimal_places=2,default=0)
    source_reference=models.CharField(max_length=120,blank=True)
    created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    created_at=models.DateTimeField(auto_now_add=True)
    def clean(self):
        """Handle clean."""
        if self.debit<0 or self.credit<0: raise ValidationError('Adjustment amounts cannot be negative.')
        if self.debit and self.credit: raise ValidationError('Enter either debit or credit, not both.')
        if not self.debit and not self.credit: raise ValidationError('Adjustment requires a debit or credit.')

class ConsolidationCertification(models.Model):
    """Class: ConsolidationCertification."""
    run=models.OneToOneField(ConsolidationRun,on_delete=models.CASCADE,related_name='certification')
    trial_balance_agreed=models.BooleanField(default=False)
    inter_entity_cleared=models.BooleanField(default=False)
    bank_reconciliations_complete=models.BooleanField(default=False)
    ap_ar_reconciled=models.BooleanField(default=False)
    payroll_reconciled=models.BooleanField(default=False)
    assets_reconciled=models.BooleanField(default=False)
    debt_reconciled=models.BooleanField(default=False)
    budget_actual_agreed=models.BooleanField(default=False)
    notes=models.TextField(blank=True)
    certified_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True)
    certified_at=models.DateTimeField(null=True,blank=True)
    @property
    def ready(self):
        """Handle ready."""
        return all([self.trial_balance_agreed,self.inter_entity_cleared,self.bank_reconciliations_complete,self.ap_ar_reconciled,self.payroll_reconciled,self.assets_reconciled,self.debt_reconciled,self.budget_actual_agreed])
