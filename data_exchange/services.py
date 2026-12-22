"""Module: services.
"""
import csv
import io
import json
from datetime import date, datetime
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from .models import DataExchangeJob
from .registry import DATASETS


def next_reference(prefix="DX"):
    """next reference."""
    return f"{prefix}-{timezone.now().strftime('%Y%m%d%H%M%S%f')}"


def dataset_or_404(key):
    """dataset or 404."""
    if key not in DATASETS:
        raise ValueError("Unknown data set.")
    return DATASETS[key]


def _safe(value):
    """safe."""
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (date, datetime)):
        return value
    return value


def build_xlsx(headers, rows, title, instructions=None):
    """build xlsx."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Data"

    ws.append(headers)
    header_fill = PatternFill("solid", fgColor="0B1F3A")
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for row in rows:
        ws.append([_safe(x) for x in row])

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    for idx, header in enumerate(headers, start=1):
        width = min(max(len(str(header)) + 3, 12), 28)
        ws.column_dimensions[get_column_letter(idx)].width = width

    if instructions:
        info = wb.create_sheet("Instructions")
        info["A1"] = title
        info["A1"].font = Font(bold=True, size=16)
        info["A3"] = instructions
        info["A3"].alignment = Alignment(wrap_text=True, vertical="top")
        info.column_dimensions["A"].width = 100

    bio = io.BytesIO()
    wb.save(bio)
    bio.seek(0)
    return bio


def build_template(dataset_key):
    """build template."""
    ds = dataset_or_404(dataset_key)
    instructions = (
        "Use the Data sheet only. Do not rename or remove headers. "
        "Reference codes such as organization_code, account_code, post_code, grade_code, "
        "category_code and supplier_code must already exist in GIFMIS. "
        "Dates should be entered as YYYY-MM-DD. Delete the sample row before uploading real data."
    )
    return build_xlsx(ds["headers"], [ds["example"]], f"{ds['label']} Import Template", instructions)


def build_export(dataset_key):
    """build export."""
    ds = dataset_or_404(dataset_key)
    return build_xlsx(ds["export_headers"], ds["exporter"](), f"{ds['label']} Export")


def read_uploaded_file(upload):
    """read uploaded file."""
    name = upload.name.lower()
    if name.endswith(".csv"):
        raw = upload.read().decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(raw))
        return [dict(row) for row in reader]

    if name.endswith(".xlsx"):
        wb = load_workbook(upload, read_only=True, data_only=True)
        ws = wb["Data"] if "Data" in wb.sheetnames else wb.active
        rows = ws.iter_rows(values_only=True)
        try:
            headers = [str(x).strip() if x is not None else "" for x in next(rows)]
        except StopIteration:
            return []
        output = []
        for vals in rows:
            if not any(v is not None and str(v).strip() != "" for v in vals):
                continue
            output.append({headers[i]: vals[i] if i < len(vals) else None for i in range(len(headers))})
        return output

    raise ValueError("Only .xlsx and .csv files are supported.")


def import_dataset(dataset_key, upload, user, dry_run=False):
    """import dataset."""
    ds = dataset_or_404(dataset_key)
    job = DataExchangeJob.objects.create(
        reference=next_reference("IMP"),
        dataset=dataset_key,
        direction="import",
        original_filename=upload.name,
        performed_by=user,
    )

    try:
        rows = read_uploaded_file(upload)
        if not rows:
            raise ValueError("The uploaded file contains no data rows.")

        actual_headers = set(rows[0].keys())
        missing = [h for h in ds["headers"] if h not in actual_headers]
        if missing:
            raise ValueError("Missing required template columns: " + ", ".join(missing))

        errors = []
        success = 0

        for idx, row in enumerate(rows, start=2):
            try:
                with transaction.atomic():
                    ds["importer"](row, user)
                    if dry_run:
                        transaction.set_rollback(True)
                success += 1
            except Exception as exc:
                errors.append(f"Row {idx}: {exc}")

        job.total_rows = len(rows)
        job.successful_rows = success
        job.failed_rows = len(errors)
        job.error_report = "\n".join(errors)
        job.status = "completed_errors" if errors else "completed"
        job.completed_at = timezone.now()
        job.save(update_fields=[
            "total_rows","successful_rows","failed_rows","error_report","status","completed_at"
        ])
        return job

    except Exception as exc:
        job.status = "failed"
        job.error_report = str(exc)
        job.completed_at = timezone.now()
        job.save(update_fields=["status","error_report","completed_at"])
        raise
