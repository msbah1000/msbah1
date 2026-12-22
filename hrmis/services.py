"""Module: services.
"""
from django.db import transaction
from django.utils import timezone
from audit.models import AuditLog

def _seq(prefix):
    """seq."""
    from core.sequences import next_reference
    return next_reference(prefix)

@transaction.atomic
def fill_establishment_post(profile):
    """fill establishment post."""
    post = profile.post
    if post.vacancies <= 0:
        raise ValueError("No establishment vacancy is available for this post.")
    post.filled_positions += 1
    post.status = "filled" if post.filled_positions >= post.approved_positions else "vacant"
    post.save(update_fields=["filled_positions","status"])
    return post

@transaction.atomic
def approve_leave(req, user):
    """approve leave."""
    balance = req.employee.leave_balances.filter(leave_type=req.leave_type, year=req.start_date.year).first()
    if balance and req.days_requested > balance.available:
        raise ValueError("Insufficient leave balance.")
    req.status = "approved"
    req.approved_by = user
    req.save(update_fields=["status","approved_by"])
    if balance:
        balance.used += req.days_requested
        balance.save(update_fields=["used"])
    try:
        profile = req.employee.hr_profile
        profile.status = "on_leave"
        profile.save(update_fields=["status"])
    except Exception:
        pass

@transaction.atomic
def implement_personnel_action(action, user):
    """implement personnel action."""
    employee = action.employee
    if action.new_basic_salary is not None:
        employee.basic_salary = action.new_basic_salary
    if action.to_organization_id:
        employee.organization = action.to_organization
    employee.save()
    try:
        profile = employee.hr_profile
        if action.to_grade_id:
            profile.post.grade = action.to_grade
            profile.post.save(update_fields=["grade"])
        profile.work_location = profile.work_location
        profile.save()
    except Exception:
        pass
    action.status = "implemented"
    action.approved_by = user
    action.save(update_fields=["status","approved_by"])
    AuditLog.objects.create(user=user, action="approve", module="hrmis", record_reference=action.reference, description="Personnel action implemented.")

@transaction.atomic
def process_separation(sep, user):
    """process separation."""
    employee = sep.employee
    if hasattr(employee, "status"):
        employee.status = "inactive"
        employee.save(update_fields=["status"])
    try:
        profile = employee.hr_profile
        profile.status = "separated"
        profile.save(update_fields=["status"])
        post = profile.post
        post.filled_positions = max(post.filled_positions - 1, 0)
        post.status = "vacant" if post.vacancies > 0 else post.status
        post.save(update_fields=["filled_positions","status"])
    except Exception:
        pass
    sep.approved_by = user
    sep.save()
