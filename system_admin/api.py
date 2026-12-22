"""Module: api.
"""
import json
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from reporting.services import executive_snapshot
from ledger.models import FiscalYear
from organizations.models import OrganizationUnit
from .models import ApiClient, IntegrationLog
from .services import verify_api_key, log_integration

def _auth(request, scope=None):
    """auth."""
    client_id = request.headers.get("X-Client-ID", "")
    api_key = request.headers.get("X-API-Key", "")
    if not client_id or not api_key:
        return None
    client = ApiClient.objects.filter(client_id=client_id, active=True).first()
    if not client or not verify_api_key(api_key, client):
        return None
    scopes = {x.strip() for x in client.allowed_scopes.split(",") if x.strip()}
    if scope and scope not in scopes and "*" not in scopes:
        return None
    return client

@require_GET
def health(request):
    """health."""
    return JsonResponse({"status":"ok","service":"GIFMIS"})

@require_GET
def executive_summary(request):
    """executive summary."""
    client = _auth(request, "reporting.read")
    if not client:
        return JsonResponse({"detail":"Unauthorized"}, status=401)

    fy = FiscalYear.objects.filter(pk=request.GET.get("fiscal_year")).first() if request.GET.get("fiscal_year") else None
    org = OrganizationUnit.objects.filter(pk=request.GET.get("organization")).first() if request.GET.get("organization") else None
    snap = executive_snapshot(fy, org)

    payload = {
        "performance": {k:str(v) for k,v in snap["performance"].items()},
        "position": {k:str(v) for k,v in snap["position"].items()},
        "budget": {k:str(v) for k,v in snap["budget"].items()},
        "cash_total": str(snap["cash_total"]),
        "revenue": {k:str(v) for k,v in snap["revenue"].items()},
        "payroll": {k:str(v) for k,v in snap["payroll"].items()},
        "debt": {k:str(v) for k,v in snap["debt"].items()},
    }
    correlation_id = request.headers.get("X-Correlation-ID","")
    log_integration(
        direction="inbound",
        operation="executive_summary",
        correlation_id=correlation_id or f"api-{client.client_id}",
        request_payload=dict(request.GET),
        response_payload=payload,
        http_status=200,
        status="success",
    )
    return JsonResponse(payload)
