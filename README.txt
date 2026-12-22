GIFMIS ACCOUNTING MASTER DATA SEED
=================================

Purpose
-------
Populate the accounting classification values that exist structurally in GIFMIS
but may currently be empty.

Includes
--------
Government-wide:
- Funds
- Programmes
- Subprogrammes
- Projects
- Activities
- Functions
- Economic classifications
- Funding sources
- Geographic locations
- Counterparties

Per active Business Entity:
- Main cost centre
- Finance / Accounts
- Human Resources
- Procurement
- ICT
- Administration

Installation
------------
Copy the `coa` folder from this patch into your GIFMIS project root.

Run:
    python manage.py check
    python manage.py seed_accounting_master_data

To refresh baseline names:
    python manage.py seed_accounting_master_data --reset-baseline

Verify:
    python manage.py shell

Then:
    from coa.models import AccountingDimension
    AccountingDimension.objects.values("dimension_type").distinct()
    AccountingDimension.objects.filter(active=True).count()
    exit()

Important
---------
The supplied values are technical baseline classifications intended to make the
system functional for development and configuration. They must not be treated as
the formally approved Government of The Gambia national classification without
review/approval by the responsible authorities.
