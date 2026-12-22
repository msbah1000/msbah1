"""Module: seed workflows.
"""
from django.core.management.base import BaseCommand
from workflow_engine.models import WorkflowDefinition, WorkflowStep
from system_admin.models import RoleProfile

class Command(BaseCommand):
    """Command."""
    def handle(self, *args, **options):
        """handle."""
        defs = [
            ("PROC-REQ","Purchase Requisition Approval","procurement","Purchase Requisition",
             [("PROC-MAKER","Procurement Review","review",0,None,24),("PROC-APP","Procurement Approval","approve",0,None,24)]),
            ("AP-INVOICE","Supplier Invoice Approval","payables","Supplier Invoice",
             [("AP-MAKER","Invoice Review","review",0,None,24),("AP-APP","Invoice Approval","approve",0,None,24)]),
            ("TREASURY-BATCH","Treasury Payment Batch","treasury","Payment Batch",
             [("TREASURY","Treasury Review","check",0,1000000,12),("TREASURY","Treasury Authorization","authorize",1000000,None,12)]),
            ("PAYROLL-RUN","Payroll Approval","payroll","Payroll Run",
             [("PAYROLL","Payroll Review","review",0,None,24),("EXEC","Executive Approval","approve",5000000,None,24)]),
            ("ADVANCE","Staff Advance Approval","advances","Staff Advance",
             [("BUD-MAKER","Budget Check","check",0,None,24),("BUD-APP","Advance Approval","approve",0,None,24)]),
        ]
        for code,name,module,tx,steps in defs:
            wf,_ = WorkflowDefinition.objects.get_or_create(
                code=code,
                defaults={"name":name,"module":module,"transaction_type":tx}
            )
            for seq,(role_code,step_name,action,min_amt,max_amt,sla) in enumerate(steps, start=1):
                role = RoleProfile.objects.filter(code=role_code).first()
                if not role:
                    continue
                WorkflowStep.objects.get_or_create(
                    workflow=wf, sequence=seq,
                    defaults={
                        "name":step_name,"action_type":action,"role":role,
                        "min_amount":min_amt,"max_amount":max_amt,"sla_hours":sla
                    }
                )
        self.stdout.write(self.style.SUCCESS("Workflow definitions loaded."))
