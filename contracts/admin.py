"""Module: admin.
"""
from django.contrib import admin
from .models import *
for m in [Contract,ContractMilestone,ContractGuarantee,ContractVariation,ContractExtension,ContractClaim,ContractDispute,PaymentCertificate,SupplierPerformanceReview,FrameworkAgreement,FrameworkSupplier]:
    admin.site.register(m)
