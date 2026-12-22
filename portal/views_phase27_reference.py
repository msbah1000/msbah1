"""Module: views phase27 reference.
"""
# Reference for adapting portal/views.py:
#
# from core.tenancy import tenant_queryset, is_agd_user
#
# For MDA dashboard totals:
#   BudgetLine queryset -> tenant_queryset(BudgetLine.objects.all(), request.user)
#   Commitment queryset -> tenant_queryset(Commitment.objects.all(), request.user)
#   PaymentVoucher queryset -> tenant_queryset(PaymentVoucher.objects.all(), request.user)
#
# For AGD Government payment queue only:
#   tenant_queryset(PaymentVoucher.objects.all(), request.user, allow_agd_all=True)
#
# BE 00 should not automatically receive cross-Government access to unrelated HR,
# assets, procurement, etc. Central cross-BE access is intentionally limited to
# the payment-voucher process unless explicitly authorized.
