"""Module: views.
"""
from pathlib import Path
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from .models import DocumentTemplate, GeneratedDocument, VerificationEvent, DocumentVoidRecord
from .services import generate_document, verify_document

@login_required
def dashboard(request):
    """dashboard."""
    return render(request, "official_docs/dashboard.html", {
        "documents": GeneratedDocument.objects.count(),
        "templates": DocumentTemplate.objects.filter(active=True).count(),
        "recent": GeneratedDocument.objects.select_related("template","generated_by")[:10],
    })

@login_required
def document_list(request):
    """document list."""
    return render(request, "official_docs/document_list.html", {
        "items": GeneratedDocument.objects.select_related("template","generated_by")[:1000]
    })

@login_required
def generate(request, document_type, pk):
    """generate."""
    if request.method == "POST":
        try:
            record = generate_document(document_type, pk, request.user)
            messages.success(request, f"Official document {record.reference} generated.")
            return redirect("official_docs:document_detail", pk=record.pk)
        except Exception as e:
            messages.error(request, str(e))
    return redirect("official_docs:dashboard")

@login_required
def document_detail(request, pk):
    """document detail."""
    item = get_object_or_404(GeneratedDocument, pk=pk)
    return render(request, "official_docs/document_detail.html", {"item":item})

@login_required
def download(request, pk):
    """download."""
    item = get_object_or_404(GeneratedDocument, pk=pk)
    path = Path(item.file_path)
    if not path.exists():
        raise Http404("Generated file not found.")
    return FileResponse(open(path, "rb"), as_attachment=True, filename=path.name)

@login_required
def void_document(request, pk):
    """void document."""
    item = get_object_or_404(GeneratedDocument, pk=pk)
    if request.method == "POST":
        reason = request.POST.get("reason","").strip()
        if not reason:
            messages.error(request, "Void reason is required.")
        elif item.status != "generated":
            messages.error(request, "Only generated documents can be voided.")
        else:
            item.status = "void"
            item.save(update_fields=["status"])
            DocumentVoidRecord.objects.create(document=item, reason=reason, voided_by=request.user)
            messages.success(request, "Document voided.")
    return redirect("official_docs:document_detail", pk=pk)

def verify(request):
    """verify."""
    code = request.GET.get("code","").strip()
    item = verify_document(code) if code else None
    if code:
        VerificationEvent.objects.create(
            document=item if item else GeneratedDocument.objects.filter(verification_code=code).first(),
            ip_address=request.META.get("REMOTE_ADDR"),
            user_agent=request.META.get("HTTP_USER_AGENT",""),
            result="valid" if item else "invalid",
        ) if item else None
    return render(request, "official_docs/verify.html", {"code":code,"item":item})
