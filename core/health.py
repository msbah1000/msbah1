"""Module: health.
"""
from django.db import connection
from django.http import JsonResponse
from django.views.decorators.http import require_GET

@require_GET
def live(request):
    """live."""
    return JsonResponse({"status":"ok","service":"gifmis"})

@require_GET
def ready(request):
    """ready."""
    checks={"database":False}
    status=200
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        checks["database"]=True
    except Exception:
        status=503
    return JsonResponse(
        {"status":"ready" if status==200 else "not_ready","checks":checks},
        status=status
    )
