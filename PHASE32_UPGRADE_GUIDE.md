# GIFMIS Phase 32 Upgrade Guide
## Treasury Single Account, Banking, Cash Management & Automatic Bank Reconciliation

### Purpose
Phase 32 strengthens BE 00 / Accountant General's Department as the central Government
Treasury and payment-processing hub while preserving MDA visibility controls.

### Major capabilities
- Government bank account registry
- Treasury Single Account membership/hierarchy
- bank-to-GL account mapping
- minimum operating cash buffers
- Government payment scheduling and prioritization
- Treasury payment batches
- controlled payment release and bank confirmation
- actual-bank-account GL settlement
- inter-Government-bank/TSA transfers with double-entry GL posting
- consolidated cash forecasting
- daily Treasury liquidity position
- bank statement manual entry
- CSV bank statement import
- duplicate-file hash control
- automatic payment/receipt matching
- bank reconciliation preparation/review/final approval
- reconciliation exception register
- last-reconciled-date tracking

### Critical payment rule
A Government Payment Voucher must complete:
1. MDA Approver 1
2. MDA Approver 2
3. AGD Approver 1
4. AGD Approver 2

Only then may BE 00 place it on the Treasury payment schedule.

### Bank settlement accounting
The payment settlement journal now credits the GL account mapped to the ACTUAL
Government bank account used in the Treasury payment batch. It no longer relies only
on a generic default bank account.

### Applying to current gifmis2
Back up the project and database first. Preserve existing local migrations.

Copy the Phase 32 upgrade patch into the working project, then run:

    python manage.py check
    python manage.py makemigrations treasury payables
    python manage.py migrate
    python manage.py seed_security
    python manage.py test treasury payables ledger core
    python manage.py check_enterprise_readiness
    python manage.py runserver

### Configuration before functional testing
1. Confirm BE 00 is Accountant General's Department.
2. Create Government bank accounts under Treasury.
3. Identify the primary Treasury Single Account.
4. Mark relevant accounts as TSA members.
5. Map every payment/transfer bank account to its GL natural account.
6. Set minimum operating balances where required.
7. Assign Treasury roles.
8. Ensure fiscal year/accounting period are open.

### CSV statement import
Use:
    docs/treasury/bank_statement_import_template.csv

Required columns:
- transaction_date
- description
- debit
- credit

Optional:
- value_date
- bank_reference

Dates use YYYY-MM-DD.

### Reconciliation segregation of duties
- Preparer cannot review own reconciliation.
- Preparer/reviewer cannot give final approval.
- Difference must be zero before final approval.
- Unmatched statement lines must be resolved before final approval.

### Important
This phase provides the GIFMIS banking integration framework. It does NOT contain a
live Central Bank or commercial-bank API credential/connection. Real banking APIs,
message standards, signing certificates, HSM/key management and bank-specific
integration specifications must be configured with the relevant institutions.
