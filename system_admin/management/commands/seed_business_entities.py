"""Module: seed business entities.
"""
from django.core.management.base import BaseCommand
from organizations.models import OrganizationUnit

class Command(BaseCommand):
    """Command."""
    help = "Configure Government Business Entities: BE 00 = Payment Centre, BE 01-36 = MDAs, AGD = sub-dept under Finance."

    def handle(self, *args, **options):
        """handle."""
        # Create/find Government root
        gov, _ = OrganizationUnit.objects.get_or_create(
            code="GOV",
            defaults={"name": "Government of The Gambia", "unit_type": "government", "active": True},
        )

        # Create/find Finance ministry (BE 01)
        finance, _ = OrganizationUnit.objects.get_or_create(
            be_code="01",
            defaults={
                "code": "BE01",
                "name": "Ministry of Finance and Economic Affairs",
                "unit_type": "ministry",
                "parent": gov,
                "active": True,
            },
        )

        # Create/find AGD as sub-department under Finance (code 03, no be_code)
        agd, _ = OrganizationUnit.objects.get_or_create(
            code="03",
            defaults={
                "name": "Accountant General's Department",
                "unit_type": "department",
                "parent": finance,
                "active": True,
                "be_code": None,
                "is_payment_centre": False,
            },
        )

        # Create/find BE 00 = Central Payment Centre (Treasury) under Finance
        be00, _ = OrganizationUnit.objects.get_or_create(
            be_code="00",
            defaults={
                "code": "BE00",
                "name": "Treasury - Central Payment Processing",
                "unit_type": "department",
                "parent": finance,
                "is_payment_centre": True,
                "active": True,
            },
        )

        # Assign remaining BE codes 02-36 to ministries without BE codes
        used = set(
            OrganizationUnit.objects.exclude(be_code__isnull=True)
            .exclude(be_code="")
            .values_list("be_code", flat=True)
        )

        for org in OrganizationUnit.objects.filter(be_code__isnull=True).exclude(pk__in=[agd.pk, be00.pk]):
            raw = (org.code or "").upper().replace("BE", "").strip()
            if raw.isdigit() and 1 <= int(raw) <= 36:
                code = f"{int(raw):02d}"
                if code not in used:
                    org.be_code = code
                    org.save(update_fields=["be_code"])
                    used.add(code)

        available = [f"{i:02d}" for i in range(2, 37) if f"{i:02d}" not in used]
        targets = OrganizationUnit.objects.filter(
            active=True,
            be_code__isnull=True,
            unit_type__in=["ministry", "department", "agency"],
        ).exclude(pk__in=[agd.pk, be00.pk]).order_by("code", "name")

        for org, code in zip(targets, available):
            org.be_code = code
            org.is_payment_centre = False
            org.save(update_fields=["be_code", "is_payment_centre"])
            self.stdout.write(f"Assigned BE {code}: {org.name}")

        self.stdout.write(self.style.SUCCESS(
            "Business Entity configuration completed. BE 00 = Payment Centre, AGD = sub-dept under Finance."
        ))
