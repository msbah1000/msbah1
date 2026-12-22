GIFMIS PHASE 35 CORRECTION
==========================

Problem fixed
-------------
The original Phase 35 patch duplicated models that already exist in the
`audit_compliance` app:
- Risk
- AuditPlan
- AuditEngagement
- AuditFinding
- CorrectiveAction

That caused Django E304/E305 reverse-accessor clashes.

Architecture after correction
-----------------------------
audit_compliance
    Owns:
    - Government Risk Register
    - Audit Plans
    - Audit Engagements
    - Audit Findings
    - Corrective Actions
    - Anomaly Rules / Alerts

internal_controls
    Owns:
    - ControlRule
    - SegregationOfDutiesRule
    - ControlException
    - ComplianceRequirement
    - ComplianceAssessment
    - ControlEvidence

ControlEvidence can link directly to audit_compliance.AuditFinding.

Installation
------------
1. Back up:
   Copy-Item .\\db.sqlite3 .\\db_before_phase35_correction.sqlite3

2. Replace these files in the current project:
   internal_controls\\models.py
   internal_controls\\services.py
   internal_controls\\admin.py
   internal_controls\\tests.py

3. If an internal_controls migration was generated but NOT applied, delete ONLY
   that generated migration file (not __init__.py) and regenerate it.

4. Run:
   python manage.py check
   python manage.py makemigrations internal_controls
   python manage.py migrate --plan
   python manage.py migrate
   python manage.py seed_internal_controls
   python manage.py test internal_controls
   python manage.py check

IMPORTANT
---------
Do not remove audit_compliance from INSTALLED_APPS. It remains the authoritative
internal-audit/risk/anomaly subsystem.
