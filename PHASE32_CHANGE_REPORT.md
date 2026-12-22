# GIFMIS Phase 32 Change Report

## Treasury Single Account
GovernmentBankAccount now supports:
- TSA membership
- primary TSA designation
- TSA parent/member relationships
- MDA/central ownership
- GL account mapping
- bank/clearing identifiers
- payment/receipt permissions
- minimum operating balance
- last reconciliation date

## Government Payment Management
Added:
- PaymentSchedule
- payment priority
- schedule approval
- schedule-to-batch service
- Treasury batch controls
- payment release
- bank confirmation
- actual Treasury bank GL settlement

## Cash Management
Added:
- TreasuryCashForecast
- detailed cash forecast lines
- minimum cash buffer
- projected closing cash
- projected surplus/deficit
- DailyTreasuryPosition

## Treasury Transfers
Added:
- maker/checker/executor workflow
- source and destination bank controls
- cash availability check
- automatic balanced GL journal
- bank balance update

## Bank Statements
Added:
- CSV import
- duplicate-file SHA-256 detection
- transaction validation
- manual statement support
- debit matching to Government payments
- credit matching to Accounts Receivable receipts
- credit matching to Revenue collections

## Bank Reconciliation
Added:
- automated reconciliation preparation
- outstanding payment calculation
- unmatched transaction exception generation
- independent review
- independent final approval
- zero-difference requirement
- no-unmatched-lines requirement
- bank-account reconciliation date update

## Security
Treasury central processing functions are restricted to BE 00 / Accountant General's
Department. Existing MDA users may retain limited own-BE bank-account visibility but
cannot execute central Treasury operations.

## Automated tests
Added initial Treasury tests for:
- TSA hierarchy validation
- Treasury transfer cash movement
- Treasury transfer balanced GL posting
- reconciliation rejection when unmatched transactions remain
