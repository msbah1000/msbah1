# Phase 29 Upgrade Guide

This release adds the General Ledger/AP/AR integration to the existing multi-tenant GIFMIS.

## IMPORTANT
Back up the database and current project before copying files.

Because your current Windows project already has locally generated `0001_initial`
migrations, preserve those migration files. Do NOT replace your working migration
history with migration folders from an older ZIP.

## Commands
```powershell
python manage.py check
python manage.py makemigrations ledger payables revenue receivables
python manage.py migrate
python manage.py seed_gl_configuration
python manage.py seed_security
python manage.py runserver
```

## Required setup
Create/open the fiscal year and accounting period before attempting automatic posting.
Review the Government control accounts under General Ledger > Posting Configuration.

## Posting flow
AP invoice approval:
Dr Expense/Asset
Cr AP Control

AP payment by BE 00:
Dr AP Control
Cr Bank
Cr Withholding/Retention payable, if applicable

AR invoice approval:
Dr AR Control
Cr Revenue
Cr VAT output, if applicable

AR receipt:
Dr Bank
Cr AR Control
