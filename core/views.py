"""Module: views.
"""
from decimal import Decimal
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import render
from organizations.models import OrganizationUnit
from coa.models import Account
from ledger.models import JournalEntry
from workflow.models import ApprovalRequest
from budget.models import BudgetVersion, BudgetLine

@login_required
def dashboard(request):
    """dashboard."""
    approved_budget = BudgetLine.objects.aggregate(v=Sum("approved_amount"))["v"] or Decimal("0.00")
    revised_budget = sum((x.revised_budget for x in BudgetLine.objects.all()), Decimal("0.00"))
    actual = BudgetLine.objects.aggregate(v=Sum("actual_amount"))["v"] or Decimal("0.00")
    context = {
        "org_count": OrganizationUnit.objects.filter(active=True).count(),
        "account_count": Account.objects.filter(active=True).count(),
        "journal_count": JournalEntry.objects.count(),
        "pending_approvals": ApprovalRequest.objects.filter(status="pending").count(),
        "budget_versions": BudgetVersion.objects.count(),
        "approved_budget": approved_budget,
        "budget_execution": (actual / revised_budget * 100) if revised_budget else 0,
        "recent_journals": JournalEntry.objects.select_related("organization").order_by("-id")[:5],
    }
    return render(request, "core/dashboard.html", context)
