"""Module: tests.
"""
from django.contrib.auth.models import Group
from django.test import TestCase
from accounts.models import User
from organizations.models import OrganizationUnit
from system_admin.models import RoleProfile
from workflow_engine.models import WorkflowDefinition,WorkflowStep
from workflow_engine.services import start_workflow,act_on_task

class WorkflowEngineTests(TestCase):
    """WorkflowEngineTests."""
    def setUp(self):
        """setUp."""
        self.org=OrganizationUnit.objects.create(code="M01",name="MDA One",unit_type="ministry",be_code="01")
        self.maker=User.objects.create_user(username="maker",password="Passw0rd!!",organization=self.org)
        self.approver=User.objects.create_user(username="approver",password="Passw0rd!!",organization=self.org)
        group=Group.objects.create(name="Test Approver")
        self.approver.groups.add(group)
        role=RoleProfile.objects.create(code="TEST-APP",name="Test Approver",django_group=group,active=True)
        wf=WorkflowDefinition.objects.create(code="TEST-WF",name="Test",module="test",transaction_type="test",active=True)
        WorkflowStep.objects.create(workflow=wf,sequence=1,name="Approve",role=role,action_type="approve",active=True)

    def test_workflow_assigns_and_completes(self):
        """Test: workflow assigns and completes."""
        inst=start_workflow(
            workflow_code="TEST-WF",module="test",transaction_type="test",
            transaction_reference="TX-1",initiated_by=self.maker,amount=100,organization=self.org
        )
        task=inst.tasks.get()
        self.assertEqual(task.assigned_user,self.approver)
        act_on_task(task,self.approver,"approved")
        inst.refresh_from_db()
        self.assertEqual(inst.status,"approved")
