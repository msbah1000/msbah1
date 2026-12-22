"""Module: admin.
"""
from django.contrib import admin
from .models import *

admin.site.register(AdvanceType)
admin.site.register(StaffAdvance)
admin.site.register(AdvanceRetirement)
admin.site.register(PettyCashFund)
admin.site.register(PettyCashTransaction)
admin.site.register(StaffClaim)
