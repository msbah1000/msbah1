"""Module: import payroll basic.
"""
from django.core.management.base import BaseCommand
from decimal import Decimal
from payroll.models import Employee, SalaryGrade


class Command(BaseCommand):
    """Command."""
    help = "Import employee basic salary actuals from a TSV file."

    def add_arguments(self, parser):
        """add arguments."""
        parser.add_argument("path", type=str, help="Path to the TSV file (empno<TAB>amount).")

    def handle(self, *args, **options):
        """handle."""
        path = options["path"]
        actual = {}
        with open(path, encoding="utf-8", errors="ignore") as f:
            f.readline()  # skip header
            for line in f:
                line = line.rstrip("\n").rstrip("\r")
                if not line or line.startswith("---"):
                    continue
                parts = line.split("\t")
                if len(parts) < 2:
                    continue
                empno, amt = parts[0].strip(), parts[1].strip()
                if not empno or not amt:
                    continue
                try:
                    actual[empno] = Decimal(amt)
                except Exception:
                    pass
        self.stdout.write(f"actual rows {len(actual)}")

        grade_cache = {g.code: g for g in SalaryGrade.objects.all()}

        def get_grade(amount):
            """get grade."""
            code = f"ACTUAL-{amount.normalize()}"
            g = grade_cache.get(code)
            if g:
                return g
            g = SalaryGrade.objects.create(
                code=code,
                name=f"Actual Basic {amount}",
                basic_salary=amount,
                active=True,
            )
            grade_cache[code] = g
            return g

        updated = same = missing = 0
        batch = []
        for emp in Employee.objects.select_related("grade").all().iterator(chunk_size=2000):
            empno = emp.employee_number[4:] if emp.employee_number.upper().startswith("EMP-") else emp.employee_number
            amt = actual.get(empno)
            if amt is None:
                missing += 1
                continue
            g = get_grade(amt)
            if emp.grade_id == g.id:
                same += 1
                continue
            emp.grade = g
            batch.append(emp)
            if len(batch) >= 2000:
                Employee.objects.bulk_update(batch, ["grade"])
                updated += len(batch)
                batch = []
                self.stdout.write(f"progress updated {updated}")
        if batch:
            Employee.objects.bulk_update(batch, ["grade"])
            updated += len(batch)
        self.stdout.write(self.style.SUCCESS(f"updated {updated} same {same} missing {missing}"))
