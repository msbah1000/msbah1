# GIFMIS Phase 31 Upgrade Guide
## Government Chart of Accounts & Accounting Classification Framework

### Purpose
Phase 31 establishes a national accounting coding backbone shared by Budget, General
Ledger and, progressively, all financial sub-ledgers.

### Core coding structure
The framework supports:

BE / MDA
Fund
Programme
Subprogramme
Project
Activity
Function
Economic Classification
Funding Source
Geographic Location
Cost Centre
Counterparty
Natural Account

### New/expanded components
- ChartOfAccountsVersion
- enhanced Account metadata and control-account rules
- hierarchical AccountingDimension
- ClassificationCrosswalk
- CodingBlockTemplate
- CodingBlockValidationRule
- GovernmentCodingBlock
- additional JournalLine dimensions
- additional BudgetLine dimensions
- dimensional General Ledger analysis
- baseline CoA setup command
- automated CoA validation tests

### Important
The baseline account/classification codes included by the seed command are technical
starter values. They are NOT a declaration that they are the formally approved
Government of The Gambia national Chart of Accounts.

Before production, the Ministry of Finance / Accountant General should approve the
authoritative coding structure, mappings, hierarchies and reporting crosswalks.

### Applying to the current working gifmis2 installation
Back up the project and database first.

Preserve the existing local migration history. Copy the Phase 31 upgrade patch over
the current project, then run:

    python manage.py check
    python manage.py makemigrations coa ledger budget
    python manage.py migrate
    python manage.py seed_government_coa_framework
    python manage.py seed_gl_configuration
    python manage.py test coa ledger core
    python manage.py check_enterprise_readiness
    python manage.py runserver

### Recommended setup sequence
1. Create/approve a CoA version.
2. Load the formally approved natural accounts.
3. Load Government-wide classification hierarchies.
4. Load MDA-specific cost centres and locations.
5. Map GFS / financial-statement / legacy classifications.
6. Configure coding-block templates.
7. Configure control accounts in General Ledger.
8. Test Budget -> Commitment -> AP -> Payment -> GL coding.
9. Test AR / Revenue -> GL coding.
10. Validate dimensional Trial Balance and reporting.

### Accounting control principle
Control accounts such as Accounts Payable and Accounts Receivable must not be used as
uncontrolled manual-posting accounts. Transactions should reach them through the
approved sub-ledger posting engine.
