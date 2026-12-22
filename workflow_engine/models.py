"""Module: models.
"""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

class WorkflowDefinition(models.Model):
    """WorkflowDefinition."""
    code = models.CharField(max_length=60, unique=True)
    name = models.CharField(max_length=180)
    module = models.CharField(max_length=60)
    transaction_type = models.CharField(max_length=100)
    active = models.BooleanField(default=True)
    description = models.TextField(blank=True)

    def __str__(self):
        """str."""
        return f"{self.code} - {self.name}"

class WorkflowStep(models.Model):
    """WorkflowStep."""
    ACTIONS = [
        ("review","Review"),
        ("check","Check"),
        ("approve","Approve"),
        ("authorize","Authorize"),
    ]
    workflow = models.ForeignKey(WorkflowDefinition, on_delete=models.CASCADE, related_name="steps")
    sequence = models.PositiveIntegerField()
    name = models.CharField(max_length=150)
    action_type = models.CharField(max_length=20, choices=ACTIONS, default="approve")
    role = models.ForeignKey("system_admin.RoleProfile", on_delete=models.PROTECT, related_name="workflow_steps")
    min_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    max_amount = models.DecimalField(max_digits=22, decimal_places=2, null=True, blank=True)
    sla_hours = models.PositiveIntegerField(default=24)
    allow_return = models.BooleanField(default=True)
    allow_reject = models.BooleanField(default=True)
    active = models.BooleanField(default=True)

    class Meta:
        """Meta."""
        ordering = ["workflow","sequence"]
        unique_together = ("workflow","sequence")

    def clean(self):
        """clean."""
        if self.max_amount is not None and self.max_amount < self.min_amount:
            raise ValidationError("Maximum amount cannot be below minimum amount.")

class WorkflowInstance(models.Model):
    """WorkflowInstance."""
    STATUS = [
        ("draft","Draft"),
        ("in_progress","In Progress"),
        ("approved","Approved"),
        ("rejected","Rejected"),
        ("returned","Returned for Correction"),
        ("cancelled","Cancelled"),
    ]
    reference = models.CharField(max_length=70, unique=True)
    workflow = models.ForeignKey(WorkflowDefinition, on_delete=models.PROTECT, related_name="instances")
    module = models.CharField(max_length=60)
    transaction_type = models.CharField(max_length=100)
    transaction_reference = models.CharField(max_length=100, db_index=True)
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, null=True, blank=True)
    amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    initiated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="workflow_instances_started")
    current_step = models.ForeignKey(WorkflowStep, on_delete=models.SET_NULL, null=True, blank=True, related_name="current_instances")
    status = models.CharField(max_length=30, choices=STATUS, default="draft")
    initiated_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        """str."""
        return self.reference

class WorkflowTask(models.Model):
    """WorkflowTask."""
    STATUS = [
        ("pending","Pending"),
        ("approved","Approved"),
        ("rejected","Rejected"),
        ("returned","Returned"),
        ("delegated","Delegated"),
        ("cancelled","Cancelled"),
    ]
    instance = models.ForeignKey(WorkflowInstance, on_delete=models.CASCADE, related_name="tasks")
    step = models.ForeignKey(WorkflowStep, on_delete=models.PROTECT)
    assigned_role = models.ForeignKey("system_admin.RoleProfile", on_delete=models.PROTECT, related_name="workflow_tasks")
    assigned_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="workflow_tasks_assigned")
    delegated_from = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="workflow_tasks_delegated")
    status = models.CharField(max_length=20, choices=STATUS, default="pending")
    due_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    acted_at = models.DateTimeField(null=True, blank=True)
    action_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="workflow_actions")
    comments = models.TextField(blank=True)

    class Meta:
        """Meta."""
        ordering = ["-created_at"]

class WorkflowHistory(models.Model):
    """WorkflowHistory."""
    instance = models.ForeignKey(WorkflowInstance, on_delete=models.CASCADE, related_name="history")
    task = models.ForeignKey(WorkflowTask, on_delete=models.SET_NULL, null=True, blank=True, related_name="history")
    action = models.CharField(max_length=40)
    action_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    comments = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Meta."""
        ordering = ["created_at"]

class Delegation(models.Model):
    """Delegation."""
    STATUS = [("active","Active"),("expired","Expired"),("cancelled","Cancelled")]
    delegator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="workflow_delegations_given")
    delegate = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="workflow_delegations_received")
    role = models.ForeignKey("system_admin.RoleProfile", on_delete=models.PROTECT, related_name="delegations")
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    reason = models.CharField(max_length=250, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="active")
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        if self.end_date <= self.start_date:
            raise ValidationError("Delegation end must be after start.")
        if self.delegator_id == self.delegate_id:
            raise ValidationError("A user cannot delegate to themselves.")

class EscalationRule(models.Model):
    """EscalationRule."""
    workflow = models.ForeignKey(WorkflowDefinition, on_delete=models.CASCADE, related_name="escalation_rules")
    step = models.ForeignKey(WorkflowStep, on_delete=models.CASCADE, related_name="escalation_rules")
    after_hours = models.PositiveIntegerField(default=24)
    escalate_to_role = models.ForeignKey("system_admin.RoleProfile", on_delete=models.PROTECT, related_name="escalations_received")
    active = models.BooleanField(default=True)

class ElectronicApproval(models.Model):
    """ElectronicApproval."""
    instance = models.ForeignKey(WorkflowInstance, on_delete=models.CASCADE, related_name="electronic_approvals")
    task = models.ForeignKey(WorkflowTask, on_delete=models.PROTECT, related_name="electronic_approvals")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    decision = models.CharField(max_length=20, choices=[
        ("approved","Approved"),
        ("rejected","Rejected"),
        ("returned","Returned"),
    ])
    statement = models.CharField(max_length=250, default="Electronically approved within GIFMIS")
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    approval_hash = models.CharField(max_length=64, unique=True)
    approved_at = models.DateTimeField(auto_now_add=True)
