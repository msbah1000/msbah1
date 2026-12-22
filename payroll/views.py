"""Module: views.
"""
from core.tenancy import tenant_model
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from .forms import (
    SalaryGradeForm, EstablishmentPostForm, EmployeeForm,
    AllowanceTypeForm, DeductionTypeForm, PayrollRunForm, PayrollPaymentBatchForm
)
from .models import (
    SalaryGrade, EstablishmentPost, Employee, AllowanceType, DeductionType,
    PayrollRun, PayrollEntry, PayrollPaymentBatch, EmployeeAllowance, EmployeeDeduction
)
from .services import (
    _seq, calculate_payroll, validate_payroll, submit_payroll, approve_payroll,
    create_payment_batch, release_payment_batch, post_payroll_to_ledger
)

@login_required
def dashboard(request):
    """dashboard."""
    return render(request, "payroll/dashboard.html", {
        "employees": tenant_model(Employee, request.user, organization_field="organization").filter(status="active").count(),
        "posts": tenant_model(EstablishmentPost, request.user, organization_field="organization").filter(status="approved").count(),
        "runs": tenant_model(PayrollRun, request.user, organization_field="organization").count(),
        "pending": tenant_model(PayrollRun, request.user, organization_field="organization").filter(status="submitted").count(),
        "recent": tenant_model(PayrollRun, request.user, organization_field="organization").select_related("period","organization")[:8],
    })

@login_required
def grade_list(request):
    """grade list."""
    return render(request, "payroll/grade_list.html", {"items":SalaryGrade.objects.all()})

@login_required
def grade_create(request):
    """grade create."""
    form = SalaryGradeForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Salary grade created.")
        return redirect("payroll:grade_list")
    return render(request, "payroll/simple_form.html", {"form":form,"title":"New Salary Grade"})

@login_required
def post_list(request):
    """post list."""
    return render(request, "payroll/post_list.html", {"items":tenant_model(EstablishmentPost, request.user, organization_field="organization").select_related("organization","grade")})

@login_required
def post_create(request):
    """post create."""
    form = EstablishmentPostForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Establishment post created.")
        return redirect("payroll:post_list")
    return render(request, "payroll/simple_form.html", {"form":form,"title":"New Establishment Post"})

@login_required
def employee_list(request):
    """employee list."""
    return render(request, "payroll/employee_list.html", {"items":tenant_model(Employee, request.user, organization_field="organization").select_related("organization","post","grade")})

@login_required
def employee_create(request):
    """employee create."""
    form = EmployeeForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        emp = form.save(commit=False)
        try:
            emp.full_clean()
            emp.save()
            post = emp.post
            post.occupied_positions += 1
            post.save(update_fields=["occupied_positions"])
            messages.success(request, "Employee created.")
            return redirect("payroll:employee_list")
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "payroll/simple_form.html", {"form":form,"title":"New Employee"})

@login_required
def allowance_type_list(request):
    """allowance type list."""
    return render(request, "payroll/type_list.html", {"items":AllowanceType.objects.all(),"title":"Allowance Types"})

@login_required
def allowance_type_create(request):
    """allowance type create."""
    form = AllowanceTypeForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect("payroll:allowance_type_list")
    return render(request, "payroll/simple_form.html", {"form":form,"title":"New Allowance Type"})

@login_required
def deduction_type_list(request):
    """deduction type list."""
    return render(request, "payroll/type_list.html", {"items":DeductionType.objects.all(),"title":"Deduction Types"})

@login_required
def deduction_type_create(request):
    """deduction type create."""
    form = DeductionTypeForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect("payroll:deduction_type_list")
    return render(request, "payroll/simple_form.html", {"form":form,"title":"New Deduction Type"})

@login_required
def run_list(request):
    """run list."""
    return render(request, "payroll/run_list.html", {"items":tenant_model(PayrollRun, request.user, organization_field="organization").select_related("period","organization")})

@login_required
def run_create(request):
    """run create."""
    form = PayrollRunForm(request.POST or None)
    if form.is_valid():
        run = form.save(commit=False)
        run.reference = _seq("PAY", run.fiscal_year)
        run.prepared_by = request.user
        run.save()
        messages.success(request, f"Payroll run {run.reference} created.")
        return redirect("payroll:run_detail", pk=run.pk)
    return render(request, "payroll/simple_form.html", {"form":form,"title":"New Payroll Run"})

@login_required
def run_detail(request, pk):
    """run detail."""
    item = get_object_or_404(tenant_model(PayrollRun, request.user, organization_field="organization"), pk=pk)
    return render(request, "payroll/run_detail.html", {"item":item})

@login_required
def run_calculate(request, pk):
    """run calculate."""
    item = get_object_or_404(tenant_model(PayrollRun, request.user, organization_field="organization"), pk=pk)
    if request.method == "POST":
        try:
            calculate_payroll(item, request.user)
            messages.success(request, "Payroll calculated.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("payroll:run_detail", pk=pk)

@login_required
def run_validate(request, pk):
    """run validate."""
    item = get_object_or_404(tenant_model(PayrollRun, request.user, organization_field="organization"), pk=pk)
    if request.method == "POST":
        try:
            count = validate_payroll(item, request.user)
            if count:
                messages.error(request, f"Payroll validation found {count} critical issue(s).")
            else:
                messages.success(request, "Payroll validation passed.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("payroll:run_detail", pk=pk)

@login_required
def run_submit(request, pk):
    """run submit."""
    item = get_object_or_404(tenant_model(PayrollRun, request.user, organization_field="organization"), pk=pk)
    if request.method == "POST":
        try:
            submit_payroll(item, request.user)
            messages.success(request, "Payroll submitted for approval.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("payroll:run_detail", pk=pk)

@login_required
def run_approve(request, pk):
    """run approve."""
    item = get_object_or_404(tenant_model(PayrollRun, request.user, organization_field="organization"), pk=pk)
    if request.method == "POST":
        try:
            approve_payroll(item, request.user)
            messages.success(request, "Payroll approved.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("payroll:run_detail", pk=pk)

@login_required
def run_post(request, pk):
    """run post."""
    item = get_object_or_404(tenant_model(PayrollRun, request.user, organization_field="organization"), pk=pk)
    if request.method == "POST":
        try:
            journal = post_payroll_to_ledger(item, request.user)
            messages.success(request, f"Payroll posted as {journal.reference}.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("payroll:run_detail", pk=pk)

@login_required
def batch_create(request, pk):
    """batch create."""
    run = get_object_or_404(tenant_model(PayrollRun, request.user, organization_field="organization"), pk=pk)
    form = PayrollPaymentBatchForm(request.POST or None)
    if form.is_valid():
        try:
            batch = create_payment_batch(run, form.cleaned_data["treasury_bank_account"], request.user)
            messages.success(request, f"Payroll payment batch {batch.reference} created.")
            return redirect("payroll:batch_detail", pk=batch.pk)
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "payroll/simple_form.html", {"form":form,"title":"Create Payroll Payment Batch"})

@login_required
def batch_detail(request, pk):
    """batch detail."""
    item = get_object_or_404(PayrollPaymentBatch, pk=pk)
    return render(request, "payroll/batch_detail.html", {"item":item})

@login_required
def batch_release(request, pk):
    """batch release."""
    item = get_object_or_404(PayrollPaymentBatch, pk=pk)
    if request.method == "POST":
        ref = request.POST.get("bank_file_reference","").strip()
        try:
            release_payment_batch(item, request.user, ref)
            messages.success(request, "Payroll payment batch released.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("payroll:batch_detail", pk=pk)




def _entry_lines(entry):
    """entry lines."""
    # Prefer month-specific imported snapshot (HITSDNA history) when present for exact figures.
    snap = entry.line_snapshot or {}
    if isinstance(snap, dict) and (snap.get('allowances') or snap.get('deductions')):
        allowance_rows = snap.get('allowances') or []
        deduction_rows = snap.get('deductions') or []
        # Normalize snapshot keys for template rendering (amount/balance may be strings).
        allowance_rows = [{'code':r.get('code',''),'name':r.get('name',''),'amount':r.get('amount',0),'balance':r.get('balance')} for r in allowance_rows]
        deduction_rows = [{'code':r.get('code',''),'name':r.get('name',''),'amount':r.get('amount',0),'balance':r.get('balance')} for r in deduction_rows]
        return allowance_rows, deduction_rows
    # Fallback: compute from current active employee assignments (when no history snapshot exists).
    emp = entry.employee
    allowances = EmployeeAllowance.objects.filter(employee=emp, active=True).select_related('allowance_type')
    deductions = EmployeeDeduction.objects.filter(employee=emp, active=True).select_related('deduction_type')
    allowance_rows = []
    for a in allowances:
        if a.allowance_type.calculation_method == 'percent_basic':
            amt = (emp.grade.basic_salary * a.value / 100) if emp.grade_id else 0
        elif a.allowance_type.calculation_method == 'percent_gross':
            amt = (entry.gross_pay * a.value / 100)
        else:
            amt = a.value
        allowance_rows.append({'name': a.allowance_type.name, 'code': a.allowance_type.code, 'amount': amt})
    deduction_rows = []
    for d in deductions:
        if d.deduction_type.calculation_method == 'percent_basic':
            amt = (emp.grade.basic_salary * d.value / 100) if emp.grade_id else 0
        elif d.deduction_type.calculation_method == 'percent_gross':
            amt = (entry.gross_pay * d.value / 100)
        else:
            amt = d.value
        deduction_rows.append({'name': d.deduction_type.name, 'code': d.deduction_type.code, 'amount': amt})
    return allowance_rows, deduction_rows
@login_required
def payslip_lookup(request):
    """payslip lookup."""
    employee_id = (request.GET.get('employee_id') or '').strip()
    month = (request.GET.get('month') or '').strip()
    year = (request.GET.get('year') or '').strip()
    employee = None
    entry = None
    entries = []
    allowance_rows = []
    deduction_rows = []
    message = ''
    if employee_id or (month and year):
        qs = PayrollEntry.objects.select_related('employee','employee__organization','employee__grade','payroll_run','payroll_run__period','payroll_run__fiscal_year')
        if employee_id:
            # Accept employee_number, EMP-<id>, or numeric DB id for convenience.
            employee = Employee.objects.filter(employee_number=employee_id).select_related('organization','grade').first()
            if not employee and employee_id.isdigit():
                employee = Employee.objects.filter(employee_number=f"EMP-{employee_id}").select_related('organization','grade').first()
            if not employee and employee_id.isdigit():
                employee = Employee.objects.filter(pk=int(employee_id)).select_related('organization','grade').first()
            if employee:
                qs = qs.filter(employee=employee)
            else:
                qs = qs.none()
        if year:
            qs = qs.filter(payroll_run__period__fiscal_year__name=str(year))
        if month:
            qs = qs.filter(payroll_run__period__start_date__month=int(month))
        entries = list(qs.order_by('-payroll_run__status','-payroll_run__approved_at','-payroll_run__period__start_date','-id')[:5])
        if not entries:
            message = 'No payslip found for the selected employee/month/year.'
        else:
            approved = [e for e in entries if e.payroll_run.status in ('approved','posted','paid','payment_ready')]
            entry = approved[0] if approved else entries[0]
            allowance_rows, deduction_rows = _entry_lines(entry)
    context = {
        'employee_id': employee_id, 'month': month, 'year': year,
        'employee': employee, 'entry': entry, 'entries': [], 'message': message,
        'allowance_rows': allowance_rows, 'deduction_rows': deduction_rows,
        'months': [(i,str(i)) for i in range(1,13)],
    }
    return render(request, 'payroll/payslip_lookup.html', context)

@login_required
def payslip_print(request, entry_id):
    """payslip print."""
    entry = get_object_or_404(
        PayrollEntry.objects.select_related(
            'employee','employee__organization','employee__grade','employee__post',
            'payroll_run','payroll_run__period','payroll_run__fiscal_year','payroll_run__organization'
        ),
        pk=entry_id
    )
    emp = entry.employee
    allowance_rows, deduction_rows = _entry_lines(entry)
    context = {
        'entry': entry, 'employee': emp, 'run': entry.payroll_run,
        'allowance_rows': allowance_rows, 'deduction_rows': deduction_rows,
    }
    return render(request, 'payroll/payslip_print.html', context)
