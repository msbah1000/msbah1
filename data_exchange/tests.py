"""Module: tests.
"""
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from datetime import date
from decimal import Decimal

from accounts.models import User
from organizations.models import OrganizationUnit
from payroll.models import Employee, EstablishmentPost, SalaryGrade
from data_exchange.models import DataExchangeJob
from data_exchange.registry import import_employee
from data_exchange.services import import_dataset


class DataExchangeTest(TestCase):
    """DataExchangeTest."""
    def setUp(self):
        """setUp."""
        self.user = User.objects.create_superuser("dxuser", "dx@test.gov.gm", "pass")

    def test_data_exchange_job_create(self):
        """Test: data exchange job create."""
        job = DataExchangeJob.objects.create(
            reference="DEX-2026-0001", dataset="suppliers", direction="import",
            original_filename="suppliers.csv", status="started",
            total_rows=100, successful_rows=95, failed_rows=5,
            error_report="5 rows had invalid TINs", performed_by=self.user,
        )
        self.assertEqual(job.reference, "DEX-2026-0001")
        self.assertEqual(job.successful_rows, 95)
        self.assertEqual(job.failed_rows, 5)

    def test_data_exchange_job_str(self):
        """Test: data exchange job str."""
        job = DataExchangeJob.objects.create(
            reference="DEX-2026-0002", dataset="budget", direction="export",
            status="completed", performed_by=self.user,
        )
        self.assertEqual(str(job), "DEX-2026-0002")

    def test_employee_import_tracks_multiple_vacancies(self):
        """Test: employee import supports approved positions beyond seven."""
        org = OrganizationUnit.objects.create(
            code="BE05", name="Ministry Five", unit_type="ministry", be_code="05",
        )
        grade = SalaryGrade.objects.create(
            code="G1", name="Grade 1", basic_salary=Decimal("1000"), active=True,
        )
        post = EstablishmentPost.objects.create(
            post_code="POST-001", title="Officer", organization=org,
            grade=grade, approved_positions=8, occupied_positions=0, status="approved",
        )
        rows = []
        for i in range(1, 9):
            rows.append(
                {
                    "employee_number": f"EMP-{i:04d}",
                    "national_id": f"NID-{i:04d}",
                    "full_name": f"Employee {i}",
                    "date_of_birth": "1990-01-01",
                    "organization_code": "BE05",
                    "post_code": "POST-001",
                    "grade_code": "G1",
                    "appointment_date": "2020-01-01",
                    "bank_name": "Bank",
                    "bank_account_name": f"Employee {i}",
                    "bank_account_number": f"{i:010d}",
                    "tax_id": "",
                    "pension_number": "",
                    "status": "active",
                }
            )

        import_lines = [
            ",".join(rows[0].keys()),
        ]
        import_lines.extend(",".join(str(row[key]) for key in rows[0].keys()) for row in rows)
        upload = SimpleUploadedFile(
            "employees.csv",
            ("\n".join(import_lines)).encode("utf-8"),
            content_type="text/csv",
        )
        job = import_dataset("employees", upload, self.user)

        self.assertEqual(job.status, "completed", job.error_report)
        self.assertEqual(job.successful_rows, 8)
        self.assertEqual(Employee.objects.count(), 8)
        post.refresh_from_db()
        self.assertEqual(post.occupied_positions, 8)

    def test_employee_import_rejects_employee_beyond_approved_capacity(self):
        """Test: employee import respects establishment post capacity."""
        org = OrganizationUnit.objects.create(
            code="BE06", name="Ministry Six", unit_type="ministry", be_code="06",
        )
        grade = SalaryGrade.objects.create(
            code="G2", name="Grade 2", basic_salary=Decimal("1200"), active=True,
        )
        post = EstablishmentPost.objects.create(
            post_code="POST-002", title="Analyst", organization=org,
            grade=grade, approved_positions=1, occupied_positions=0, status="approved",
        )
        row = {
            "employee_number": "EMP-2001",
            "national_id": "NID-2001",
            "full_name": "Employee One",
            "date_of_birth": "1990-01-01",
            "organization_code": "BE06",
            "post_code": "POST-002",
            "grade_code": "G2",
            "appointment_date": "2020-01-01",
            "bank_name": "Bank",
            "bank_account_name": "Employee One",
            "bank_account_number": "2001000001",
            "tax_id": "",
            "pension_number": "",
            "status": "active",
        }
        import_employee(row, self.user)
        row["employee_number"] = "EMP-2002"
        row["national_id"] = "NID-2002"
        row["full_name"] = "Employee Two"
        row["bank_account_name"] = "Employee Two"
        row["bank_account_number"] = "2001000002"

        with self.assertRaisesRegex(ValidationError, "no approved vacant position"):
            import_employee(row, self.user)
