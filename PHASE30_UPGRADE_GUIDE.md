# GIFMIS Phase 30 Upgrade Guide

## Purpose
Enterprise Core Stabilization & Architecture Refactor.

## Before applying
1. Back up the current project.
2. Back up the database.
3. Keep a copy of all existing local `migrations/` folders.
4. Apply Phase 30 source files without deleting your local migration history.

## Database changes introduced
- core.SystemSequence
- expanded immutable AuditLog fields
- any model changes inherited from Phase 29 not yet migrated

Generate migrations on the working project:
    python manage.py check
    python manage.py makemigrations core audit ledger
    python manage.py makemigrations
    python manage.py migrate

## Configuration
For local development:
    python manage.py check_enterprise_readiness

For production:
    set DJANGO_SETTINGS_MODULE=config.settings_production

The production settings require PostgreSQL and environment-supplied secrets.

## Regression tests
Run:
    python manage.py test accounts core audit ledger workflow_engine

Then:
    python manage.py test

Do not deploy a release with failing tests.

## Workflow URL change
Canonical workflow engine:
    /workflow/

Legacy queue:
    /workflow-legacy/

## Required operational principle
No posted financial transaction may be corrected by direct editing. Use reversal and
replacement entries.
