"""Module: models.
"""
from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

class Contract(models.Model):
    """Contract."""
    TYPES = [
        ("goods","Goods"),
        ("works","Works"),
        ("services","Services"),
        ("consultancy","Consultancy"),
        ("framework","Framework Agreement"),
    ]
    STATUS = [
        ("draft","Draft"),
        ("active","Active"),
        ("suspended","Suspended"),
        ("completed","Completed"),
        ("terminated","Terminated"),
        ("closed","Closed"),
    ]
    reference = models.CharField(max_length=60, unique=True)
    purchase_order = models.ForeignKey("procurement.PurchaseOrder", on_delete=models.SET_NULL, null=True, blank=True, related_name="contracts")
    supplier = models.ForeignKey("procurement.Supplier", on_delete=models.PROTECT, related_name="contracts")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="contracts")
    title = models.CharField(max_length=220)
    contract_type = models.CharField(max_length=30, choices=TYPES)
    contract_value = models.DecimalField(max_digits=24, decimal_places=2)
    currency = models.CharField(max_length=10, default="GMD")
    start_date = models.DateField()
    end_date = models.DateField()
    signed_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    contract_manager = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="contracts_managed")
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        if self.end_date < self.start_date:
            raise ValidationError("Contract end date cannot be before start date.")

    @property
    def revised_value(self):
        """revised value."""
        variations = self.variations.filter(status="approved").aggregate(v=models.Sum("amount_change"))["v"] or Decimal("0.00")
        return self.contract_value + variations

    @property
    def paid_value(self):
        """paid value."""
        return self.payment_certificates.filter(status="paid").aggregate(v=models.Sum("certified_amount"))["v"] or Decimal("0.00")

    @property
    def remaining_value(self):
        """remaining value."""
        return max(self.revised_value - self.paid_value, Decimal("0.00"))

    def __str__(self):
        """str."""
        return f"{self.reference} - {self.title}"

class ContractMilestone(models.Model):
    """ContractMilestone."""
    STATUS = [("pending","Pending"),("in_progress","In Progress"),("completed","Completed"),("accepted","Accepted"),("delayed","Delayed")]
    contract = models.ForeignKey(Contract, on_delete=models.CASCADE, related_name="milestones")
    sequence = models.PositiveIntegerField()
    title = models.CharField(max_length=200)
    due_date = models.DateField()
    value = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    completion_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="pending")
    notes = models.TextField(blank=True)

    class Meta:
        """Meta."""
        ordering = ["sequence"]
        unique_together = ("contract","sequence")

class ContractGuarantee(models.Model):
    """ContractGuarantee."""
    TYPES = [("performance","Performance Guarantee"),("advance","Advance Payment Guarantee"),("retention","Retention Guarantee"),("bid","Bid Security"),("other","Other")]
    STATUS = [("active","Active"),("expired","Expired"),("released","Released"),("called","Called")]
    contract = models.ForeignKey(Contract, on_delete=models.CASCADE, related_name="guarantees")
    guarantee_type = models.CharField(max_length=30, choices=TYPES)
    issuer = models.CharField(max_length=200)
    reference_number = models.CharField(max_length=120)
    amount = models.DecimalField(max_digits=22, decimal_places=2)
    issue_date = models.DateField()
    expiry_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS, default="active")

    def clean(self):
        """clean."""
        if self.expiry_date < self.issue_date:
            raise ValidationError("Guarantee expiry cannot be before issue date.")

class ContractVariation(models.Model):
    """ContractVariation."""
    STATUS = [("draft","Draft"),("submitted","Submitted"),("approved","Approved"),("rejected","Rejected")]
    reference = models.CharField(max_length=60, unique=True)
    contract = models.ForeignKey(Contract, on_delete=models.PROTECT, related_name="variations")
    description = models.TextField()
    amount_change = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    days_change = models.IntegerField(default=0)
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="contract_variations_requested")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="contract_variations_approved")
    created_at = models.DateTimeField(auto_now_add=True)

class ContractExtension(models.Model):
    """ContractExtension."""
    STATUS = [("draft","Draft"),("approved","Approved"),("rejected","Rejected")]
    reference = models.CharField(max_length=60, unique=True)
    contract = models.ForeignKey(Contract, on_delete=models.PROTECT, related_name="extensions")
    old_end_date = models.DateField()
    new_end_date = models.DateField()
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="contract_extensions_requested")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="contract_extensions_approved")

    def clean(self):
        """clean."""
        if self.new_end_date <= self.old_end_date:
            raise ValidationError("New end date must be later than old end date.")

class ContractClaim(models.Model):
    """ContractClaim."""
    TYPES = [("supplier","Supplier Claim"),("government","Government Claim"),("delay","Delay Claim"),("variation","Variation Claim"),("other","Other")]
    STATUS = [("submitted","Submitted"),("under_review","Under Review"),("approved","Approved"),("rejected","Rejected"),("settled","Settled")]
    reference = models.CharField(max_length=60, unique=True)
    contract = models.ForeignKey(Contract, on_delete=models.PROTECT, related_name="claims")
    claim_type = models.CharField(max_length=30, choices=TYPES)
    amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    description = models.TextField()
    submitted_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS, default="submitted")
    decision_notes = models.TextField(blank=True)

class ContractDispute(models.Model):
    """ContractDispute."""
    STATUS = [("open","Open"),("negotiation","Negotiation"),("mediation","Mediation"),("arbitration","Arbitration"),("litigation","Litigation"),("resolved","Resolved"),("closed","Closed")]
    reference = models.CharField(max_length=60, unique=True)
    contract = models.ForeignKey(Contract, on_delete=models.PROTECT, related_name="disputes")
    opened_date = models.DateField()
    subject = models.CharField(max_length=220)
    description = models.TextField()
    amount_in_dispute = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="open")
    resolution = models.TextField(blank=True)

class PaymentCertificate(models.Model):
    """PaymentCertificate."""
    STATUS = [("draft","Draft"),("certified","Certified"),("approved","Approved"),("paid","Paid"),("rejected","Rejected")]
    reference = models.CharField(max_length=60, unique=True)
    contract = models.ForeignKey(Contract, on_delete=models.PROTECT, related_name="payment_certificates")
    milestone = models.ForeignKey(ContractMilestone, on_delete=models.SET_NULL, null=True, blank=True, related_name="payment_certificates")
    certificate_date = models.DateField()
    gross_amount = models.DecimalField(max_digits=22, decimal_places=2)
    retention_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    deductions_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    certified_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    certified_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="contract_certificates_certified")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="contract_certificates_approved")

    def clean(self):
        """clean."""
        expected = self.gross_amount - self.retention_amount - self.deductions_amount
        if self.certified_amount != expected:
            raise ValidationError("Certified amount must equal gross less retention and deductions.")

class SupplierPerformanceReview(models.Model):
    """SupplierPerformanceReview."""
    contract = models.ForeignKey(Contract, on_delete=models.CASCADE, related_name="performance_reviews")
    review_date = models.DateField()
    quality_score = models.DecimalField(max_digits=5, decimal_places=2)
    delivery_score = models.DecimalField(max_digits=5, decimal_places=2)
    compliance_score = models.DecimalField(max_digits=5, decimal_places=2)
    responsiveness_score = models.DecimalField(max_digits=5, decimal_places=2)
    overall_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    comments = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)

    def clean(self):
        """clean."""
        for field in ["quality_score","delivery_score","compliance_score","responsiveness_score"]:
            v = getattr(self, field)
            if v < 0 or v > 100:
                raise ValidationError("Performance scores must be between 0 and 100.")

class FrameworkAgreement(models.Model):
    """FrameworkAgreement."""
    STATUS = [("draft","Draft"),("active","Active"),("expired","Expired"),("closed","Closed")]
    reference = models.CharField(max_length=60, unique=True)
    title = models.CharField(max_length=220)
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="framework_agreements")
    start_date = models.DateField()
    end_date = models.DateField()
    ceiling_value = models.DecimalField(max_digits=24, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    suppliers = models.ManyToManyField("procurement.Supplier", through="FrameworkSupplier", related_name="framework_agreements")

    def clean(self):
        """clean."""
        if self.end_date < self.start_date:
            raise ValidationError("Framework end date cannot be before start date.")

class FrameworkSupplier(models.Model):
    """FrameworkSupplier."""
    framework = models.ForeignKey(FrameworkAgreement, on_delete=models.CASCADE)
    supplier = models.ForeignKey("procurement.Supplier", on_delete=models.PROTECT)
    category = models.CharField(max_length=180, blank=True)
    ceiling_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    active = models.BooleanField(default=True)

    class Meta:
        """Meta."""
        unique_together = ("framework","supplier")
