"""Module: services.
"""
from workflow.services import create_approval_request
from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from audit.models import AuditLog
from commitments.models import Commitment
from commitments.services import check_budget, approve_commitment
from workflow.models import ApprovalRequest
from .models import PurchaseRequisition, PurchaseOrder, GoodsReceipt

def _seq(prefix, fiscal_year):
    """seq."""
    from core.sequences import next_reference
    return next_reference(prefix, fiscal_year=fiscal_year)


def recalc_requisition_total(req):
    """recalc requisition total."""
    total = sum((x.line_total for x in req.items.all()), Decimal("0.00"))
    req.total_amount = total
    req.save(update_fields=["total_amount"])
    return total

@transaction.atomic
def submit_requisition(req, user):
    """submit requisition."""
    req = PurchaseRequisition.objects.select_for_update().get(pk=req.pk)
    if req.status == "submitted":
        return req
    if req.status != "draft":
        raise ValueError("Only draft requisitions can be submitted.")
    total = recalc_requisition_total(req)
    if total <= 0:
        raise ValueError("Requisition must contain at least one item.")
    passed, available = check_budget(
        budget_line=req.budget_line, amount=total, organization=req.organization,
        user=user, transaction_type="purchase_requisition", transaction_reference=req.reference
    )
    if not passed:
        raise ValueError(f"Insufficient budget. Available D{available:,.2f}.")
    req.status = "submitted"
    req.save(update_fields=["status"])
    create_approval_request(
        module="procurement", reference=req.reference, title=req.purpose,
        submitted_by=user, amount=total
    )
    AuditLog.objects.create(
        user=user, action="update", module="procurement",
        record_reference=req.reference, description="Purchase requisition submitted."
    )
    return req

@transaction.atomic
def approve_requisition(req, user):
    """approve requisition."""
    req = PurchaseRequisition.objects.select_for_update().select_related("budget_line", "organization", "fiscal_year", "requested_by").get(pk=req.pk)
    if req.status == "approved" and req.commitment_id:
        return req.commitment
    if req.status != "submitted":
        raise ValueError("Only submitted requisitions can be approved.")
    if req.requested_by_id == user.id and not getattr(user, "is_superuser", False):
        raise ValueError("Segregation of duties: requester cannot approve the requisition.")
    total = recalc_requisition_total(req)
    passed, available = check_budget(
        budget_line=req.budget_line, amount=total, organization=req.organization,
        user=user, transaction_type="purchase_requisition_approval", transaction_reference=req.reference
    )
    if not passed:
        raise ValueError(f"Budget control failed. Available D{available:,.2f}.")

    commitment = Commitment.objects.create(
        reference=_seq("COM", req.fiscal_year),
        organization=req.organization,
        fiscal_year=req.fiscal_year,
        budget_line=req.budget_line,
        commitment_type="purchase",
        description=f"Procurement commitment for {req.reference}: {req.purpose}",
        beneficiary="Pending Supplier",
        amount=total,
        source_reference=req.reference,
        created_by=req.requested_by,
        status="submitted",
    )
    approve_commitment(commitment, user)

    req.status = "approved"
    req.approved_by = user
    req.approved_at = timezone.now()
    req.commitment = commitment
    req.save(update_fields=["status","approved_by","approved_at","commitment"])
    ApprovalRequest.objects.filter(reference=req.reference, status="pending").update(
        status="approved", decided_at=timezone.now()
    )
    AuditLog.objects.create(
        user=user, action="approve", module="procurement",
        record_reference=req.reference,
        description=f"Requisition approved and commitment {commitment.reference} created."
    )
    return commitment

@transaction.atomic
def create_po_from_requisition(req, supplier, order_date, expected_delivery_date, terms, user):
    """create po from requisition."""
    req = PurchaseRequisition.objects.select_for_update(of=("self",)).select_related("commitment", "organization", "fiscal_year").get(pk=req.pk)
    if req.status != "approved" or not req.commitment_id:
        raise ValueError("Only approved requisitions with commitments can become purchase orders.")
    existing = PurchaseOrder.objects.filter(requisition=req).exclude(status="cancelled").order_by("-id").first()
    if existing:
        return existing
    po = PurchaseOrder.objects.create(
        reference=_seq("PO", req.fiscal_year),
        requisition=req,
        supplier=supplier,
        organization=req.organization,
        commitment=req.commitment,
        order_date=order_date,
        expected_delivery_date=expected_delivery_date,
        status="issued",
        total_amount=req.total_amount,
        terms=terms,
        created_by=user,
    )
    for item in req.items.all():
        po.items.create(
            description=item.description, quantity=item.quantity,
            unit=item.unit, unit_price=item.estimated_unit_price
        )
    req.status = "converted"
    req.save(update_fields=["status"])
    AuditLog.objects.create(
        user=user, action="create", module="procurement",
        record_reference=po.reference,
        description=f"Purchase order issued from {req.reference} to {supplier.legal_name}."
    )
    return po

@transaction.atomic
def confirm_goods_receipt(grn, user):
    """confirm goods receipt."""
    grn = GoodsReceipt.objects.select_for_update().select_related("purchase_order").get(pk=grn.pk)
    if grn.status == "confirmed":
        return grn
    if grn.status != "draft":
        raise ValueError("Only draft receipts can be confirmed.")
    for item in grn.items.select_related("po_item"):
        item.full_clean()
        po_item = type(item.po_item).objects.select_for_update().get(pk=item.po_item_id)
        po_item.received_quantity += item.accepted_quantity
        po_item.save(update_fields=["received_quantity"])
    po = PurchaseOrder.objects.select_for_update().get(pk=grn.purchase_order_id)
    outstanding = any(i.outstanding_quantity > 0 for i in po.items.all())
    po.status = "partially_received" if outstanding else "received"
    po.save(update_fields=["status"])
    grn.status = "confirmed"
    grn.save(update_fields=["status"])
    AuditLog.objects.create(
        user=user, action="approve", module="procurement",
        record_reference=grn.reference,
        description=f"Goods receipt confirmed against {po.reference}."
    )
    return grn
