# Synthetic MARA credit study • 28 December 2026

Unzip, then run with Python 3.11.16. No price feed, API, or private records are required.

```sh
export PYTHONPATH=src
python -m credit_risk --case-dir data/case --scenario base --json-out base.json
cmp base.json artifacts/decision-record.json
python -m credit_risk --case-dir data/case --all-scenarios --json-out cases.json
cmp cases.json artifacts/scenario-results.json
python -m unittest discover -s tests -p test_engine.py
```

Case 1.2.0 is a simulation. Read facility, collateral, policy, conditions, scenarios and portfolio in data/case. The eligible lot estimates sizing only. All nine verifications remain outstanding. In a synthetic clearance test each required ID must be present once, blocking, verified and have an expires_on ISO date later than the pinned evaluation date (28 December 2026). All rows also require document IDs and verifiers. CP rows must match the lot and account. CP-04 requires a same-day quote date and reference in collateral.json. These metadata checks cannot authenticate a document, prove a legal right or replace a live timestamp policy. Missing files stop the run. Stale price or failed route gives a decline. No customer or lending relationship is evidenced.

Summary D11 is principal capacity after accrual. D14 is conditional, D24 is drawable and D25 measures coverage headroom. Conditions G and L require Verified and an Excel date after D12. Columns N through S capture evidence IDs, verifier, lot, account and quote date/reference. The synthetic clearance tests use temporary data only. Scenarios row 12 models the joint stress with a $2M borrower cap and a $1M concentration cap. Full-request losses use $5.05M exposure. The $3.05M comparison assumes the original limit was drawn before stress.

Filing ledger rows FIN-001 and FIN-022 through FIN-024 separate September balances from subsequent transactions. Source URLs and frozen file hashes are in source-register.csv. Source snapshots and the historical package are available separately at https://github.com/RahilBhavan/mara-credit-case/tree/5ec9b35357cd6df20e7913dba58276db62848991. That revision predates the funding checks here. Original filing links were checked in the prior readiness review. No fresh filing search or link refresh in this revision.
