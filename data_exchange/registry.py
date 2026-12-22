"""Module: registry.
"""
from decimal import Decimal
from datetime import datetime, date

from django.core.exceptions import ValidationError

from organizations.models import OrganizationUnit
from coa.models import Account, AccountingDimension
from budget.models import BudgetLine, BudgetVersion, Programme
from payroll.models import Employee, EstablishmentPost, SalaryGrade, PayrollRun, PayrollEntry
from assets.models import Asset, AssetCategory, InventoryItem
from procurement.models import Supplier
from revenue_admin.models import Taxpayer, RevenuePayment
from treasury.models import GovernmentBankAccount


def as_text(v):
    """as text."""
    if v is None:
        return ""
    return str(v).strip()

def as_decimal(v, default="0"):
    """as decimal."""
    if v is None or as_text(v) == "":
        return Decimal(default)
    return Decimal(str(v).replace(",", "").strip())

def as_date(v):
    """as date."""
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    text = as_text(v)
    if not text:
        raise ValueError("Date is required.")
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"Invalid date '{text}'. Use YYYY-MM-DD.")

def req(row, key):
    """req."""
    value = row.get(key)
    if value is None or as_text(value) == "":
        raise ValueError(f"{key} is required.")
    return value

def by_code(model, field, value, label=None):
    """by code."""
    val = as_text(value)
    try:
        return model.objects.get(**{field: val})
    except model.DoesNotExist:
        raise ValueError(f"{label or model.__name__} '{val}' was not found.")

def optional_dimension(code, dtype):
    """optional dimension."""
    if not as_text(code):
        return None
    try:
        return AccountingDimension.objects.get(code=as_text(code), dimension_type=dtype)
    except AccountingDimension.DoesNotExist:
        raise ValueError(f"{dtype.replace('_',' ').title()} '{as_text(code)}' was not found.")


def import_budget_line(row, user):
    """import budget line."""
    version_name = as_text(req(row, "version"))
    try:
        version = BudgetVersion.objects.get(name=version_name)
    except BudgetVersion.DoesNotExist:
        raise ValueError(f"Budget version '{version_name}' was not found.")
    org = by_code(OrganizationUnit, "code", req(row, "organization_code"), "Organization")
    account = by_code(Account, "code", req(row, "account_code"), "Account")
    programme = None
    if as_text(row.get("programme_code")):
        programme = by_code(Programme, "code", row["programme_code"], "Programme")
        if programme.organization_id != org.id:
            raise ValueError("Programme does not belong to the selected organization.")
    obj = BudgetLine(
        version=version,
        organization=org,
        programme=programme,
        account=account,
        fund=optional_dimension(row.get("fund_code"), "fund"),
        project=optional_dimension(row.get("project_code"), "project"),
        funding_source=optional_dimension(row.get("funding_source_code"), "funding_source"),
        description=as_text(row.get("description")),
        proposed_amount=as_decimal(row.get("proposed_amount")),
        approved_amount=as_decimal(row.get("approved_amount")),
        supplementary_amount=as_decimal(row.get("supplementary_amount")),
        virement_in=as_decimal(row.get("virement_in")),
        virement_out=as_decimal(row.get("virement_out")),
        committed_amount=as_decimal(row.get("committed_amount")),
        actual_amount=as_decimal(row.get("actual_amount")),
    )
    obj.full_clean()
    obj.save()
    return obj

def export_budget_lines():
    """export budget lines."""
    for x in BudgetLine.objects.select_related("version","organization","programme","account","fund","project","funding_source"):
        yield [
            x.version.name, x.organization.code, x.programme.code if x.programme else "",
            x.account.code, x.fund.code if x.fund else "", x.project.code if x.project else "",
            x.funding_source.code if x.funding_source else "", x.description,
            x.proposed_amount, x.approved_amount, x.supplementary_amount, x.virement_in,
            x.virement_out, x.committed_amount, x.actual_amount, x.revised_budget, x.available_budget
        ]


def import_employee(row, user):
    """import employee."""
    org = by_code(OrganizationUnit, "code", req(row, "organization_code"), "Organization")
    post = by_code(EstablishmentPost, "post_code", req(row, "post_code"), "Establishment Post")
    grade = by_code(SalaryGrade, "code", req(row, "grade_code"), "Salary Grade")
    previous_post = None
    employee_number = as_text(req(row, "employee_number"))
    existing_employee = Employee.objects.filter(employee_number=employee_number).exists()
    if not existing_employee:
        occupied = Employee.objects.filter(post=post).count()
        if occupied >= post.approved_positions:
            raise ValidationError(
                f"Establishment post {post.post_code} has no approved vacant position "
                f"({occupied}/{post.approved_positions} occupied)."
            )
        post.occupied_positions = occupied
        post.save(update_fields=["occupied_positions"])

    obj, created = Employee.objects.get_or_create(
        employee_number=employee_number,
        defaults={
            "national_id": as_text(req(row, "national_id")),
            "full_name": as_text(req(row, "full_name")),
            "date_of_birth": as_date(req(row, "date_of_birth")),
            "organization": org,
            "post": post,
            "grade": grade,
            "appointment_date": as_date(req(row, "appointment_date")),
            "bank_name": as_text(req(row, "bank_name")),
            "bank_account_name": as_text(req(row, "bank_account_name")),
            "bank_account_number": as_text(req(row, "bank_account_number")),
            "tax_id": as_text(row.get("tax_id")),
            "pension_number": as_text(row.get("pension_number")),
            "status": as_text(row.get("status")) or "active",
        }
    )
    if not created:
        previous_post = obj.post
        obj.national_id = as_text(req(row, "national_id"))
        obj.full_name = as_text(req(row, "full_name"))
        obj.date_of_birth = as_date(req(row, "date_of_birth"))
        obj.organization = org
        obj.post = post
        obj.grade = grade
        obj.appointment_date = as_date(req(row, "appointment_date"))
        obj.bank_name = as_text(req(row, "bank_name"))
        obj.bank_account_name = as_text(req(row, "bank_account_name"))
        obj.bank_account_number = as_text(req(row, "bank_account_number"))
        obj.tax_id = as_text(row.get("tax_id"))
        obj.pension_number = as_text(row.get("pension_number"))
        obj.status = as_text(row.get("status")) or "active"

    obj.full_clean()
    obj.save()

    for affected_post in {post, previous_post}:
        if affected_post is None:
            continue
        affected_post.occupied_positions = Employee.objects.filter(post=affected_post).count()
        affected_post.save(update_fields=["occupied_positions"])
    return obj

def export_employees():
    """export employees."""
    for x in Employee.objects.select_related("organization","post","grade"):
        yield [
            x.employee_number, x.national_id, x.full_name, x.date_of_birth,
            x.organization.code, x.post.post_code, x.grade.code, x.appointment_date,
            x.bank_name, x.bank_account_name, x.bank_account_number, x.tax_id,
            x.pension_number, x.status
        ]


def import_payroll_entry(row, user):
    """import payroll entry."""
    run = by_code(PayrollRun, "reference", req(row, "payroll_run_reference"), "Payroll Run")
    emp = by_code(Employee, "employee_number", req(row, "employee_number"), "Employee")
    basic = as_decimal(req(row, "basic_salary"))
    allowances = as_decimal(row.get("allowances_total"))
    gross = as_decimal(req(row, "gross_pay"))
    deductions = as_decimal(row.get("deductions_total"))
    net = as_decimal(req(row, "net_pay"))
    if gross != basic + allowances:
        raise ValueError("gross_pay must equal basic_salary + allowances_total.")
    if net != gross - deductions:
        raise ValueError("net_pay must equal gross_pay - deductions_total.")
    obj, _ = PayrollEntry.objects.update_or_create(
        payroll_run=run, employee=emp,
        defaults={
            "basic_salary": basic,
            "allowances_total": allowances,
            "gross_pay": gross,
            "deductions_total": deductions,
            "net_pay": net,
            "bank_account_number": as_text(row.get("bank_account_number")) or emp.bank_account_number,
        }
    )
    return obj

def export_payroll_entries():
    """export payroll entries."""
    for x in PayrollEntry.objects.select_related("payroll_run","employee"):
        yield [
            x.payroll_run.reference, x.employee.employee_number, x.employee.full_name,
            x.basic_salary, x.allowances_total, x.gross_pay, x.deductions_total,
            x.net_pay, x.bank_account_number
        ]


def import_asset(row, user):
    """import asset."""
    category = by_code(AssetCategory, "code", req(row, "category_code"), "Asset Category")
    org = by_code(OrganizationUnit, "code", req(row, "organization_code"), "Organization")
    supplier = None
    if as_text(row.get("supplier_code")):
        supplier = by_code(Supplier, "supplier_code", row["supplier_code"], "Supplier")
    obj, _ = Asset.objects.update_or_create(
        asset_tag=as_text(req(row, "asset_tag")),
        defaults={
            "description": as_text(req(row, "description")),
            "category": category,
            "organization": org,
            "custodian_name": as_text(row.get("custodian_name")),
            "location": as_text(row.get("location")),
            "serial_number": as_text(row.get("serial_number")),
            "acquisition_date": as_date(req(row, "acquisition_date")),
            "acquisition_cost": as_decimal(req(row, "acquisition_cost")),
            "accumulated_depreciation": as_decimal(row.get("accumulated_depreciation")),
            "residual_value": as_decimal(row.get("residual_value")),
            "funding_source": as_text(row.get("funding_source")),
            "supplier": supplier,
            "status": as_text(row.get("status")) or "active",
            "created_by": user,
        }
    )
    obj.full_clean()
    obj.save()
    return obj

def export_assets():
    """export assets."""
    for x in Asset.objects.select_related("category","organization","supplier"):
        yield [
            x.asset_tag, x.description, x.category.code, x.organization.code,
            x.custodian_name, x.location, x.serial_number, x.acquisition_date,
            x.acquisition_cost, x.accumulated_depreciation, x.residual_value,
            x.funding_source, x.supplier.supplier_code if x.supplier else "", x.status,
            x.net_book_value
        ]


def import_supplier(row, user):
    """import supplier."""
    obj, _ = Supplier.objects.update_or_create(
        supplier_code=as_text(req(row, "supplier_code")),
        defaults={
            "legal_name": as_text(req(row, "legal_name")),
            "trading_name": as_text(row.get("trading_name")),
            "registration_number": as_text(row.get("registration_number")),
            "tax_id": as_text(row.get("tax_id")),
            "address": as_text(row.get("address")),
            "email": as_text(row.get("email")),
            "phone": as_text(row.get("phone")),
            "bank_name": as_text(row.get("bank_name")),
            "bank_account_name": as_text(row.get("bank_account_name")),
            "bank_account_number": as_text(row.get("bank_account_number")),
            "status": as_text(row.get("status")) or "active",
        }
    )
    obj.full_clean()
    obj.save()
    return obj

def export_suppliers():
    """export suppliers."""
    for x in Supplier.objects.all():
        yield [
            x.supplier_code, x.legal_name, x.trading_name, x.registration_number,
            x.tax_id, x.address, x.email, x.phone, x.bank_name, x.bank_account_name,
            x.bank_account_number, x.status
        ]


def import_taxpayer(row, user):
    """import taxpayer."""
    obj, _ = Taxpayer.objects.update_or_create(
        taxpayer_number=as_text(req(row, "taxpayer_number")),
        defaults={
            "name": as_text(req(row, "name")),
            "taxpayer_type": as_text(req(row, "taxpayer_type")),
            "national_id": as_text(row.get("national_id")),
            "registration_number": as_text(row.get("registration_number")),
            "phone": as_text(row.get("phone")),
            "email": as_text(row.get("email")),
            "address": as_text(row.get("address")),
            "active": as_text(row.get("active")).lower() not in {"false","0","no","inactive"},
        }
    )
    obj.full_clean()
    obj.save()
    return obj

def export_taxpayers():
    """export taxpayers."""
    for x in Taxpayer.objects.all():
        yield [
            x.taxpayer_number, x.name, x.taxpayer_type, x.national_id,
            x.registration_number, x.phone, x.email, x.address, x.active
        ]


def import_inventory_item(row, user):
    """import inventory item."""
    inventory_account = by_code(Account, "code", req(row, "inventory_account_code"), "Inventory Account")
    expense_account = by_code(Account, "code", req(row, "expense_account_code"), "Expense Account")
    obj, _ = InventoryItem.objects.update_or_create(
        code=as_text(req(row, "code")),
        defaults={
            "name": as_text(req(row, "name")),
            "unit": as_text(row.get("unit")) or "Each",
            "category": as_text(row.get("category")),
            "reorder_level": as_decimal(row.get("reorder_level")),
            "inventory_account": inventory_account,
            "expense_account": expense_account,
            "active": as_text(row.get("active")).lower() not in {"false","0","no","inactive"},
        }
    )
    obj.full_clean()
    obj.save()
    return obj

def export_inventory_items():
    """export inventory items."""
    for x in InventoryItem.objects.select_related("inventory_account","expense_account"):
        yield [
            x.code, x.name, x.unit, x.category, x.reorder_level,
            x.inventory_account.code, x.expense_account.code, x.active
        ]


DATASETS = {
    "budget_lines": {
        "label": "Budget Lines",
        "description": "Upload or export budget lines by version, ministry, programme and account.",
        "headers": [
            "version","organization_code","programme_code","account_code","fund_code",
            "project_code","funding_source_code","description","proposed_amount",
            "approved_amount","supplementary_amount","virement_in","virement_out",
            "committed_amount","actual_amount"
        ],
        "export_headers": [
            "version","organization_code","programme_code","account_code","fund_code",
            "project_code","funding_source_code","description","proposed_amount",
            "approved_amount","supplementary_amount","virement_in","virement_out",
            "committed_amount","actual_amount","revised_budget","available_budget"
        ],
        "example": ["Approved Budget","MOF","","22101","","","","Office supplies",0,250000,0,0,0,0,0],
        "importer": import_budget_line,
        "exporter": export_budget_lines,
    },
    "employees": {
        "label": "Employee / Payroll Master Data",
        "description": "Upload or export employee records linked to approved establishment posts.",
        "headers": [
            "employee_number","national_id","full_name","date_of_birth","organization_code",
            "post_code","grade_code","appointment_date","bank_name","bank_account_name",
            "bank_account_number","tax_id","pension_number","status"
        ],
        "export_headers": [
            "employee_number","national_id","full_name","date_of_birth","organization_code",
            "post_code","grade_code","appointment_date","bank_name","bank_account_name",
            "bank_account_number","tax_id","pension_number","status"
        ],
        "example": ["EMP-0001","NIN-0001","Sample Employee","1990-01-01","MOF","FIN-01","G7","2020-01-01","Sample Bank","Sample Employee","00123456789","","","active"],
        "importer": import_employee,
        "exporter": export_employees,
    },
    "payroll_entries": {
        "label": "Payroll Entries",
        "description": "Upload or export calculated payroll entries for an existing payroll run.",
        "headers": [
            "payroll_run_reference","employee_number","basic_salary","allowances_total",
            "gross_pay","deductions_total","net_pay","bank_account_number"
        ],
        "export_headers": [
            "payroll_run_reference","employee_number","employee_name","basic_salary",
            "allowances_total","gross_pay","deductions_total","net_pay","bank_account_number"
        ],
        "example": ["PAY-2026-08","EMP-0001",30000,5000,35000,2500,32500,"00123456789"],
        "importer": import_payroll_entry,
        "exporter": export_payroll_entries,
    },
    "assets": {
        "label": "Fixed Assets",
        "description": "Upload or export Government fixed-asset register data.",
        "headers": [
            "asset_tag","description","category_code","organization_code","custodian_name",
            "location","serial_number","acquisition_date","acquisition_cost",
            "accumulated_depreciation","residual_value","funding_source","supplier_code","status"
        ],
        "export_headers": [
            "asset_tag","description","category_code","organization_code","custodian_name",
            "location","serial_number","acquisition_date","acquisition_cost",
            "accumulated_depreciation","residual_value","funding_source","supplier_code","status",
            "net_book_value"
        ],
        "example": ["AST-0001","Laptop computer","ICT","MOF","Sample Custodian","Head Office","SN12345","2026-01-15",45000,0,5000,"Government","","active"],
        "importer": import_asset,
        "exporter": export_assets,
    },
    "suppliers": {
        "label": "Suppliers",
        "description": "Upload or export the supplier master register.",
        "headers": [
            "supplier_code","legal_name","trading_name","registration_number","tax_id",
            "address","email","phone","bank_name","bank_account_name","bank_account_number","status"
        ],
        "export_headers": [
            "supplier_code","legal_name","trading_name","registration_number","tax_id",
            "address","email","phone","bank_name","bank_account_name","bank_account_number","status"
        ],
        "example": ["SUP-0001","Sample Supplier Ltd","","REG-001","TIN-001","Banjul","supplier@example.com","2200000","Sample Bank","Sample Supplier Ltd","123456789","active"],
        "importer": import_supplier,
        "exporter": export_suppliers,
    },
    "taxpayers": {
        "label": "Taxpayers",
        "description": "Upload or export taxpayer master data.",
        "headers": [
            "taxpayer_number","name","taxpayer_type","national_id","registration_number",
            "phone","email","address","active"
        ],
        "export_headers": [
            "taxpayer_number","name","taxpayer_type","national_id","registration_number",
            "phone","email","address","active"
        ],
        "example": ["TP-0001","Sample Taxpayer","company","","REG-001","2200000","taxpayer@example.com","Banjul",True],
        "importer": import_taxpayer,
        "exporter": export_taxpayers,
    },
    "inventory_items": {
        "label": "Inventory Items",
        "description": "Upload or export stores/inventory item master data.",
        "headers": [
            "code","name","unit","category","reorder_level","inventory_account_code",
            "expense_account_code","active"
        ],
        "export_headers": [
            "code","name","unit","category","reorder_level","inventory_account_code",
            "expense_account_code","active"
        ],
        "example": ["ITM-0001","A4 Paper","Ream","Stationery",20,"13001","22101",True],
        "importer": import_inventory_item,
        "exporter": export_inventory_items,
    },
}
