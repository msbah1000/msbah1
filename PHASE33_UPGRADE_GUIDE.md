# GIFMIS Phase 33 Upgrade Guide

Back up the current project and database first. Preserve the existing local migration history.

Copy the Phase 33 upgrade patch over the current project, then run:

    python manage.py check
    python manage.py makemigrations reporting
    python manage.py migrate
    python manage.py seed_accounting_master_data --reset-baseline
    python manage.py seed_statutory_reporting
    python manage.py test reporting
    python manage.py test
    python manage.py check_enterprise_readiness
    python manage.py runserver

## Setup after migration
1. Open Reporting & Analytics.
2. Review Government consolidation group membership.
3. Review FinancialStatementLine records and account mappings.
4. Ensure every inter-entity posting uses a BE-specific Counterparty dimension (BE00, BE01, etc.).
5. Run Inter-Entity Detection & Auto-Match.
6. Create a Consolidation Run for the fiscal year / period.
7. Prepare consolidation and inspect elimination adjustments.
8. Add controlled manual adjustments where required.
9. Complete the certification checklist.
10. Independent reviewer reviews the consolidation.
11. Independent final approver approves the consolidated accounts.

Do not treat the baseline statutory mappings as formally approved national reporting policy until validated by the responsible Government accounting authorities.
