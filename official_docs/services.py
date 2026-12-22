"""Module: services.
"""
import hashlib
import io
import json
import secrets
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.utils import timezone
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
)
from reportlab.lib.units import mm

try:
    import qrcode
except Exception:
    qrcode = None

from .models import DocumentTemplate, GeneratedDocument
from procurement.models import PurchaseOrder
from payables.models import PaymentVoucher
from revenue.models import RevenueReceipt
from commitments.models import Commitment
from payroll.models import PayrollRun
from assets.models import Asset
from advances.models import StaffAdvance
from projects.models import Project
from debt.models import LoanAgreement
from audit_compliance.models import AuditFinding

def _verification_code():
    """verification code."""
    return secrets.token_hex(16)

def _doc_ref(prefix):
    """doc ref."""
    return f"{prefix}-{timezone.now().year}-{GeneratedDocument.objects.count()+1:06d}"

def _checksum(path):
    """checksum."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()

def _qr_image(code, out_path):
    """qr image."""
    if not qrcode:
        return None
    img = qrcode.make(code)
    img.save(out_path)
    return out_path

def _money(v):
    """money."""
    try:
        return f"D{v:,.2f}"
    except Exception:
        return f"D{v}"

def _amount_in_words(amount):
    """Convert a decimal amount to words (Dalasi and bututs)."""
    units = [
        "", "One", "Two", "Three", "Four", "Five", "Six", "Seven",
        "Eight", "Nine", "Ten", "Eleven", "Twelve", "Thirteen",
        "Fourteen", "Fifteen", "Sixteen", "Seventeen", "Eighteen", "Nineteen",
    ]
    tens = [
        "", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty",
        "Seventy", "Eighty", "Ninety",
    ]

    def _below_thousand(n):
        words = []
        if n >= 100:
            words.append(units[n // 100])
            words.append("Hundred")
            n %= 100
        if n >= 20:
            words.append(tens[n // 10])
            if n % 10:
                words.append(units[n % 10])
        elif n > 0:
            words.append(units[n])
        return " ".join(words)

    try:
        amount = Decimal(str(amount))
    except Exception:
        return "Amount not available"

    whole = int(amount)
    cents = int(round((amount - whole) * 100))

    if whole == 0 and cents == 0:
        return "Zero Dalasi Only"

    parts = []
    if whole >= 1_000_000_000:
        parts.append(_below_thousand(whole // 1_000_000_000) + " Billion")
        whole %= 1_000_000_000
    if whole >= 1_000_000:
        parts.append(_below_thousand(whole // 1_000_000) + " Million")
        whole %= 1_000_000
    if whole >= 1_000:
        parts.append(_below_thousand(whole // 1_000) + " Thousand")
        whole %= 1_000
    if whole > 0:
        parts.append(_below_thousand(whole))

    dalasi_text = " ".join(parts) + " Dalasi"
    if cents > 0:
        dalasi_text += " and " + _below_thousand(cents) + " Bututs"
    dalasi_text += " Only"
    return dalasi_text

def _base_story(title, reference, verification_code):
    """base story."""
    styles = getSampleStyleSheet()
    centered = ParagraphStyle("centered", parent=styles["Title"], alignment=TA_CENTER, fontSize=16, spaceAfter=8)
    story = [
        Paragraph("REPUBLIC OF THE GAMBIA", centered),
        Paragraph("Government Integrated Financial Management Information System (GIFMIS)", styles["Heading2"]),
        Spacer(1, 3*mm),
        Paragraph(title, styles["Title"]),
        Spacer(1, 2*mm),
        Paragraph(f"<b>Document Reference:</b> {reference}", styles["Normal"]),
        Paragraph(f"<b>Verification Code:</b> {verification_code}", styles["Normal"]),
        Spacer(1, 4*mm),
    ]
    return story, styles

def _table(data, widths=None):
    """table."""
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#0b1f3a")),
        ("TEXTCOLOR",(0,0),(-1,0),colors.white),
        ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
        ("GRID",(0,0),(-1,-1),0.4,colors.HexColor("#d0d5dd")),
        ("VALIGN",(0,0),(-1,-1),"TOP"),
        ("FONTSIZE",(0,0),(-1,-1),8.5),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white, colors.HexColor("#f8fafc")]),
        ("LEFTPADDING",(0,0),(-1,-1),5),
        ("RIGHTPADDING",(0,0),(-1,-1),5),
        ("TOPPADDING",(0,0),(-1,-1),5),
        ("BOTTOMPADDING",(0,0),(-1,-1),5),
    ]))
    return t

def build_purchase_order(obj, docref, verification_code):
    """build purchase order."""
    story, styles = _base_story("OFFICIAL PURCHASE ORDER", docref, verification_code)
    story += [
        Paragraph(f"<b>Purchase Order:</b> {obj.reference}", styles["Normal"]),
        Paragraph(f"<b>Supplier:</b> {obj.supplier}", styles["Normal"]),
        Paragraph(f"<b>Organization:</b> {obj.organization}", styles["Normal"]),
        Paragraph(f"<b>Total Amount:</b> {_money(obj.total_amount)}", styles["Normal"]),
        Spacer(1,4*mm),
    ]
    data = [["Item","Description","Quantity","Unit Price","Amount"]]
    for i, item in enumerate(obj.items.all(), start=1):
        data.append([i, getattr(item, "description", str(item)), item.quantity, _money(item.unit_price), _money(item.quantity*item.unit_price)])
    story.append(_table(data, [12*mm, 75*mm, 25*mm, 30*mm, 30*mm]))
    return story

def build_payment_voucher(obj, docref, verification_code):
    """build payment voucher."""
    story, styles = _base_story("PAYMENT VOUCHER", docref, verification_code)

    # Header info block
    fields = [
        ("Voucher Number", obj.reference),
        ("Date", obj.created_at.strftime("%d-%m-%Y")),
        ("Originating Business Entity", f"BE {obj.organization.be_code} — {obj.organization.name}"),
        ("Ministry / Organization", str(obj.organization)),
        ("Prepared By", str(obj.prepared_by)),
        ("Payee", obj.payee_name),
        ("Purpose of Payment", obj.purpose),
        ("Invoice Reference", str(obj.invoice.reference)),
        ("Payment Method", obj.get_payment_method_display()),
    ]
    story.append(_table([["Field", "Value"]] + [[a, b] for a, b in fields], [50 * mm, 120 * mm]))
    story.append(Spacer(1, 6 * mm))

    # Amount breakdown
    amount_rows = [
        ["Description", "Amount (Dalasi)"],
        ("Amount Excluding Tax/VAT", _money(obj.amount_excluding_tax)),
        ("Tax / VAT", _money(obj.tax_vat_amount)),
        ("Amount Including Tax/VAT", _money(obj.amount_including_tax)),
    ]
    # Tax deduction breakdown
    deductions = obj.deductions.all()
    if deductions:
        for d in deductions:
            amount_rows.append((f"Deduction — {d.deduction_type.replace('_', ' ').title()}: {d.description}", _money(d.amount)))
    amount_rows.append(("Total Deductions", _money(obj.total_deductions)))
    amount_rows.append(("NET AMOUNT PAYABLE", _money(obj.net_amount)))
    amount_rows.append(("Amount in Words", _amount_in_words(obj.net_amount)))

    story.append(_table(amount_rows, [90 * mm, 80 * mm]))
    story.append(Spacer(1, 8 * mm))

    # Approval trail
    approval_rows = [
        ["Stage", "Business Entity", "Officer Name", "Officer Code", "Date / Time", "Signature"],
    ]
    stages = [
        ("Prepared By", obj.organization.be_code, str(obj.prepared_by), obj.created_at),
        ("MDA Approver 1", obj.organization.be_code,
         str(obj.mda_approver_1) if obj.mda_approver_1 else "Pending",
         obj.mda_approved_1_at),
        ("MDA Approver 2", obj.organization.be_code,
         str(obj.mda_approver_2) if obj.mda_approver_2 else "Pending",
         obj.mda_approved_2_at),
        ("AGD Approver 1", "00",
         str(obj.agd_approver_1) if obj.agd_approver_1 else "Pending",
         obj.agd_approved_1_at),
        ("AGD Approver 2 / Final Authorization", "00",
         str(obj.agd_approver_2) if obj.agd_approver_2 else "Pending",
         obj.agd_approved_2_at),
    ]
    for stage, be_code, officer, dt in stages:
        date_str = dt.strftime("%d-%m-%Y %H:%M") if dt else "-"
        approval_rows.append([stage, f"BE {be_code}", officer, "-", date_str, ""])
    story.append(_table(approval_rows, [28 * mm, 22 * mm, 35 * mm, 20 * mm, 32 * mm, 33 * mm]))
    story.append(Spacer(1, 8 * mm))

    # Signature block
    story.append(Paragraph("AUTHORISED SIGNATORIES", styles["Heading3"]))
    story.append(Spacer(1, 4 * mm))
    sig_rows = [
        ["Prepared By", "Approving Officer"],
        ["", ""],
        ["Name: ____________________________", "Name: ____________________________"],
        ["BE Code: ________", "BE Code: ________"],
        ["BE Name: ____________________________", "BE Name: ____________________________"],
        ["Signature: ________________________", "Signature: ________________________"],
        ["Date: ____________________", "Date: ____________________"],
    ]
    story.append(_table(sig_rows, [90 * mm, 90 * mm]))
    story.append(Spacer(1, 6 * mm))

    story.append(Paragraph(
        "I certify that this payment has been duly authorised and that funds are available "
        "for this purpose under the approved budget.",
        styles["Normal"]
    ))
    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph(
        f"<b>Verification Code:</b> {verification_code}  |  "
        f"<b>Document Reference:</b> {docref}",
        styles["Normal"]
    ))
    return story

def build_revenue_receipt(obj, docref, verification_code):
    """build revenue receipt."""
    story, styles = _base_story("OFFICIAL GOVERNMENT REVENUE RECEIPT", docref, verification_code)
    fields = [
        ("Receipt Number", obj.receipt_number),
        ("Payer", obj.payer_name),
        ("Revenue Description", obj.revenue_description),
        ("Amount", _money(obj.amount)),
        ("Issued At", obj.issued_at),
    ]
    story.append(_table([["Field","Value"]] + [[a,b] for a,b in fields], [50*mm,120*mm]))
    return story

def build_commitment(obj, docref, verification_code):
    """build commitment."""
    story, styles = _base_story("COMMITMENT CERTIFICATE", docref, verification_code)
    fields = [
        ("Commitment", obj.reference),
        ("Organization", obj.organization),
        ("Beneficiary", obj.beneficiary),
        ("Description", obj.description),
        ("Amount", _money(obj.amount)),
        ("Status", obj.get_status_display()),
    ]
    story.append(_table([["Field","Value"]] + [[a,b] for a,b in fields], [50*mm,120*mm]))
    return story

def build_payroll(obj, docref, verification_code):
    """build payroll."""
    story, styles = _base_story("PAYROLL RUN SUMMARY", docref, verification_code)
    story += [
        Paragraph(f"<b>Payroll Run:</b> {obj.reference}", styles["Normal"]),
        Paragraph(f"<b>Period:</b> {obj.period}", styles["Normal"]),
        Paragraph(f"<b>Gross:</b> {_money(obj.gross_total)}", styles["Normal"]),
        Paragraph(f"<b>Deductions:</b> {_money(obj.deduction_total)}", styles["Normal"]),
        Paragraph(f"<b>Net:</b> {_money(obj.net_total)}", styles["Normal"]),
        Spacer(1,4*mm),
    ]
    data = [["Employee","Basic","Allowances","Gross","Deductions","Net"]]
    for x in obj.entries.all():
        data.append([str(x.employee), _money(x.basic_salary), _money(x.allowances_total), _money(x.gross_pay), _money(x.deductions_total), _money(x.net_pay)])
    story.append(_table(data, [48*mm,25*mm,25*mm,25*mm,25*mm,25*mm]))
    return story

def build_asset(obj, docref, verification_code):
    """build asset."""
    story, styles = _base_story("GOVERNMENT ASSET REGISTRATION FORM", docref, verification_code)
    fields = [
        ("Asset Tag", obj.asset_tag), ("Description", obj.description), ("Category", obj.category),
        ("Organization", obj.organization), ("Custodian", obj.custodian_name or "-"),
        ("Location", obj.location or "-"), ("Serial Number", obj.serial_number or "-"),
        ("Acquisition Date", obj.acquisition_date), ("Acquisition Cost", _money(obj.acquisition_cost)),
        ("Net Book Value", _money(obj.net_book_value)), ("Status", obj.get_status_display()),
    ]
    story.append(_table([["Field","Value"]] + [[a,b] for a,b in fields], [50*mm,120*mm]))
    return story

def build_advance(obj, docref, verification_code):
    """build advance."""
    story, styles = _base_story("STAFF ADVANCE / IMPREST FORM", docref, verification_code)
    fields = [
        ("Advance", obj.reference), ("Employee", obj.employee_name), ("Organization", obj.organization),
        ("Purpose", obj.purpose), ("Requested", _money(obj.amount_requested)),
        ("Approved", _money(obj.amount_approved)), ("Paid", _money(obj.amount_paid)),
        ("Retired", _money(obj.amount_retired)), ("Outstanding", _money(obj.outstanding_balance)),
        ("Due Date", obj.retirement_due_date or "-"), ("Status", obj.get_status_display()),
    ]
    story.append(_table([["Field","Value"]] + [[a,b] for a,b in fields], [50*mm,120*mm]))
    return story

def build_project(obj, docref, verification_code):
    """build project."""
    story, styles = _base_story("PROJECT FINANCIAL SUMMARY", docref, verification_code)
    fields = [
        ("Project Code", obj.project_code), ("Project", obj.name), ("Organization", obj.organization),
        ("Approved Budget", _money(obj.approved_budget)), ("Counterpart Funding", _money(obj.counterpart_funding)),
        ("Donor Commitment", _money(obj.donor_commitment_total)), ("Disbursed", _money(obj.disbursed_total)),
        ("Expenditure", _money(obj.expenditure_total)), ("Available Funds", _money(obj.available_funds)),
        ("Status", obj.get_status_display()),
    ]
    story.append(_table([["Field","Value"]] + [[a,b] for a,b in fields], [50*mm,120*mm]))
    return story

def build_debt(obj, docref, verification_code):
    """build debt."""
    story, styles = _base_story("PUBLIC DEBT SERVICE SCHEDULE", docref, verification_code)
    story += [
        Paragraph(f"<b>Loan:</b> {obj.reference}", styles["Normal"]),
        Paragraph(f"<b>Creditor:</b> {obj.creditor}", styles["Normal"]),
        Paragraph(f"<b>Currency:</b> {obj.currency}", styles["Normal"]),
        Paragraph(f"<b>Outstanding Principal:</b> {obj.outstanding_principal}", styles["Normal"]),
        Spacer(1,4*mm),
    ]
    data = [["Due Date","Opening Principal","Principal Due","Interest","Fees","Outstanding","Status"]]
    for x in obj.service_schedule.all():
        data.append([x.due_date, x.opening_principal, x.principal_due, x.interest_due, x.fees_due, x.outstanding_amount, x.get_status_display()])
    story.append(_table(data, [24*mm,28*mm,28*mm,24*mm,20*mm,28*mm,24*mm]))
    return story

def build_audit_finding(obj, docref, verification_code):
    """build audit finding."""
    story, styles = _base_story("INTERNAL AUDIT FINDING", docref, verification_code)
    fields = [
        ("Finding", obj.reference), ("Engagement", obj.engagement), ("Title", obj.title),
        ("Risk Rating", obj.get_risk_rating_display()), ("Condition", obj.condition),
        ("Criteria", obj.criteria or "-"), ("Cause", obj.cause or "-"), ("Effect", obj.effect or "-"),
        ("Recommendation", obj.recommendation), ("Management Response", obj.management_response or "-"),
        ("Responsible Officer", obj.responsible_officer or "-"), ("Target Date", obj.target_date or "-"),
        ("Status", obj.get_status_display()),
    ]
    story.append(_table([["Field","Value"]] + [[a,b] for a,b in fields], [50*mm,120*mm]))
    return story

BUILDERS = {
    "purchase_order": (PurchaseOrder, build_purchase_order, "PO-DOC"),
    "payment_voucher": (PaymentVoucher, build_payment_voucher, "PV-DOC"),
    "revenue_receipt": (RevenueReceipt, build_revenue_receipt, "RR-DOC"),
    "commitment_certificate": (Commitment, build_commitment, "COM-DOC"),
    "payroll_summary": (PayrollRun, build_payroll, "PAY-DOC"),
    "asset_form": (Asset, build_asset, "AST-DOC"),
    "advance_form": (StaffAdvance, build_advance, "ADV-DOC"),
    "project_summary": (Project, build_project, "PRJ-DOC"),
    "debt_schedule": (LoanAgreement, build_debt, "DEBT-DOC"),
    "audit_finding": (AuditFinding, build_audit_finding, "AUD-DOC"),
}

def generate_document(document_type, pk, user):
    """generate document."""
    # Generates derived output/document from current persisted state.
    if document_type not in BUILDERS:
        raise ValueError("Unsupported document type.")
    model, builder, prefix = BUILDERS[document_type]
    obj = model.objects.get(pk=pk)
    template = DocumentTemplate.objects.filter(document_type=document_type, active=True).first()
    if not template:
        template = DocumentTemplate.objects.create(
            code=document_type.upper(), name=document_type.replace("_"," ").title(),
            document_type=document_type, title=document_type.replace("_"," ").title()
        )

    code = _verification_code()
    docref = _doc_ref(prefix)
    out_dir = Path(settings.MEDIA_ROOT) / "official_documents" / str(timezone.now().year)
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = out_dir / f"{docref}.pdf"
    qr_path = out_dir / f"{docref}_qr.png"

    story = builder(obj, docref, code)

    if template.include_qr and qrcode:
        qr_text = f"GIFMIS|{docref}|{code}"
        _qr_image(qr_text, qr_path)
        from reportlab.platypus import Image
        story += [Spacer(1,4*mm), Paragraph("<b>Scan/verify this document using the verification code below.</b>", getSampleStyleSheet()["Normal"])]
        story.append(Image(str(qr_path), width=35*mm, height=35*mm))
        story.append(Paragraph(code, getSampleStyleSheet()["Code"]))

    if template.footer_text:
        story += [Spacer(1,4*mm), Paragraph(template.footer_text, getSampleStyleSheet()["Normal"])]

    doc = SimpleDocTemplate(
        str(pdf_path), pagesize=A4,
        rightMargin=15*mm, leftMargin=15*mm, topMargin=15*mm, bottomMargin=15*mm,
        title=template.title, author="GIFMIS"
    )
    doc.build(story)

    checksum = _checksum(pdf_path)
    meta = {
        "source_model": model.__name__,
        "source_pk": obj.pk,
        "source_reference": getattr(obj, "reference", getattr(obj, "receipt_number", getattr(obj, "asset_tag", str(obj.pk)))),
    }
    record = GeneratedDocument.objects.create(
        reference=docref,
        template=template,
        module=document_type.split("_")[0],
        transaction_reference=str(meta["source_reference"]),
        document_type=document_type,
        title=template.title,
        verification_code=code,
        file_path=str(pdf_path),
        checksum_sha256=checksum,
        generated_by=user,
        metadata=meta,
    )
    try:
        qr_path.unlink(missing_ok=True)
    except Exception:
        pass
    return record

def verify_document(code):
    """verify document."""
    return GeneratedDocument.objects.filter(
        verification_code=code, status="generated"
    ).first()
