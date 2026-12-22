"""Module: views.
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from .forms import (
    SystemSettingForm, RoleProfileForm, ApprovalMatrixForm,
    UserSecurityProfileForm, DocumentAttachmentForm, IntegrationEndpointForm
)
from .models import (
    SystemSetting, RoleProfile, ApprovalMatrix, UserSecurityProfile,
    DocumentAttachment, Notification, IntegrationEndpoint, IntegrationLog,
    ApiClient, BackupRecord
)
from .services import save_attachment, generate_api_key

def is_admin(user):
    """is admin."""
    return user.is_superuser or user.is_staff

@login_required
@user_passes_test(is_admin)
def dashboard(request):
    """dashboard."""
    return render(request, "system_admin/dashboard.html", {
        "roles": RoleProfile.objects.filter(active=True).count(),
        "locked_users": UserSecurityProfile.objects.filter(account_locked=True).count(),
        "mfa_required": UserSecurityProfile.objects.filter(mfa_required=True).count(),
        "integrations": IntegrationEndpoint.objects.filter(enabled=True).count(),
        "failed_integrations": IntegrationLog.objects.filter(status="failed").count(),
        "attachments": DocumentAttachment.objects.count(),
        "api_clients": ApiClient.objects.filter(active=True).count(),
        "recent_logs": IntegrationLog.objects.select_related("endpoint")[:8],
    })

@login_required
@user_passes_test(is_admin)
def settings_list(request):
    """settings list."""
    return render(request, "system_admin/settings_list.html", {"items":SystemSetting.objects.all()})

@login_required
@user_passes_test(is_admin)
def settings_create(request):
    """settings create."""
    form = SystemSettingForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.updated_by = request.user
        item.save()
        messages.success(request, "System setting saved.")
        return redirect("system_admin:settings_list")
    return render(request, "system_admin/simple_form.html", {"form":form,"title":"New System Setting"})

@login_required
@user_passes_test(is_admin)
def role_list(request):
    """role list."""
    return render(request, "system_admin/role_list.html", {"items":RoleProfile.objects.select_related("django_group")})

@login_required
@user_passes_test(is_admin)
def role_create(request):
    """role create."""
    form = RoleProfileForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Role profile created.")
        return redirect("system_admin:role_list")
    return render(request, "system_admin/simple_form.html", {"form":form,"title":"New Role Profile"})

@login_required
@user_passes_test(is_admin)
def matrix_list(request):
    """matrix list."""
    return render(request, "system_admin/matrix_list.html", {"items":ApprovalMatrix.objects.select_related("maker_role","checker_role","approver_role","organization")})

@login_required
@user_passes_test(is_admin)
def matrix_create(request):
    """matrix create."""
    form = ApprovalMatrixForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Approval matrix saved.")
        return redirect("system_admin:matrix_list")
    return render(request, "system_admin/simple_form.html", {"form":form,"title":"New Approval Matrix"})

@login_required
@user_passes_test(is_admin)
def security_list(request):
    """security list."""
    return render(request, "system_admin/security_list.html", {"items":UserSecurityProfile.objects.select_related("user")})

@login_required
@user_passes_test(is_admin)
def security_edit(request, pk):
    """security edit."""
    item = get_object_or_404(UserSecurityProfile, pk=pk)
    form = UserSecurityProfileForm(request.POST or None, instance=item)
    if form.is_valid():
        form.save()
        messages.success(request, "Security profile updated.")
        return redirect("system_admin:security_list")
    return render(request, "system_admin/simple_form.html", {"form":form,"title":f"Security Profile - {item.user}"})

@login_required
@user_passes_test(is_admin)
def attachment_list(request):
    """attachment list."""
    return render(request, "system_admin/attachment_list.html", {"items":DocumentAttachment.objects.select_related("uploaded_by")[:500]})

@login_required
@user_passes_test(is_admin)
def attachment_create(request):
    """attachment create."""
    form = DocumentAttachmentForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.uploaded_by = request.user
        save_attachment(item)
        messages.success(request, "Attachment uploaded with checksum.")
        return redirect("system_admin:attachment_list")
    return render(request, "system_admin/simple_form.html", {"form":form,"title":"Upload Attachment"})

@login_required
def notifications(request):
    """notifications."""
    items = Notification.objects.filter(recipient=request.user)
    return render(request, "system_admin/notifications.html", {"items":items})

@login_required
def notification_read(request, pk):
    """notification read."""
    item = get_object_or_404(Notification, pk=pk, recipient=request.user)
    if request.method == "POST":
        item.read = True
        item.read_at = timezone.now()
        item.save(update_fields=["read","read_at"])
    return redirect("system_admin:notifications")

@login_required
@user_passes_test(is_admin)
def integration_list(request):
    """integration list."""
    return render(request, "system_admin/integration_list.html", {"items":IntegrationEndpoint.objects.all()})

@login_required
@user_passes_test(is_admin)
def integration_create(request):
    """integration create."""
    form = IntegrationEndpointForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Integration endpoint saved.")
        return redirect("system_admin:integration_list")
    return render(request, "system_admin/simple_form.html", {"form":form,"title":"New Integration Endpoint"})

@login_required
@user_passes_test(is_admin)
def integration_logs(request):
    """integration logs."""
    return render(request, "system_admin/integration_logs.html", {"items":IntegrationLog.objects.select_related("endpoint")[:1000]})

@login_required
@user_passes_test(is_admin)
def api_clients(request):
    """api clients."""
    return render(request, "system_admin/api_clients.html", {"items":ApiClient.objects.all()})

@login_required
@user_passes_test(is_admin)
def api_client_generate(request):
    """api client generate."""
    if request.method == "POST":
        name = request.POST.get("name","").strip()
        client_id = request.POST.get("client_id","").strip()
        scopes = request.POST.get("scopes","reporting.read").strip()
        if not name or not client_id:
            messages.error(request, "Name and Client ID are required.")
        else:
            raw, digest = generate_api_key()
            ApiClient.objects.create(name=name, client_id=client_id, api_key_hash=digest, allowed_scopes=scopes)
            messages.success(request, f"API client created. Copy this key now: {raw}")
    return redirect("system_admin:api_clients")

@login_required
@user_passes_test(is_admin)
def backups(request):
    """backups."""
    return render(request, "system_admin/backups.html", {"items":BackupRecord.objects.all()[:200]})

@login_required
@user_passes_test(is_admin)
def backup_create(request):
    """backup create."""
    from django.core.management import call_command
    from django.contrib import messages
    if request.method == "POST":
        btype = request.POST.get("type", "full")
        be_code = request.POST.get("be_code") or None
        try:
            call_command("backup_system", "--type", btype, "--user", request.user.username,
                         "--be-code", be_code if be_code else None)
            messages.success(request, "Backup initiated successfully.")
        except Exception as exc:
            messages.error(request, "Backup failed: {}".format(exc))
    return redirect("system_admin:backups")

@login_required
@user_passes_test(is_admin)
def backup_restore(request, pk):
    """backup restore."""
    from django.core.management import call_command
    from django.contrib import messages
    item = get_object_or_404(BackupRecord, pk=pk)
    if request.method == "POST":
        try:
            call_command("restore_system", "--backup-file", item.file_path, "--user", request.user.username, "--force")
            messages.success(request, "Restore completed successfully.")
        except Exception as exc:
            messages.error(request, "Restore failed: {}".format(exc))
    return redirect("system_admin:backups")
