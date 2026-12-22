"""Module: views.
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import get_object_or_404, redirect, render
from .forms import WorkflowDefinitionForm, WorkflowStepForm, DelegationForm, EscalationRuleForm
from .models import WorkflowDefinition, WorkflowStep, WorkflowInstance, WorkflowTask, Delegation, EscalationRule
from .services import act_on_task, my_tasks, refresh_delegations, escalate_overdue_tasks

def is_admin(user):
    """is admin."""
    return user.is_superuser or user.is_staff

@login_required
def dashboard(request):
    """dashboard."""
    refresh_delegations()
    tasks = my_tasks(request.user)
    return render(request, "workflow_engine/dashboard.html", {
        "my_tasks": tasks[:20],
        "pending_count": tasks.count(),
        "started": WorkflowInstance.objects.filter(initiated_by=request.user).count(),
        "approved": WorkflowInstance.objects.filter(initiated_by=request.user, status="approved").count(),
        "returned": WorkflowInstance.objects.filter(initiated_by=request.user, status="returned").count(),
    })

@login_required
def task_list(request):
    """task list."""
    refresh_delegations()
    return render(request, "workflow_engine/task_list.html", {"items":my_tasks(request.user)})

@login_required
def task_detail(request, pk):
    """task detail."""
    item = get_object_or_404(WorkflowTask.objects.select_related("instance","step","assigned_role"), pk=pk)
    return render(request, "workflow_engine/task_detail.html", {"item":item})

@login_required
def task_action(request, pk, decision):
    """task action."""
    item = get_object_or_404(WorkflowTask, pk=pk)
    if request.method == "POST":
        try:
            act_on_task(item, request.user, decision, request.POST.get("comments",""), request)
            messages.success(request, f"Task {decision}.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("workflow_engine:task_list")

@login_required
def history(request):
    """history."""
    items = WorkflowInstance.objects.filter(
        initiated_by=request.user
    ).select_related("workflow","current_step").order_by("-initiated_at")
    return render(request, "workflow_engine/history.html", {"items":items})

@login_required
def delegation_list(request):
    """delegation list."""
    refresh_delegations()
    return render(request, "workflow_engine/delegation_list.html", {
        "items":Delegation.objects.filter(delegator=request.user).select_related("delegate","role")
    })

@login_required
def delegation_create(request):
    """delegation create."""
    form = DelegationForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.delegator = request.user
        item.full_clean()
        item.save()
        messages.success(request, "Delegation created.")
        return redirect("workflow_engine:delegation_list")
    return render(request, "workflow_engine/simple_form.html", {"form":form,"title":"New Approval Delegation"})

@login_required
@user_passes_test(is_admin)
def definition_list(request):
    """definition list."""
    return render(request, "workflow_engine/definition_list.html", {"items":WorkflowDefinition.objects.all()})

@login_required
@user_passes_test(is_admin)
def definition_create(request):
    """definition create."""
    form = WorkflowDefinitionForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect("workflow_engine:definition_list")
    return render(request, "workflow_engine/simple_form.html", {"form":form,"title":"New Workflow Definition"})

@login_required
@user_passes_test(is_admin)
def step_create(request):
    """step create."""
    form = WorkflowStepForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect("workflow_engine:definition_list")
    return render(request, "workflow_engine/simple_form.html", {"form":form,"title":"New Workflow Step"})

@login_required
@user_passes_test(is_admin)
def escalation_list(request):
    """escalation list."""
    return render(request, "workflow_engine/escalation_list.html", {"items":EscalationRule.objects.select_related("workflow","step","escalate_to_role")})

@login_required
@user_passes_test(is_admin)
def escalation_create(request):
    """escalation create."""
    form = EscalationRuleForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect("workflow_engine:escalation_list")
    return render(request, "workflow_engine/simple_form.html", {"form":form,"title":"New Escalation Rule"})

@login_required
@user_passes_test(is_admin)
def escalation_run(request):
    """escalation run."""
    if request.method == "POST":
        count = escalate_overdue_tasks()
        messages.success(request, f"Escalation scan completed for {count} overdue task(s).")
    return redirect("workflow_engine:escalation_list")
