"""Module: models.
"""
from django.db import models

class OrganizationUnit(models.Model):
    """OrganizationUnit."""
    TYPES=[
        ('government','Government'),
        ('ministry','Ministry'),
        ('department','Department'),
        ('agency','Agency'),
        ('directorate','Directorate'),
        ('division','Division'),
        ('cost_centre','Cost Centre')
    ]

    code=models.CharField(max_length=30,unique=True)
    name=models.CharField(max_length=200)
    unit_type=models.CharField(max_length=30,choices=TYPES)
    parent=models.ForeignKey('self',on_delete=models.PROTECT,null=True,blank=True,related_name='children')
    active=models.BooleanField(default=True)

    # GIFMIS Government multi-tenant identifier.
    # BE 00 = Central Government Payment Centre (Treasury).
    # BE 01-36 = MDAs.
    # AGD (Accountant General's Department) is a department under Ministry of Finance,
    #    not a BE itself; its organizational code is 1203 03.
    be_code=models.CharField(
        max_length=2,
        unique=True,
        null=True,
        blank=True,
        help_text="Government Business Entity code. 00=Central Payment Centre; 01-36=MDAs. AGD is a sub-department under Finance, not a BE."
    )
    is_payment_centre=models.BooleanField(
        default=False,
        help_text="Only BE 00 / Central Payment Centre should be marked as the central Government payment centre."
    )

    class Meta:
        """Meta."""
        ordering=['be_code','code']

    def __str__(self):
        """str."""
        prefix = f"BE {self.be_code} - " if self.be_code else ""
        return f"{prefix}{self.name}"

    @property
    def is_agd(self):
        """is agd - Accountant General's Department is a department under Finance, code 03."""
        return self.code == "03" or self.name == "Accountant General's Department"
