"""Module: models.
"""
from django.db import models, transaction

class SystemSequence(models.Model):
    """
    Concurrency-safe Government document number sequence.
    Replaces module-specific count()+1 and hard-coded 000001 fallbacks.
    """
    fiscal_year = models.ForeignKey(
        "ledger.FiscalYear", on_delete=models.PROTECT, related_name="system_sequences"
    )
    organization = models.ForeignKey(
        "organizations.OrganizationUnit", on_delete=models.PROTECT,
        null=True, blank=True, related_name="system_sequences"
    )
    document_type = models.CharField(max_length=30)
    next_number = models.PositiveBigIntegerField(default=1)

    class Meta:
        """Meta."""
        unique_together = ("fiscal_year", "organization", "document_type")
        ordering = ("fiscal_year", "organization", "document_type")

    @classmethod
    def next_reference(cls, *, fiscal_year, document_type, organization=None, width=7):
        """next reference."""
        with transaction.atomic():
            seq, _ = cls.objects.select_for_update().get_or_create(
                fiscal_year=fiscal_year,
                organization=organization,
                document_type=document_type,
                defaults={"next_number": 1},
            )
            number = seq.next_number
            seq.next_number += 1
            seq.save(update_fields=["next_number"])

        be = f"-BE{organization.be_code}" if organization and organization.be_code else ""
        return f"{document_type}-{fiscal_year.name}{be}-{number:0{width}d}"
