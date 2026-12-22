# GIFMIS - Phases 1 & 2

Government Integrated Financial Management Information System.

## Phase 1: Foundation
- Accounts and role foundation
- Government organization hierarchy
- Chart of Accounts and dimensions
- Fiscal years and accounting periods
- General Ledger journals
- Approval workflow foundation
- Audit log foundation

## Phase 2: Budget Management
- Programmes
- Budget ceilings
- Budget versions
- Budget lines
- Budget submissions
- Appropriations
- Budget releases
- Virement requests
- Supplementary budget requests
- Revised and available budget calculations
- Approval queue integration
- Budget audit records
- Management dashboard metrics

## Setup

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_gifmis
python manage.py seed_budget
python manage.py runserver
```

Application: http://127.0.0.1:8000/
Admin: http://127.0.0.1:8000/admin/
Budget: http://127.0.0.1:8000/budget/

SQLite is used by default for development. Set DB_ENGINE=postgres and database environment variables for PostgreSQL.

## Phase 3 - Budget Execution & Commitment Control

This cumulative release adds:
- Commitment register
- Real-time budget availability checks
- Approved commitment reservation
- COM reference numbers
- Submission and approval workflow
- Segregation of duties: creator cannot approve own commitment
- Partial and full commitment liquidation
- LIQ reference numbers
- Budget control pass/fail audit log
- Commitment amendment data model

Run:
```bash
pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py runserver
```


## Phase 4 - Procurement & Supplier Management

Added:
- Central Government Supplier Register
- Purchase requisitions with item lines
- Requisition budget checks
- Approval creates and approves a purchase commitment
- Purchase orders linked to commitments
- Goods/service receipt notes (GRN)
- Partial and full receipt tracking
- PO outstanding quantity tracking
- Procurement audit trail
- Automatic PR / PO / GRN references

Core flow:
Purchase Requisition -> Budget Check -> Approval -> Commitment Reservation ->
Purchase Order -> Supplier -> Goods/Service Receipt

Run:
```bash
pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py runserver
```


## Phase 5 - Accounts Payable & Payment Vouchers

Added:
- Supplier invoice register
- Duplicate supplier invoice protection
- Three-way matching: Purchase Order + Goods Receipt + Invoice
- Match exception handling
- Invoice approval workflow
- Payment voucher generation
- Retention and other deductions
- Multi-stage voucher workflow: Prepared -> Submitted -> Approved -> Authorized -> Paid
- Segregation of duties between preparer, approver and authorizer
- Commitment liquidation on payment
- Automatic INV and PV references

Core flow:
PO -> Goods Receipt -> Supplier Invoice -> Three-Way Match ->
Invoice Approval -> Payment Voucher -> Authorization -> Payment ->
Commitment Liquidation


## Phase 6 - Treasury, Government Banking & Bank Reconciliation

Added:
- Government bank account register
- Treasury Single Account / operational account classification
- Recorded cash balances
- Treasury payment batches
- Cash availability checks before release
- Segregation of duties across batch preparation, approval and release
- Release-to-bank workflow
- Completion of individual bank payments
- Integration with Accounts Payable settlement
- Bank statement import
- Statement transaction lines
- Automatic matching by bank reference and amount
- Bank reconciliation register
- Cash position model
- Automatic TB / BST / REC references

Core flow:
Authorized Payment Voucher -> Treasury Batch -> Treasury Approval ->
Release to Bank -> Bank Payment -> Supplier Voucher Settlement ->
Bank Statement -> Auto Match -> Bank Reconciliation


## Phase 7 - Government Revenue Management

Added:
- Revenue categories and sources
- Payer register
- Revenue assessments and billing
- Partial/full payment tracking
- Collections by cash, bank, card, mobile money and online channels
- Official electronic receipt generation with verification code
- Revenue deposits to Government bank accounts
- Treasury cash balance update on deposit
- Revenue reconciliation against bank statements
- General Ledger posting for revenue collections
- Automatic RAS / COL / RECPT / DEP / RREC references

Core flow:
Revenue Source -> Assessment -> Collection -> Electronic Receipt ->
Deposit -> Treasury Bank Account -> General Ledger -> Bank Statement ->
Revenue Reconciliation


## Phase 8 - Government Payroll & Establishment Control

Added:
- Salary grade register
- Approved establishment posts and vacancy tracking
- Government employee master
- Employee/post/grade validation
- Allowance types and employee allowances
- Deduction types and employee deductions
- Monthly payroll runs
- Gross, deduction and net payroll calculations
- Duplicate bank account validation
- National ID integrity checks
- Establishment-post validation
- Critical payroll exception register
- Payroll submission and approval workflow
- Segregation of duties between preparer and approver
- Payroll bank payment batch generation
- Treasury cash availability check before payroll release
- Payroll payment items by employee
- General Ledger posting
- Automatic PAY / PAYB references

Core flow:
Approved Establishment -> Employee -> Payroll Calculation -> Validation ->
Approval -> Treasury Cash Check -> Payroll Payment Batch -> Bank Release ->
General Ledger Posting


## Phase 9 - Government Asset Management & Inventory

Added:
- Asset category register
- Government asset register
- Asset tagging
- Custodian and location tracking
- Acquisition cost, accumulated depreciation and net book value
- Asset transfer records
- Maintenance history
- Disposal requests
- Straight-line depreciation foundation
- Depreciation General Ledger posting service
- Government stores
- Inventory item master
- Stock balances by store
- Average-cost stock valuation
- Stock receipts, issues, transfers and adjustments
- Physical stock count snapshots and variances
- Automatic AST / ATR / AMT / ADS / STM / STC references

Core asset flow:
Acquisition -> Registration -> Assignment -> Transfer -> Maintenance ->
Depreciation -> Disposal

Core inventory flow:
Store -> Item -> Receipt -> Stock Balance -> Issue/Transfer ->
Physical Count -> Adjustment


## Phase 10 - Projects, Grants, Donor Funds & Public Investment

Added:
- Donor/development partner register
- Government project register
- Project/programme linkage
- Approved project budget and counterpart funding
- Funding agreements
- Grant and loan split
- Donor commitments
- Project disbursements
- Treasury bank account update on received disbursement
- Project milestones and physical progress
- Project expenditure register
- Project available-funds control
- Project progress reports
- Automatic PRJ / FUND / DISB / PEXP references

Core flow:
Project Approval -> Funding Agreement -> Donor Commitment ->
Disbursement -> Treasury Account -> Procurement/Expenditure ->
Milestones -> Financial & Physical Progress Reporting


## Phase 11 - Public Debt, Loans, Guarantees & Debt Service

Added:
- Creditor register
- Loan agreement register
- Loan/project linkage
- Multi-currency principal tracking
- Disbursement tracking with exchange rate and local-currency value
- Treasury balance update on received debt disbursement
- Debt service schedules
- Principal, interest and fee repayment tracking
- Treasury cash check before debt-service payment
- Debt-service General Ledger posting
- Outstanding principal calculation
- Government guarantee register
- Maturity and grace-period fields
- Automatic LOAN / DDB / DSP / GUA references

Core flow:
Creditor -> Loan Agreement -> Disbursement -> Treasury ->
Debt Service Schedule -> Principal/Interest Payment ->
General Ledger -> Outstanding Debt Reporting


## Phase 12 - Imprests, Advances, Petty Cash & Staff Claims

Added:
- Advance/imprest type register
- Staff advance requests
- Budget checks before advance submission
- Approval creates Government commitment
- Retirement due dates
- Partial and full retirement
- Cash refunds and excess claims
- Automatic overdue advance flagging
- Petty cash funds and authorized float
- Petty cash expenses, replenishments, refunds and adjustments
- Petty cash balance controls
- Staff claim register
- General Ledger service for petty cash expenses
- Automatic ADV / RET / PCT / CLM references

Core flow:
Advance Request -> Budget Check -> Approval -> Commitment ->
Payment -> Retirement -> Outstanding/Overdue Control

Petty Cash:
Authorized Float -> Expense -> Replenishment -> Balance Control


## Phase 13 - Financial Reporting, Consolidation & Executive Dashboards

Added:
- Report definition register
- Report run history
- Consolidation groups
- Trial balance
- Statement of Financial Performance
- Statement of Financial Position
- Budget execution report
- Treasury cash position
- Revenue performance summary
- Payroll summary
- Asset and inventory summary
- Project portfolio summary
- Public debt summary
- Outstanding advances summary
- Executive management dashboard
- Fiscal year and organization filters
- Seed command for standard report definitions

Core reporting flow:
Operational Modules -> General Ledger / Transaction Data ->
Consolidated Reporting Services -> Executive Dashboard / Financial Statements


## Phase 14 - Internal Audit, Risk Management & Anomaly Detection

Added:
- Enterprise risk register
- Risk scoring and residual risk
- Annual audit plans
- Audit engagements
- Audit findings
- Management responses
- Corrective action plans
- Overdue corrective-action flagging
- Configurable anomaly rules
- Anomaly/fraud alert register
- Duplicate supplier invoice scan
- Duplicate payroll bank-account scan
- Large-payment alerting
- Over-budget attempt alerts
- Repeated failed budget-control alerts
- Overdue advance alerts
- Manual journal review alerts
- Audit dashboard
- Seed command for standard anomaly rules

Run:
python manage.py seed_audit_rules

Core flow:
Risk Register -> Audit Plan -> Audit Engagement -> Finding ->
Corrective Action -> Verification

Continuous control flow:
Financial Transactions -> Anomaly Rules -> Alerts ->
Investigation -> Resolution / Audit Finding


## Phase 15 - System Administration, Security, APIs & Production Readiness

Added:
- System settings registry
- Role profiles linked to Django Groups
- Maker-checker-approver matrix
- User security profiles
- MFA-required / MFA-enrolled readiness flags
- Account lockout state and failed-login counters
- Per-user session-timeout configuration
- IP range restriction field
- Document attachments with SHA-256 checksums
- User notifications
- Integration endpoint registry
- Inbound/outbound integration logs
- API client registry with SHA-256 API-key hashing
- Health API
- Executive-summary API
- Local development backup command
- Backup audit register
- Production deployment notes
- Nginx and Gunicorn examples
- Security baseline seed command
- Media configuration
- Security middleware for locked users

Setup:
python manage.py seed_security

Development backup:
python manage.py backup_gifmis

API:
GET /system-admin/api/health/
GET /system-admin/api/v1/executive-summary/

Executive API headers:
X-Client-ID: <client_id>
X-API-Key: <generated_raw_key>

Production note:
This phase adds readiness foundations, but a national deployment still requires
formal penetration testing, independent code review, PostgreSQL production
configuration, real MFA integration, secrets management, disaster-recovery
testing, infrastructure monitoring, and Government security accreditation.


## Phase 16 - UI/UX Modernization, Role-Based Dashboards & Global Search

Added:
- Unified national GIFMIS shell
- Modern sidebar navigation grouped by business function
- Sticky top navigation and global search
- National dashboard with cross-module KPIs
- Operational shortcuts
- Role-aware landing-page service
- Global search across suppliers, requisitions, POs, invoices, vouchers,
  revenue, payers, employees, assets, inventory, projects, loans,
  advances and audit findings
- Reusable visual design tokens and responsive layout
- Notification shortcut
- Modernized base template used by existing modules
- Portal template filters
- Portal route smoke-test command

Run:
python manage.py check_portal

Main portal:
/
or
/dashboard/

Global search:
/search/

Design objective:
All existing GIFMIS modules now share a single national navigation and visual
shell instead of appearing as disconnected Django applications.


## Phase 17 - Advanced Workflow Engine, Delegations & Electronic Approvals

Added:
- Central workflow definition register
- Configurable workflow steps
- Amount-based workflow step applicability
- Role-based assignment
- My Tasks work queue
- Approval / reject / return-for-correction actions
- Electronic approval records with SHA-256 hash
- Approval history
- Due dates and SLA hours
- Delegation during leave/absence
- Escalation rules and overdue-task alerts
- Role-based notification generation
- Workflow instance history
- Starter workflow seed command

Setup:
python manage.py seed_workflows

Main workflow center:
/workflow/

Core flow:
Transaction Submitted -> Workflow Instance -> Review -> Check ->
Approval / Authorization -> Electronic Approval Record -> Completion

Delegation:
Approver -> Temporary Delegate -> Task Routing

Escalation:
Task Due Date Exceeded -> Escalation Rule -> Senior Role Notification


## Phase 18 - Official Documents, PDF Generation & Verification

Added:
- Official document template register
- Generated document register
- PDF generation from live GIFMIS transactions
- Verification codes
- QR-ready verification payloads
- SHA-256 checksums for generated PDFs
- Public verification screen
- Document voiding with reasons
- Verification event register
- Downloadable official PDFs
- Standard forms for:
  * Purchase Orders
  * Payment Vouchers
  * Revenue Receipts
  * Commitment Certificates
  * Payroll Summaries
  * Asset Registration Forms
  * Staff Advance / Imprest Forms
  * Project Financial Summaries
  * Debt Service Schedules
  * Audit Findings

Setup:
python manage.py seed_document_templates

Document center:
/official-docs/

Verification:
/official-docs/verify/

Core flow:
Approved Transaction -> Official PDF -> Verification Code / QR ->
Document Register -> Download / Print -> External Verification

Production note:
Generated documents are tamper-evident through SHA-256 checksums and verification
records, but legal digital signatures / PKI certificates are not yet implemented.


## Phase 19 - Government Budget Preparation, MTEF & Appropriation

Added:
- Annual budget cycle register
- Budget Call Circular
- 3-year / configurable MTEF framework
- Recurrent, development and wage ceilings
- Ministry/agency budget submissions
- Programme- and account-level submission lines
- Year 1 / Year 2 / Year 3 estimates
- Ceiling variance analysis
- Budget negotiations
- Recommended ceilings
- Cabinet-approved ceilings
- Appropriation Act / Bill register
- Parliamentary appropriation lines
- Supplementary budget requests
- Budget virements
- Approved Estimate Book foundation
- Audit logging for submission and negotiation
- Approval request integration
- Automatic BCC / BUDSUB / NEG / APP / SUP / VIR / EST references

Core flow:
Macrofiscal / Policy Direction -> Budget Call Circular -> MTEF Ceilings ->
Ministry Submissions -> Budget Hearings / Negotiations -> Cabinet Ceilings ->
Appropriation Bill -> Parliament -> Assent -> Approved Estimates ->
Budget Execution

Post-appropriation:
Approved Budget -> Supplementary Budget / Virement -> Revised Budget

Setup:
python manage.py seed_budget_preparation

Main module:
/budget-preparation/


## Phase 20 - Cash Forecasting, Cash Warrants & Treasury Planning

Added:
- Quarterly ministry / agency cash plans
- Monthly cash-plan breakdowns
- Recurrent, development, payroll, debt-service and other cash needs
- Cash-plan approval workflow
- Treasury monthly cash forecasts
- Opening cash, expected inflows and expected outflows
- Minimum Treasury cash buffer
- Projected liquidity gap / surplus
- Quarterly cash warrants
- Warrant request, approval and release balances
- Monthly release limits
- Budget-line allocation of monthly cash releases
- Release availability for commitments
- TSA cash-allocation decisions
- Protected payroll and debt-service allocations
- Discretionary cash calculation
- Audit logging for monthly release execution
- Automatic CPL / FCST / WAR / REL / TSA references

Core flow:
Appropriated Budget -> Quarterly Cash Plan -> Treasury Forecast ->
Cash Warrant -> Monthly Release -> Budget-Line Allocation ->
Commitment Availability -> Expenditure

Treasury liquidity flow:
Opening TSA Cash + Revenue + Grants + Borrowing ->
Less Payroll + Procurement + Debt Service + Other Outflows ->
Closing Cash -> Minimum Buffer -> Liquidity Gap / Surplus ->
Cash Allocation Decision

Setup:
python manage.py seed_cash_planning

Main module:
/cash-planning/

## Phase 21 - Tax, Customs & Non-Tax Revenue Administration

Added taxpayer registration, revenue types, declarations, assessments, penalties/interest,
arrears aging, payment allocation, Treasury bank updates, refunds, exemptions, customs
assessment, non-tax billing, forecasts, and revenue bank reconciliation.

Setup:
python manage.py seed_revenue_admin

Main module:
/revenue-admin/

## Phase 22 - Government HR, Establishment & Personnel Administration

Added:
- Grade and salary-band register
- Approved establishment posts
- Vacancy and filled-post control
- Payroll employee to HR personnel profile linkage
- Recruitment requests
- Job applications and selection statuses
- Leave types, requests and leave balances
- Promotions, transfers, secondments and salary actions
- Disciplinary case register
- Training records and costs
- Employee separations
- Establishment vacancy release on separation
- Payroll employee updates from personnel actions
- HR dashboard and seed command

Setup:
python manage.py seed_hrmis

Main module:
/hrmis/

## Phase 23 - Government Pension, Gratuity & Terminal Benefits

Added:
- Pension scheme register
- Pension membership
- Employee and employer contribution records
- Retirement case processing
- Pension and gratuity calculations
- Survivor-benefit register
- Pension deductions
- Pension payroll runs
- Pension payroll entries
- Treasury-oriented pension payment batches
- HR separation linkage
- Maker-checker approval controls
- Pension dashboard and baseline seed settings

Setup:
python manage.py seed_pensions

Main module:
/pensions/

## Phase 24 - Government Contract Management & Supplier Performance

Added:
- Contract register linked to suppliers and purchase orders
- Contract milestones and delivery tracking
- Performance / advance / retention guarantees
- Contract variations
- Time extensions
- Supplier and Government claims
- Contract disputes
- Payment certificates
- Supplier performance scoring
- Framework agreements and supplier participation
- Contract value, paid value and remaining value calculations
- Contract closure controls for open claims/disputes
- Audit trail on approvals and closure
- Baseline contract-management settings

Setup:
python manage.py seed_contracts

Main module:
/contracts/

## Phase 25 - Training Manual & Government Payment Voucher Controls

Payment vouchers now explicitly display and store:
- Ministry / organization
- User / preparer
- Approver
- Budget line charged
- Payment purpose
- Amount excluding tax/VAT
- Tax/VAT amount
- Amount including tax/VAT
- Deductions and net payment

The official generated Payment Voucher PDF has been updated with the same control fields.


## Phase 26 - Government Dashboard UI Redesign

The GIFMIS user interface has been redesigned to closely match the approved Government dashboard concept supplied by the user.

Key interface changes:
- Dark navy Government sidebar
- GIFMIS branding / Republic of The Gambia header
- Gambia flag motif
- Collapsible Administration section
- Clickable System Administration
- Government profile and notification area
- Fiscal year selector visual
- Quick Actions visual
- Four executive KPI cards
- Core module tile grid
- System alerts
- Calendar and deadlines
- Quick links
- Recent official documents
- About GIFMIS panel
- Fixed Government status footer
- Existing module pages inherit the same modern shell

The dashboard attempts to use live database totals for budget, commitments, payments,
cash, pending vouchers, expiring contracts and recent generated documents, with safe
display fallbacks for an empty development database.


## Phase 28 - Full Government HRMIS

Expanded HRMIS includes employee master, establishment, recruitment, onboarding/document foundation, attendance, leave, performance, training, personnel actions, discipline, grievances, succession and separation. HR records are tenant-scoped to the signed-in user's MDA/BE through the Phase 27 tenancy layer.

Run after backup:
python manage.py makemigrations hrmis
python manage.py migrate
python manage.py seed_hrmis


## Phase 29 — General Ledger + Accounts Payable + Accounts Receivable Integration

Phase 29 makes the General Ledger the accounting core of GIFMIS.

### General Ledger
- Visible General Ledger module in the main Government navigation
- Manual journals with maker/checker approval and posting
- Source-module journals
- Posted-journal immutability pattern using reversals
- General Ledger inquiry
- Trial Balance
- Government consolidated Trial Balance for authorized central users
- Accounting periods and close checklist
- Posting configuration / control accounts
- Accounting dimensions on journal lines
- Source module + source reference traceability

### Accounts Payable
Supplier invoice approval now creates the AP recognition journal:
    Dr Expenditure / Asset account
    Cr Accounts Payable Control

When BE 00 / Accountant General's Department executes the approved Government payment:
    Dr Accounts Payable Control
    Cr Government Bank / Cash
    Cr Withholding / Retention Payable (where deductions apply)

Also added:
- AP ageing
- Supplier statement
- GL recognition journal reference on supplier invoice
- GL settlement journal reference on payment voucher
- Existing BE 01-36 MDA isolation
- Existing four-stage voucher approval retained

### Accounts Receivable
New dedicated `receivables` app:
- Customer / debtor master
- Receivable invoices
- Tax/VAT on receivables
- Approval and automatic GL recognition
- Receipts
- Receipt allocation
- Partial settlement
- AR ageing
- Debtor statements
- Credit note and bad-debt write-off foundations

AR recognition:
    Dr Accounts Receivable Control
    Cr Revenue
    Cr Output Tax/VAT (when applicable)

AR receipt:
    Dr Government Bank / Cash
    Cr Accounts Receivable Control

### Revenue Integration
Existing Revenue Assessments now use the Accounts Receivable control account:
    Assessment: Dr AR / Cr Revenue
    Collection: Dr Bank / Cr AR

This removes the previous accounting shortcut that credited revenue again at collection.

### Posting Configuration
Run:
    python manage.py seed_gl_configuration

This creates baseline development control accounts:
- 110000 Government Bank / Cash Control
- 120000 Accounts Receivable Control
- 130000 Input Tax / VAT Recoverable
- 210000 Accounts Payable Control
- 220000 Withholding Tax Payable
- 230000 Retention Payable
- 240000 Output Tax / VAT Payable

Review/replace these codes with the approved Government Chart of Accounts before production.

### Upgrade from your current working gifmis2
BACK UP THE DATABASE FIRST.

Do not delete your existing local migration history.

Copy the Phase 29 source changes into the current project while preserving the current
`migrations/` folders already generated on your PC. Then run:

    python manage.py check
    python manage.py makemigrations ledger payables revenue receivables
    python manage.py migrate
    python manage.py seed_gl_configuration
    python manage.py seed_security
    python manage.py runserver

Recommended test:
1. Create/open fiscal year and accounting period.
2. Configure GL control accounts.
3. Create supplier invoice.
4. Approve invoice and confirm AP recognition journal.
5. Complete MDA Approver 1, MDA Approver 2, AGD Approver 1, AGD Approver 2.
6. Execute payment and confirm AP settlement journal.
7. Create AR invoice and approve it.
8. Record/allocate AR receipt.
9. Review General Ledger and Trial Balance.
10. Confirm debits equal credits.


## Phase 31 — Government Chart of Accounts & Accounting Classification Framework
See `PHASE31_CHANGE_REPORT.md` and `PHASE31_UPGRADE_GUIDE.md`.


## Phase 32 — Treasury Single Account, Banking & Reconciliation
See `PHASE32_CHANGE_REPORT.md` and `PHASE32_UPGRADE_GUIDE.md`.
