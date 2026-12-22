"""Module: seed document templates.
"""
from django.core.management.base import BaseCommand
from official_docs.models import DocumentTemplate

class Command(BaseCommand):
    """Command."""
    def handle(self, *args, **options):
        """handle."""
        rows = [
            ("PO-FORM","Official Purchase Order","purchase_order","OFFICIAL PURCHASE ORDER"),
            ("PV-FORM","Payment Voucher","payment_voucher","PAYMENT VOUCHER"),
            ("REV-RECEIPT","Government Revenue Receipt","revenue_receipt","OFFICIAL GOVERNMENT REVENUE RECEIPT"),
            ("COM-CERT","Commitment Certificate","commitment_certificate","COMMITMENT CERTIFICATE"),
            ("PAY-SUM","Payroll Run Summary","payroll_summary","PAYROLL RUN SUMMARY"),
            ("AST-FORM","Asset Registration Form","asset_form","GOVERNMENT ASSET REGISTRATION FORM"),
            ("ADV-FORM","Staff Advance Form","advance_form","STAFF ADVANCE / IMPREST FORM"),
            ("PRJ-SUM","Project Financial Summary","project_summary","PROJECT FINANCIAL SUMMARY"),
            ("DEBT-SCHED","Debt Service Schedule","debt_schedule","PUBLIC DEBT SERVICE SCHEDULE"),
            ("AUD-FIND","Internal Audit Finding","audit_finding","INTERNAL AUDIT FINDING"),
        ]
        for code,name,dtype,title in rows:
            DocumentTemplate.objects.get_or_create(
                code=code,
                defaults={"name":name,"document_type":dtype,"title":title,"include_qr":True}
            )
        self.stdout.write(self.style.SUCCESS("Official document templates loaded."))
