# GIFMIS Phase 31 Change Report

## Delivered

### Government Chart of Accounts
- CoA version management
- hierarchical natural accounts
- normal balance metadata
- GFS mapping field
- IPSAS/financial-statement mapping field
- cash-flow classification
- control-account designation
- manual-posting restrictions
- account-specific dimension requirements

### Government classification dimensions
- Fund
- Programme
- Subprogramme
- Project
- Activity
- Function
- Economic classification
- Funding source
- Geographic location
- Cost centre
- Counterparty

Dimensions can be Government-wide or MDA-specific and can be hierarchical.

### Coding block controls
- reusable GovernmentCodingBlock
- transaction CodingBlockTemplate
- validation/exclusion rules
- cross-tenant dimension validation
- mandatory classification validation

### General Ledger
Journal lines now support the expanded coding structure and validate the selected
classifications before posting. Reversal journals preserve all coding dimensions.

### Budget
Budget lines now include Function, Economic Classification, Location and Cost Centre
in addition to existing fund/project/funding-source fields.

### Reporting
Added dimensional ledger analysis by:
- Fund
- Programme
- Project
- Function
- Economic Classification
- Funding Source
- Location
- Cost Centre
- Counterparty

### Administration
Added:
- CoA dashboard
- account maintenance
- classification maintenance
- CoA versions
- classification crosswalks
- coding templates
- Government coding blocks
- Django admin support

### Automated validation
Added tests for:
- mandatory coding dimensions
- valid coding combinations
- cross-MDA classification isolation
- generated Government coding strings

## Remaining next-stage work
- Load the formally approved national CoA instead of starter codes.
- Complete legacy account mapping/data migration.
- Integrate the coding block into every sub-ledger transaction model.
- Build statutory financial-statement mapping engine.
- Add consolidation/elimination classifications.
- Add budget classification crosswalk and fiscal-statistics outputs.
