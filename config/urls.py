"""Module: urls.
"""
from django.contrib import admin
from django.urls import include, path
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("organizations/", include("organizations.urls")),
    path("coa/", include("coa.urls")),
    path("ledger/", include("ledger.urls")),
    path("workflow-legacy/", include("workflow.urls")),
    path("audit/", include("audit.urls")),
    path("budget/", include("budget.urls")),
    path("commitments/", include("commitments.urls")),
    path("procurement/", include("procurement.urls")),
    path("payables/", include("payables.urls")),
    path("receivables/", include("receivables.urls")),
    path("treasury/", include("treasury.urls")),
    path("revenue/", include("revenue.urls")),
    path("payroll/", include("payroll.urls")),
    path("assets/", include("assets.urls")),
    path("projects/", include("projects.urls")),
    path("debt/", include("debt.urls")),
    path("advances/", include("advances.urls")),
    path("reporting/", include("reporting.urls")),
    path("audit-compliance/", include("audit_compliance.urls")),
    path("system-admin/", include("system_admin.urls")),
    path("workflow/", include("workflow_engine.urls")),
    path("official-docs/", include("official_docs.urls")),
    path("budget-preparation/", include("budget_preparation.urls")),
    path("cash-planning/", include("cash_planning.urls")),
    path("revenue-admin/", include("revenue_admin.urls")),
    path("hrmis/", include("hrmis.urls")),
    path("pensions/", include("pensions.urls")),
    path("contracts/", include("contracts.urls")),
    path("core/", include("core.urls")),
    path("", include("portal.urls")),
    path("internal-controls/", include("internal_controls.urls")),
    path("integrations/", include("integration_gateway.urls")),
    path("analytics/", include("analytics_hub.urls")),
    path("data-exchange/", include("data_exchange.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
