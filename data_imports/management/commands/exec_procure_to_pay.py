"""Module: exec procure to pay.
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group
from decimal import Decimal
from datetime import date, timedelta
from accounts.models import User
from organizations.models import OrganizationUnit
from ledger.models import FiscalYear, AccountingPeriod
from budget.models import BudgetVersion, BudgetLine
from commitments.models import Commitment
from commitments import services as com_svc
from procurement.models import Supplier, PurchaseRequisition, PurchaseRequisitionItem, PurchaseOrder, GoodsReceipt, GoodsReceiptItem
from procurement import services as proc_svc
from payables import services as pay_svc
from payables.models import SupplierInvoice
from treasury.models import GovernmentBankAccount, PaymentBatch, PaymentBatchItem
from treasury import services as tre_svc


class Command(BaseCommand):
    """Command."""
    help = "Run an end-to-end procure-to-pay smoke test (commitment -> PR -> PO -> GRN -> invoice -> voucher -> treasury)."

    def add_arguments(self, parser):
        """add arguments."""
        parser.add_argument("--fy", type=str, default="2026", help="Fiscal year name.")
        parser.add_argument("--org", type=str, default=None, help="Organization code (defaults to highest-budget line's org).")
        parser.add_argument("--version", type=str, default="CBMS 2026 Import v1", help="Budget version name.")

    def handle(self, *args, **options):
        """handle."""
        fy_name = options["fy"]
        version_name = options["version"]
        org_code = options["org"]

        fy = FiscalYear.objects.get(name=fy_name)
        period = AccountingPeriod.objects.filter(fiscal_year=fy).order_by("start_date").first()
        ver = BudgetVersion.objects.filter(name=version_name).first()
        if not ver:
            self.stderr.write(self.style.ERROR(f"Budget version '{version_name}' not found."))
            return

        line_qs = BudgetLine.objects.filter(version=ver, approved_amount__gt=0).select_related("organization", "account")
        if org_code:
            line_qs = line_qs.filter(organization__code=org_code)
        line = line_qs.order_by("-approved_amount").first()
        if not line:
            self.stderr.write(self.style.ERROR("No budget line with approved_amount > 0 found."))
            return
        org = line.organization
        self.stdout.write(f"Using org={org.code} line={line.account.code} amount={line.approved_amount}")

        admin = User.objects.get(username="admin")

        def mk(uname, orgn, groups):
            """mk."""
            u, _ = User.objects.get_or_create(username=uname, defaults={"organization": orgn, "is_staff": True})
            u.organization = orgn
            u.is_staff = True
            u.set_password("Test@12345")
            u.save()
            for g in groups:
                u.groups.add(Group.objects.get(name=g))
            return u

        preparer = mk("exec_preparer", org, ["Procurement Officer"])
        mda1 = mk("exec_mda1", org, ["MDA Voucher Approver 1"])
        mda2 = mk("exec_mda2", org, ["MDA Voucher Approver 2"])
        agd = OrganizationUnit.objects.get(code="AGD")
        agd1 = mk("exec_agd1", agd, ["AGD Voucher Approver 1", "AGD Payment Officer", "Treasury Officer", "Treasury Payment Batch Approver", "Treasury Payment Release Officer"])
        agd2 = mk("exec_agd2", agd, ["AGD Voucher Approver 2", "Treasury Payment Batch Approver"])
        for g in Group.objects.all():
            admin.groups.add(g)

        # Commitment
        ref = com_svc.next_reference("COM", fy)
        c = Commitment.objects.create(
            reference=ref, fiscal_year=fy, organization=org, budget_line=line,
            commitment_type="goods", description="CBMS line execution test",
            beneficiary="CBMS Test Supplier", amount=Decimal("1000.00"),
            status="draft", created_by=preparer,
        )
        com_svc.submit_commitment(c, preparer)
        com_svc.approve_commitment(c, admin)
        c.refresh_from_db()
        self.stdout.write(self.style.SUCCESS(f"COMMIT {c.reference} {c.status}"))

        # Procurement
        supplier, _ = Supplier.objects.get_or_create(
            supplier_code="SUP-CBMS",
            defaults={
                "legal_name": "CBMS Test Supplier", "tax_id": "TIN-CBMS",
                "bank_name": "CBG", "bank_account_name": "CBMS Supplier",
                "bank_account_number": "SUP-CBMS-001", "status": "active",
            },
        )
        ref = proc_svc._seq("PR", fy)
        pr = PurchaseRequisition.objects.create(
            reference=ref, fiscal_year=fy, organization=org, budget_line=line,
            purpose="CBMS line exec", status="draft", requested_by=preparer,
            total_amount=Decimal("1000.00"),
        )
        PurchaseRequisitionItem.objects.create(
            requisition=pr, description="Test item", quantity=Decimal("1"),
            unit="lot", estimated_unit_price=Decimal("1000"),
        )
        proc_svc.submit_requisition(pr, preparer)
        proc_svc.approve_requisition(pr, admin)
        po = proc_svc.create_po_from_requisition(pr, supplier, date.today(), date.today() + timedelta(days=7), "Net 30", admin)
        grn_ref = proc_svc._seq("GRN", fy)
        grn = GoodsReceipt.objects.create(
            reference=grn_ref, purchase_order=po, delivery_note="DN-CBMS",
            received_date=date.today(), received_by=admin, remarks="ok", status="draft",
        )
        for it in po.items.all():
            GoodsReceiptItem.objects.create(
                goods_receipt=grn, po_item=it, quantity_received=it.quantity,
                accepted_quantity=it.quantity, rejected_quantity=Decimal("0"),
            )
        proc_svc.confirm_goods_receipt(grn, admin)
        self.stdout.write(self.style.SUCCESS(f"PR/PO/GRN {pr.reference} {po.reference} {grn.reference}"))

        # Payables
        inv_ref = pay_svc._seq("INV", fy)
        inv = SupplierInvoice.objects.create(
            reference=inv_ref, supplier=supplier, supplier_invoice_number="INV-CBMS-001",
            invoice_date=date.today(), due_date=date.today() + timedelta(days=30),
            purchase_order=po, organization=org, gross_amount=Decimal("1000.00"),
            tax_amount=Decimal("0.00"), retention_amount=Decimal("0.00"),
            other_deductions=Decimal("0.00"), status="draft", created_by=preparer,
        )
        match = pay_svc.run_three_way_match(inv)
        pay_svc.submit_invoice(inv, preparer)
        pay_svc.approve_invoice(inv, admin)
        voucher = pay_svc.create_payment_voucher(inv, admin)
        voucher.prepared_by = preparer
        voucher.organization = org
        voucher.save()
        pay_svc.submit_voucher(voucher, preparer)
        pay_svc.mda_approve_1(voucher, mda1)
        pay_svc.mda_approve_2(voucher, mda2)
        pay_svc.agd_approve_1(voucher, agd1)
        pay_svc.agd_approve_2(voucher, agd2)
        voucher.refresh_from_db()
        self.stdout.write(self.style.SUCCESS(f"INV/PV {inv.reference} {voucher.reference} {voucher.status}"))

        # Treasury
        bank = GovernmentBankAccount.objects.first()
        bank.current_balance = Decimal("1000000.00")
        bank.gl_account_id = bank.gl_account_id or 1
        bank.save()
        batch_ref = tre_svc._seq("TB", fy)
        batch = PaymentBatch.objects.create(
            reference=batch_ref, bank_account=bank, batch_date=date.today(),
            description="CBMS exec test", total_amount=Decimal("0.00"),
            status="draft", prepared_by=agd1,
        )
        PaymentBatchItem.objects.create(batch=batch, voucher=voucher, amount=voucher.net_amount)
        tre_svc.recalc_batch_total(batch)
        tre_svc.submit_batch(batch, agd1)
        tre_svc.approve_batch(batch, agd2)
        tre_svc.release_batch(batch, agd1)
        item = batch.items.first()
        tre_svc.complete_payment_item(item, agd1, "BANK-REF-CBMS")
        batch.refresh_from_db()
        item.refresh_from_db()
        self.stdout.write(self.style.SUCCESS(f"TREASURY {batch.reference} {batch.status} {item.status}"))
        self.stdout.write(self.style.SUCCESS("DONE"))
