"""Module: services.
"""
from decimal import Decimal
from django.db.models import Q
from budget.models import BudgetLine
from commitments.models import Commitment
from procurement.models import PurchaseRequisition, PurchaseOrder, Supplier
from payables.models import SupplierInvoice, PaymentVoucher
from treasury.models import GovernmentBankAccount, PaymentBatch
from revenue.models import RevenueAssessment, RevenueCollection, Payer
from payroll.models import Employee, PayrollRun
from assets.models import Asset, InventoryItem
from projects.models import Project
from debt.models import LoanAgreement
from advances.models import StaffAdvance, StaffClaim
from audit_compliance.models import AuditFinding, AnomalyAlert
from system_admin.models import Notification

ZERO = Decimal("0.00")

MODULES = [
    {"name":"Dashboard","url_name":"portal:dashboard","group":"Core","icon":"◫"},
    {"name":"My Workflow","url_name":"workflow_engine:dashboard","group":"Core","icon":"✓"},
    {"name":"Budget Preparation","url_name":"budget_preparation:dashboard","group":"Public Finance","icon":"▦"},
    {"name":"Budget Execution","url_name":"budget:dashboard","group":"Public Finance","icon":"◩"},
    {"name":"Commitments","url_name":"commitments:dashboard","group":"Public Finance","icon":"✓"},
    {"name":"Chart of Accounts","url_name":"coa:dashboard","group":"Accounting","icon":"▦"},
    {"name":"General Ledger","url_name":"ledger:dashboard","group":"Accounting","icon":"▥"},
    {"name":"Procurement","url_name":"procurement:dashboard","group":"Expenditure","icon":"🛒"},
    {"name":"Contract Management","url_name":"contracts:dashboard","group":"Expenditure","icon":"▧"},
    {"name":"Accounts Receivable","url_name":"receivables:dashboard","group":"Accounting","icon":"▤"},
    {"name":"Accounts Payable","url_name":"payables:dashboard","group":"Expenditure","icon":"▣"},
    {"name":"Treasury & Banking","url_name":"treasury:dashboard","group":"Cash & Banking","icon":"🏦"},
    {"name":"Cash Planning","url_name":"cash_planning:dashboard","group":"Cash & Banking","icon":"◫"},
    {"name":"Revenue Administration","url_name":"revenue_admin:dashboard","group":"Revenue","icon":"▤"},
    {"name":"Revenue Collection","url_name":"revenue:dashboard","group":"Revenue","icon":"↗"},
    {"name":"Human Resources","url_name":"hrmis:dashboard","group":"People & Payroll","icon":"◧"},
    {"name":"Payroll","url_name":"payroll:dashboard","group":"People & Payroll","icon":"👥"},
    {"name":"Pensions & Benefits","url_name":"pensions:dashboard","group":"People & Payroll","icon":"◉"},
    {"name":"Assets & Inventory","url_name":"assets:dashboard","group":"Assets","icon":"□"},
    {"name":"Projects & Donor Funds","url_name":"projects:dashboard","group":"Projects","icon":"◆"},
    {"name":"Public Debt","url_name":"debt:dashboard","group":"Debt","icon":"◈"},
    {"name":"Advances & Petty Cash","url_name":"advances:dashboard","group":"Expenditure","icon":"↻"},
    {"name":"Financial Reporting","url_name":"reporting:dashboard","group":"Reporting","icon":"▥"},
    {"name":"Official Documents","url_name":"official_docs:dashboard","group":"Reporting","icon":"▤"},
    {"name":"Audit, Risk & Alerts","url_name":"audit_compliance:dashboard","group":"Assurance","icon":"⚠"},
    {"name":"System Administration","url_name":"system_admin:dashboard","group":"Administration","icon":"⚙"},
]

ROLE_DASHBOARDS = {
    "System Administrator":"system_admin:dashboard",
    "Budget Officer":"budget:dashboard",
    "Budget Approver":"budget:dashboard",
    "Procurement Officer":"procurement:dashboard",
    "Procurement Approver":"procurement:dashboard",
    "Accounts Payable Officer":"payables:dashboard",
    "Accounts Payable Approver":"payables:dashboard",
    "Treasury Officer":"treasury:dashboard",
    "Payroll Officer":"payroll:dashboard",
    "Internal Auditor":"audit_compliance:dashboard",
    "Executive Viewer":"reporting:dashboard",
}

def role_landing(user):
    """role landing."""
    if user.is_superuser:
        return "portal:dashboard"
    names = set(user.groups.values_list("name", flat=True))
    for group, url in ROLE_DASHBOARDS.items():
        if group in names:
            return url
    return "portal:dashboard"

def executive_kpis(user=None):
    """executive kpis."""
    return {
        "budget_lines": BudgetLine.objects.count(),
        "open_commitments": Commitment.objects.filter(status__in=["submitted","approved","partially_liquidated"]).count(),
        "pending_requisitions": PurchaseRequisition.objects.filter(status="submitted").count(),
        "approved_invoices": SupplierInvoice.objects.filter(status="approved").count(),
        "authorized_vouchers": PaymentVoucher.objects.filter(status="authorized").count(),
        "treasury_cash": sum((x.current_balance for x in GovernmentBankAccount.objects.filter(status="active", currency="GMD")), ZERO),
        "active_employees": Employee.objects.filter(status="active").count(),
        "active_projects": Project.objects.filter(status="active").count(),
        "outstanding_debt": sum((x.outstanding_principal for x in LoanAgreement.objects.all()), ZERO),
        "open_audit_alerts": AnomalyAlert.objects.filter(status__in=["open","investigating","confirmed"]).count(),
        "unread_notifications": Notification.objects.filter(recipient=user, read=False).count() if user and user.is_authenticated else 0,
    }

def global_search(query):
    """global search."""
    q = (query or "").strip()
    if not q:
        return []
    results = []

    def add(module, title, subtitle, url_name, pk):
        """add."""
        results.append({
            "module":module, "title":title, "subtitle":subtitle,
            "url_name":url_name, "pk":pk,
        })

    for x in Supplier.objects.filter(Q(legal_name__icontains=q)|Q(supplier_code__icontains=q))[:10]:
        add("Supplier", str(x), x.phone or x.email, "procurement:supplier_list", None)

    for x in PurchaseRequisition.objects.filter(Q(reference__icontains=q)|Q(purpose__icontains=q))[:10]:
        add("Requisition", x.reference, x.purpose, "procurement:requisition_detail", x.pk)

    for x in PurchaseOrder.objects.filter(Q(reference__icontains=q)|Q(supplier__legal_name__icontains=q))[:10]:
        add("Purchase Order", x.reference, str(x.supplier), "procurement:po_detail", x.pk)

    for x in SupplierInvoice.objects.filter(Q(reference__icontains=q)|Q(supplier_invoice_number__icontains=q)|Q(supplier__legal_name__icontains=q))[:10]:
        add("Supplier Invoice", x.reference, f"{x.supplier} / {x.supplier_invoice_number}", "payables:invoice_detail", x.pk)

    for x in PaymentVoucher.objects.filter(Q(reference__icontains=q)|Q(payee_name__icontains=q))[:10]:
        add("Payment Voucher", x.reference, x.payee_name, "payables:voucher_detail", x.pk)

    for x in RevenueAssessment.objects.filter(Q(reference__icontains=q)|Q(payer__name__icontains=q)|Q(description__icontains=q))[:10]:
        add("Revenue Assessment", x.reference, str(x.payer), "revenue:assessment_detail", x.pk)

    for x in RevenueCollection.objects.filter(Q(reference__icontains=q)|Q(assessment__payer__name__icontains=q))[:10]:
        add("Revenue Collection", x.reference, str(x.assessment.payer), "revenue:collection_detail", x.pk)

    for x in Payer.objects.filter(Q(name__icontains=q)|Q(payer_code__icontains=q)|Q(tax_id__icontains=q))[:10]:
        add("Payer", str(x), x.tax_id, "revenue:payer_list", None)

    for x in Employee.objects.filter(Q(full_name__icontains=q)|Q(employee_number__icontains=q)|Q(national_id__icontains=q))[:10]:
        add("Employee", str(x), str(x.organization), "payroll:employee_list", None)

    for x in Asset.objects.filter(Q(asset_tag__icontains=q)|Q(description__icontains=q)|Q(serial_number__icontains=q))[:10]:
        add("Asset", x.asset_tag, x.description, "assets:asset_detail", x.pk)

    for x in InventoryItem.objects.filter(Q(code__icontains=q)|Q(name__icontains=q))[:10]:
        add("Inventory Item", str(x), x.category, "assets:item_list", None)

    for x in Project.objects.filter(Q(project_code__icontains=q)|Q(name__icontains=q))[:10]:
        add("Project", x.project_code, x.name, "projects:project_detail", x.pk)

    for x in LoanAgreement.objects.filter(Q(reference__icontains=q)|Q(creditor__name__icontains=q))[:10]:
        add("Loan", x.reference, str(x.creditor), "debt:loan_detail", x.pk)

    for x in StaffAdvance.objects.filter(Q(reference__icontains=q)|Q(employee_name__icontains=q)|Q(purpose__icontains=q))[:10]:
        add("Advance", x.reference, x.employee_name, "advances:advance_detail", x.pk)

    for x in AuditFinding.objects.filter(Q(reference__icontains=q)|Q(title__icontains=q))[:10]:
        add("Audit Finding", x.reference, x.title, "audit_compliance:finding_list", None)

    return results[:60]
