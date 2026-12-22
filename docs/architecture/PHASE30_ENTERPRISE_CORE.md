# GIFMIS Phase 30 — Enterprise Core Architecture

## Architectural decisions

### 1. Canonical authorization
Django Group is the executable authorization source. `system_admin.RoleProfile`
provides GIFMIS business metadata around a Group. New code uses
`accounts.services.user_has_role()`.

`accounts.Role` and `accounts.UserRole` are retained only for backward compatibility
until data migration is completed. New modules must not depend on them.

### 2. Canonical workflow
`workflow_engine` is the authoritative workflow implementation and is mounted at
`/workflow/`.

The old `workflow.ApprovalRequest` queue remains temporarily under
`/workflow-legacy/` for compatibility. New transaction code calls
`workflow.services.create_approval_request()` rather than writing directly to the
legacy model.

### 3. Canonical document sequencing
`core.SystemSequence` is the authoritative concurrency-safe numbering service.
New transaction references must be generated via `core.sequences.next_reference()`.
Unsafe `count()+1` and hard-coded `000001` fallbacks are prohibited.

### 4. Accounting integrity
Posted and reversed journals are immutable. Corrections are made using reversal
journals. Closed accounting periods reject posting.

### 5. Tenant isolation
BE 01–36 users are restricted to their own MDA. BE 00 obtains cross-MDA access only
for explicitly approved central functions such as Government payment processing.
Superuser access is reserved for technical administration.

### 6. Audit integrity
Application audit events are append-only and hash chained. Correlation ID, client IP,
session, user agent and BE context are captured where available.

### 7. No fabricated financial data
Production-facing dashboards must show actual values, zero, unavailable, or
"No data". Financial mock values are prohibited outside fixtures/demo environments.

### 8. Environment separation
Development uses `config.settings`.
Testing uses `config.settings_test`.
Production uses `config.settings_production` and mandates PostgreSQL, HTTPS and
secure cookie settings.

## Next architectural migrations
1. Migrate legacy Role/UserRole data to Django Group + RoleProfile.
2. Migrate legacy ApprovalRequest-only workflows into WorkflowDefinition/Instance.
3. Replace remaining module-specific sequences with SystemSequence.
4. Baseline authoritative Django migrations across all apps.
5. Add SSO/MFA integration and a secrets-management solution.
