"""Module: views.
"""
import json
import hashlib
import hmac
import ipaddress
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, render
from django.views.decorators.csrf import csrf_exempt
from django.core.cache import cache

from core.tenancy import is_agd_user
from .models import ExternalSystem, IntegrationEndpoint, IntegrationMessage
from .services import create_inbound_message
from system_admin.models import ApiClient


def _validate_api_key(request):
    """Validate API key from X-Client-ID and X-API-Key headers."""
    client_id = request.headers.get("X-Client-ID", "").strip()
    api_key = request.headers.get("X-API-Key", "").strip()
    if not client_id or not api_key:
        return None
    try:
        client = ApiClient.objects.get(client_id=client_id, active=True)
        # Check rate limit (100 req/min per client)
        key = f"webhook_rate:{client_id}"
        count = cache.get(key, 0)
        if count >= 100:
            return "rate_limited"
        cache.set(key, count + 1, 60)
        # Constant-time comparison to prevent timing attacks
        expected = client.api_key_hash
        if not hmac.compare_digest(hashlib.sha256(api_key.encode()).hexdigest(), expected):
            return "invalid_key"
        return client
    except ApiClient.DoesNotExist:
        return "invalid_key"


@login_required
def dashboard(request):
    """dashboard."""
    messages = IntegrationMessage.objects.select_related("endpoint__system", "organization")
    if not (request.user.is_superuser or is_agd_user(request.user)):
        messages = messages.filter(organization=request.user.organization)

    return render(request, "integration_gateway/dashboard.html", {
        "systems": ExternalSystem.objects.filter(status="active").count(),
        "endpoints": IntegrationEndpoint.objects.filter(active=True).count(),
        "queued": messages.filter(status="queued").count(),
        "failed": messages.filter(status__in=["failed", "dead_letter"]).count(),
        "recent": messages[:20],
    })


@csrf_exempt
def inbound_webhook(request, system_code, endpoint_code):
    """inbound webhook — requires API key authentication (X-Client-ID / X-API-Key)."""
    if request.method != "POST":
        return JsonResponse({"detail": "POST required."}, status=405)

    # API key authentication
    auth_result = _validate_api_key(request)
    if auth_result is None:
        return JsonResponse({"detail": "Authentication required: provide X-Client-ID and X-API-Key headers."}, status=401)
    if auth_result == "invalid_key":
        return JsonResponse({"detail": "Invalid API key."}, status=401)
    if auth_result == "rate_limited":
        return JsonResponse({"detail": "Rate limit exceeded."}, status=429)

    endpoint = get_object_or_404(
        IntegrationEndpoint.objects.select_related("system"),
        system__code=system_code,
        code=endpoint_code,
        active=True,
        system__status="active",
        system__supports_inbound=True,
    )

    profile = getattr(endpoint, "webhook_security", None)
    if profile and profile.active:
        if profile.require_https and not request.is_secure():
            return JsonResponse({"detail": "HTTPS required."}, status=403)

        if profile.allowed_ip_ranges:
            remote_ip = request.META.get("REMOTE_ADDR", "")
            try:
                address = ipaddress.ip_address(remote_ip)
                allowed = any(address in ipaddress.ip_network(entry, strict=False)
                              for entry in profile.allowed_ip_ranges)
            except ValueError:
                allowed = False
            if not allowed:
                return JsonResponse({"detail": "Source IP not allowed."}, status=403)

        if profile.replay_protection and not request.headers.get("Idempotency-Key", "").strip():
            return JsonResponse({"detail": "Idempotency-Key required."}, status=400)

        if profile.require_hmac:
            signature = request.headers.get("X-GIFMIS-Signature", "").strip()
            if not signature:
                return JsonResponse({"detail": "Missing signature."}, status=401)
            supplied = signature.removeprefix("sha256=").lower()
            expected = hmac.new(
                request.headers.get("X-API-Key", "").encode("utf-8"),
                request.body,
                hashlib.sha256,
            ).hexdigest()
            if not hmac.compare_digest(supplied, expected):
                return JsonResponse({"detail": "Invalid signature."}, status=401)

    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
    except Exception:
        return HttpResponseBadRequest("Invalid JSON.")

    idempotency_key = request.headers.get("Idempotency-Key", "")
    correlation_id = request.headers.get("X-Correlation-ID", "")

    try:
        msg = create_inbound_message(
            endpoint=endpoint,
            payload=payload,
            correlation_id=correlation_id,
            idempotency_key=idempotency_key,
            transaction_reference=str(payload.get("reference", "")),
        )
    except Exception as exc:
        return JsonResponse({"detail": str(exc)}, status=409)

    return JsonResponse({
        "accepted": True,
        "message_reference": msg.reference,
        "correlation_id": msg.correlation_id,
    }, status=202)
