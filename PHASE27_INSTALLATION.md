# GIFMIS Phase 27 — Multi-Tenant Business Entities & Four-Stage Payment Vouchers

## Business Entity Structure

- BE 00 — Accountant General's Department (central Government payment processing)
- BE 01 through BE 36 — Ministries / Departments / Agencies (MDAs)

Every normal Government user must be assigned to one OrganizationUnit in `accounts.User.organization`.
The OrganizationUnit must have a BE code.

## Data Isolation

An MDA user is scoped to the organization/BE attached to their user account.

Example:
- User A belongs to BE 07.
- User A may see BE 07 data.
- User A must not see BE 05, BE 12, BE 25, etc.

BE 00 is NOT automatically a global administrator.
BE 00 receives cross-Government access to the payment-voucher queue because AGD processes Government payments.

Django superusers remain administrative global users.

## Payment Voucher Process

1. MDA prepares Payment Voucher.
2. MDA Approver 1 approves.
3. MDA Approver 2 approves.
4. Voucher becomes available to BE 00 / AGD.
5. AGD Approver 1 processes and approves.
6. AGD Approver 2 gives final approval / authorization.
7. BE 00 executes payment and records bank/payment reference.

Required separation:
- Preparer != MDA Approver 1
- MDA Approver 1 != MDA Approver 2
- AGD Approver 1 != AGD Approver 2
- MDA approvers must belong to the voucher's MDA.
- AGD approvers must belong to BE 00.

## New Groups / Roles

Run:
    python manage.py seed_security

The seed now creates:
- MDA Voucher Approver 1
- MDA Voucher Approver 2
- AGD Voucher Approver 1
- AGD Voucher Approver 2
- AGD Payment Officer

Assign the correct group to each officer.

## Business Entity Setup

Run:
    python manage.py seed_business_entities

The command:
- creates/configures BE 00 as Accountant General's Department;
- preserves explicit BE codes;
- infers numeric organization codes where possible;
- temporarily assigns remaining organizations sequential BE 01-36.

IMPORTANT: Review the mapping in Django Admin before production.

## Installation on your CURRENT WORKING gifmis2 project

1. BACK UP the project and database.
2. Copy the folders/files in this patch over your existing project.
3. Add the two settings lines listed in:
       core/phase27_settings_snippet.txt
4. Run:
       python manage.py check
       python manage.py migrate
       python manage.py seed_security
       python manage.py seed_business_entities
5. In Django Admin:
   - review BE 00-36 assignments;
   - assign each user to the correct organization;
   - assign MDA/AGD voucher approval groups.
6. Run:
       python manage.py runserver

## Important Migration Assumption

This patch assumes your current project has:
- organizations.0001_initial applied
- payables.0001_initial applied

Your latest `showmigrations` output confirmed those migrations are applied.


## System-Wide MDA Isolation Added

Phase 27 also includes:
- tenant-scoped list/detail queries across the major Government modules;
- a request-level tenant context;
- a generic database pre-save guard for models with a direct `organization` field;
- MDA dashboard KPI scoping;
- cross-BE writes blocked for ordinary users.

The following areas are explicitly tenant-scoped in the patch:
Budget, Commitments, Procurement, General Ledger, Payroll, Assets, Projects,
Advances, Contracts, Cash Planning, Revenue, Revenue Administration, HRMIS,
Budget Preparation and Treasury.

Supplier master data remains Government-wide because suppliers may serve multiple MDAs.
BE 00 cross-BE access remains deliberately limited to Government payment-voucher processing.
