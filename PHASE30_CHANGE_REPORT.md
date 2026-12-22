# GIFMIS Phase 30 — Enterprise Core Stabilization Report

## Completed in this phase

### Security and tenancy
- Retained BE 00 / BE 01-36 multi-tenant architecture.
- Canonical role checks now resolve through Django Groups using accounts.services.
- RoleProfile remains the business metadata wrapper.
- Added production-only security settings with mandatory PostgreSQL, HTTPS, HSTS,
  secure cookies, password validators and environment secrets.
- Added liveness/readiness endpoints and correlation IDs.

### Workflow
- workflow_engine is now canonical at /workflow/.
- legacy workflow queue moved to /workflow-legacy/.
- Introduced one workflow compatibility facade for existing transaction modules.
- Direct ApprovalRequest.objects.create calls in service modules were removed.

### Accounting integrity
- Posted/reversed journals are immutable.
- Journal lines cannot be modified/deleted after posting.
- Closed periods remain protected.
- Reversal is the required correction mechanism.

### Audit integrity
- Audit records are append-only through the application.
- Audit events are SHA-256 hash chained.
- Added correlation ID, session, IP, user-agent and BE context fields.

### Document sequencing
- Added core.SystemSequence as the canonical, concurrency-safe Government
  document-number generator.
- Refactored module service _seq helpers away from hard-coded 000001 fallbacks
  and count()+1 patterns.

### Dashboard integrity
- Removed fabricated financial KPI fallback values.
- Empty systems show zero/unavailable rather than believable sample Government figures.
- Contract dashboard alert is tenant scoped.

### Automated testing foundation
Added regression tests for:
- MDA tenant isolation
- canonical role resolution
- document sequence monotonicity
- balanced GL posting
- closed-period rejection
- posted-journal immutability
- audit hash chain and audit immutability
- workflow assignment and completion

### Operational readiness
Added:
- config.settings_production
- config.settings_test
- .env.production.example
- check_enterprise_readiness management command
- architecture decision record
- Phase 30 upgrade guide

## Deliberately retained for backward compatibility

The following are not the future canonical architecture but remain temporarily to avoid
breaking the current database and screens:

- accounts.Role
- accounts.UserRole
- workflow.ApprovalRequest
- /workflow-legacy/

They should be data-migrated and removed in a controlled later release rather than
deleted abruptly.

## Still required before production

Phase 30 is a stabilization milestone, not production certification. Remaining
high-priority work includes:

1. Authoritative migration baseline generated and tested on the user's working DB.
2. Full automated test execution in Windows/staging PostgreSQL.
3. SSO/MFA implementation, preferably Government IdP + OIDC/SAML/WebAuthn/TOTP.
4. Secrets manager and certificate lifecycle.
5. PostgreSQL high availability and disaster recovery.
6. Centralized SIEM/log aggregation.
7. Banking/API gateway integration.
8. Data warehouse and statutory financial reporting.
9. Performance/load/security testing.
10. Independent penetration testing and UAT.
