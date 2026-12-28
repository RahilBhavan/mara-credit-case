# Private diligence supplement • MARA-CR-001 v1.2.0

Run from this directory with Python 3.11 or newer. Keep the completed input outside the repository and website. Never include account details, customer records or confidential quotes in a published build. Use local evidence IDs. The example file has no evidence.

```sh
python check.py blank > /path/to/private/input.json
python check.py screen /path/to/private/input.json 2026-12-28T12:00:00Z
python check.py verify /path/to/site /path/to/browser-receipt.json
python test_check.py
```

Replace the example timestamp with the decision time, including its UTC offset. Exit 2 means hold, including the expected publication hold for this edition. Invalid files or a digest mismatch raise an error. The screen is only a consistency check. Even complete data leave drawable cash at zero. The site verifier checks local consistency with a previously trusted receipt. It cannot attest the author's identity or authorize release.

## Records to collect

- **Repayment** • Get the legal entity's reconciled unrestricted cash immediately before a $3M day-one draw. Enter nonnegative USD amounts to cents and explicit zeroes. Map weeks 1–13 and the remaining nine monthly periods to a continuous schedule through the 12-month bullet. Month 4 starts immediately after week 13. Use receipts excluding the initial draw, operating uses including deployment of proceeds, existing scheduled debt service and separate new-line interest and fees. The checker deducts the $3M bullet once. The sizing model's $50,000 stress accrual is not a contractual price. Include actual charges once. A period-end low can miss an intraperiod deficit. Require daily detail around concentrated payments.
- **Execution** • Get a timestamped firm full-lot bid on Base with quote ID, expiry, latest bank credit and net USD after all costs. Reconcile fees independently. Enter the case keys SIM-USDC-BASE-01 and SIM-CUSTODY-01 only after a reviewer maps the source evidence to the assumed account and lot. Quote net proceeds must cover $3,812,500 within 24 hours. Partial bids require separate depth analysis. The checker never requests a trade.
- **Settlement** • Reconcile an existing full-size comparable route test to bank credit and its timestamps. Do not initiate a transfer. Keep this historical evidence separate from the prospective bid. Confirm custody, priority, legal control and current route availability independently. There is no assumed maximum age for a historical test. The reviewer must establish relevance.
- **Overlap** • For each sector and custodian supply existing exposure, total funded portfolio and the approved fractional limit. Both balances precede the draw. Count the entire additional $3M in each affected group. Review correlated exposures, group definitions and policy authority separately.
- **Economics** • Compare total financing cost with documented benefits of retaining the tokens, the costs of selling and an unsecured quote. No assumed return offsets borrowing cost. A positive balance alone cannot establish an economic reason to borrow.

## Independent checks

- On Windows with Microsoft Excel and pywin32, run `python check_excel.py credit-model.xlsx`. It requires the reviewed file hash, opens a separate read-only instance with macros and events disabled, recalculates four decision outputs and five edits, then closes without saving. Record version and output. Execution pending.
- With openpyxl and LibreOffice, run `python check_calc.py credit-model.xlsx` from a writable scratch folder. The script creates temporary copies under its parent. It strips cached results and checks 319 formulas and five variations.
- With Playwright and its three browsers installed, run `python check_access.py site/index.html` with assertions enabled. Optional environment variables CHROMIUM_BIN, FIREFOX_BIN and WEBKIT_BIN select binaries. Separately use a physical keyboard and VoiceOver or NVDA. Listen for the decision, skip link, scenario labels, changing cash amounts and expanded conditions. Check PDF reading order, links and chart labels.
- Follow the accompanying reader test and original reviewer scorecard. Store consent, role, dated calculations, observations and disagreements privately. No script supplies human evidence.
