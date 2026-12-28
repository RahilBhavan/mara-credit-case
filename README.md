# MARA credit case: sizing a hypothetical $5.0M secured revolver from public filings

[![CI](https://github.com/RahilBhavan/mara-credit-case/actions/workflows/ci.yml/badge.svg)](https://github.com/RahilBhavan/mara-credit-case/actions/workflows/ci.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Live:** <a href="https://credit.rahilbhavan.com">credit.rahilbhavan.com</a> · <a href="https://mara.rahilbhavan.com/">interactive case</a>

[![Four ceilings over one hypothetical credit line. The collateral ceiling, $3.05 million, is the lowest, so the conditional limit is $3.0 million. $0 can be drawn now because nine conditions are open.](docs/hero.png)](https://credit.rahilbhavan.com)

This is a hypothetical credit committee case. It sizes a $5.0 million, 12-month secured revolver to MARA Holdings and sets a conditional $3.0 million limit, with $0 drawable while nine funding conditions are open. The borrower facts come from MARA's public filings; the facility, the collateral and the policy caps are fictional. A tested Python engine runs 11 stress scenarios and feeds a 16-sheet Excel model, the committee memos and the site.

| Read it in | Open |
|---|---|
| 30 seconds | [Research note with the interactive figure](https://credit.rahilbhavan.com) |
| 3 minutes | [One-page memo (PDF)](https://www.rahilbhavan.com/research/credit/memo.pdf) |
| 30 minutes | [Full case](https://mara.rahilbhavan.com/), [decision record](artifacts/decision-record.json) and [scenario results](artifacts/scenario-results.csv) |

## Results

**Cash available to draw today in the case is $0.** The [conditions register](artifacts/condition-register.csv) shows what blocks funding. Even if those conditions clear, the proposed limit has only **$58,100 of stressed proceeds above the coverage requirement** ($3,870,600 less 1.25 × $3,050,000). Holding other inputs fixed, another $58,101 of costs would push the rounded limit down to $2.9 million. [Decision inputs](artifacts/decision-record.json)

The case approves a conditional **$3.0 million** limit against the **$5.0 million** request (source: `artifacts/decision-record.json`). Funding stays blocked until nine pre-funding conditions clear. These include verified ownership, a first-priority lien, enforceable control of the collateral and a tested route from the collateral to repayment cash. If any of these stays unknown, the answer is decline.

The limit is the lowest of four caps, rounded down to the nearest $100,000:

| Cap | Amount | Basis |
|---|---:|---|
| Obligor | $7.50M | Illustrative standalone capacity for the borrower |
| **Collateral** | **$3.05M (binding)** | $3,870,600 stressed proceeds ÷ 1.25x coverage, less $50,000 accrued = $3,046,480 |
| Single-name | $6.00M | Illustrative policy limit for one name |
| Concentration | $4.00M | 40% USDC share of the expanded synthetic portfolio |

- At the $3.0 million limit, pro forma exposure is $3.05 million and coverage is 1.27x.
- A fully drawn $5.0 million request would leave a $1,179,400 recovery shortfall.
- The illustrative obligor rating is `3 / Watchful`. It is an ordinal judgment, not a probability of default.
- The collateral is one simulated lot of 4,000,000 USDC on Base (`data/case/collateral.json`). Three of the 11 scenarios apply a 30% or 50% price shock, one of them across the correlated portfolio. The others are the base case, a stale price, zero collateral, two route delays, a route failure, missing ownership evidence and borrower cash stress (`data/case/scenarios.json`, results in `artifacts/scenario-results.csv`).

The borrower facts come from MARA's Form 10-Q for the period ended 30 September 2026 (filed 9 November 2026) (`artifacts/issuer-fact-ledger.csv`, `artifacts/liquidity-analysis.csv`):

- $946.5 million of cash and cash equivalents. About 11% sits in a majority-owned subsidiary and is designated for its operations.
- 34,012 bitcoin with a $2.8 billion fair value. 1,408 were loaned and 17,852 pledged, which leaves 14,752 unrestricted. After quarter end MARA sold 13,597 bitcoin and repaid its $750.0 million of bitcoin-collateralized loans, and 17,477 pledged bitcoin were returned.
- $3.0 billion of debt. This includes $750.0 million of bitcoin-collateralized loans due August 2028 (repaid after quarter end), $48.1 million of December 2026 notes and $291.6 million of notes that holders can put in June 2027. No borrowings remained under the 2026 line of credit.
- A static liquidity screen leaves $794.3 million after designated cash and near-term debt. If holders exercise the June 2027 put, the screen falls to $502.7 million. It leaves out the bitcoin sales and loan repayment after quarter end, described below.

The case does not treat MARA's reported bitcoin as collateral for this facility.

### What changes at hour 14?

Version 1.2.0 holds the synthetic 2% discount constant during delay shocks. The two-hour base route plus eleven extra hours supports $3M. Add one further hour and the conditional limit falls to $2.9M. At 26 hours the eventual proceeds are $3,753,000 but no bank cash arrives by the assumed 24-hour deadline. Use `research-dist/underwriting.json` for the separately labeled at-par and 75% depth cases. No measured bid depth or liquidation time is available.

The engine tests a single simulated lot. The 40% concentration rule covers USDC exposure only. Repayment capacity stays unknown. The assumed $7.5M borrower cap is independent of issuer cash. Obtain the 13-week low, entity transfer restrictions, maturity funding and evidence that borrowing beats a sale before relying on it.

### What the September 30 filing changed

June 30 figures come from the previous 10-Q (`02-research/snapshots/2026-09-20/`). September 30 figures are in `artifacts/issuer-fact-ledger.csv`.

| Conclusion | June 30 | September 30 | Changed? |
|---|---:|---:|---|
| Liquidity screen before the June 2027 put | $96.81M | $794.29M | Yes |
| Liquidity screen after the put | -$194.79M | $502.69M | Yes: a shortfall became a surplus |
| Reported debt | $2.4B | $3.0B | Yes: higher |
| Unrestricted bitcoin | 26,307 | 14,752 | Yes: lower |
| Binding cap | Collateral, $3.05M | Collateral, $3.05M | No |
| Recommendation | $3.0M, conditional | $3.0M, conditional | No |
| Illustrative rating | 3 / Watchful | 3 / Watchful | No |

- **The near-term shortfall is gone on this screen, mainly because MARA borrowed.** It took $600.0 million of new bitcoin-collateralized loans in August 2026. Operations were not the source: they used $642.7 million in the nine months to September 30.
- **The screen leaves out a large purchase that has since closed.** On November 27, 2026 MARA bought Long Ridge for about $1.5 billion, paid with cash, bitcoin sales and debt. The [closing 8-K](https://www.sec.gov/Archives/edgar/data/1507605/000095014226003169/eh260859260_8k.htm) reports $185 million of new notes and $600 million of existing notes. The rolled CanAm facility had $115.2 million outstanding at September 30. The filing does not quantify the cash contribution. On November 9, MARA also authorized up to $500.0 million of share repurchases.
- **The position moved again after quarter end.** By November 9, MARA had sold 13,597 bitcoin for about $1.1 billion and used $750.0 million of that to repay its bitcoin-collateralized loans. The lenders returned the pledged bitcoin. Debt principal of $3,047.2 million less that repayment is $2,297.2 million (calculated). This calculation excludes Long Ridge and other subsequent changes.
- **The limit could not move.** The caps and rating scores are assumed inputs, and none is calculated from MARA's balance sheet. The scores were rechecked on December 26, 2026 and kept, which is a model's judgment. One point worse on liquidity or on leverage gives 3.35, still 3 / Watchful. One point worse on both gives 3.60, which is 4 / Weak.
- **Still unknown:** MARA's cash and bitcoin after the purchase, and whether the $48.1 million of notes due December 1, 2026 were repaid. The filings reviewed through the November 30 closing report do not confirm either. The SEC submissions list checked December 26 showed no later 10-Q or 8-K.

### Outputs

The package outputs are in `outputs/`:

- [Credit memo (PDF)](outputs/credit-memo.pdf): the two-page committee recommendation.
- [Opposing memo (PDF)](outputs/opposing-memo.pdf): the strongest case against the recommendation.
- [Committee packet (PDF)](outputs/committee-packet.pdf): the decision, thresholds, conditions, controls and model risks.
- [Credit model workbook (XLSX)](outputs/credit-model.xlsx): 16 sheets of live formulas, with inputs and key results audited against the engine and the filing facts.
- [Decision view (HTML)](https://mara.rahilbhavan.com/): the 11 scenarios, a collateral what-if lab, the decision surface and the condition register.
- [Review package (ZIP)](outputs/review-package.zip): every output, a start-here guide and a SHA-256 manifest.

## How it works

- **Engine** (`src/credit_risk/engine.py`): standard-library Python with `Decimal` arithmetic. It reads the case inputs in `data/case/`, runs the collateral waterfall and the four caps for each scenario, and writes `artifacts/decision-record.json` and `artifacts/scenario-results.*`.
- **Evidence**: six public sources are frozen with SHA-256 hashes under `02-research/snapshots/`. `scripts/extract_filing_facts.py` pulls the issuer facts from the filing XBRL and reconciles them to the memo values.
- **Builders**: the scripts in `scripts/` and `work/` generate the registers, PDFs, decision view and review bundle from the engine output.
- **Tests** (`tests/`): 79 unit tests. They include monotonicity checks (more stress never raises the limit) and hard-blocker checks.
- **Validator** (`scripts/validate_package.py`): 49 checks that reconcile the engine, workbook, memos, hashes and outputs. Each check reports PASS, FAIL or SKIP.

## Run it

You need Python 3.11 or later (the pinned Pillow 13 requires it). CI uses Python 3.11.

```bash
pip install -r requirements.txt
PYTHONPATH=src python3 -m unittest discover -s tests
python3 scripts/validate_package.py
python3 scripts/build_package.py
```

On 28 Dec 2026 with Python 3.11, all 79 tests passed and the validator reported 49 PASS, 0 FAIL, 0 SKIP. `scripts/build_package.py` rewrites every artifact in dependency order, then runs the tests and the validator. That run also finished without errors.

The workbook is a checked-in template. `scripts/sync_model.py` updates the decision formulas in place and the audit checks the resulting cells against the case. Preserve the template when rebuilding. The validator and `scripts/audit_workbook.py` check its formulas and values. The decision-view audit needs Node.js. On macOS with `ffmpeg`, add `--with-demo` to rebuild the narrated video. No step needs credentials or paid data.

To evaluate one scenario from the command line:

```bash
PYTHONPATH=src python3 -m credit_risk --case-dir data/case --scenario collateral_down_30
```

### Rebuild the research page and memo

The independent one-page research memo and site use the same engine data. From the repository root, install the pinned requirements plus Playwright 1.66.1, then run `python scripts/build_research.py` using Chromium 158.0.8127.88 on PATH or set CHROMIUM to its executable. Open `research-dist/index.html`. The reviewed snapshot in `published/` serves both Vercel and GitHub Pages. [One-page memo](published/mara-credit-case.pdf) · [Workbook](published/credit-model.xlsx) · [Technical view](https://mara.rahilbhavan.com/decision-view.html). Use a clean output directory.

[Workbook and engine notes](research/REPRODUCE.md) explain the expiry checks and the synthetic joint case. For an optional second calculation engine, install aspose-cells-python 26.12.0 in an isolated environment and run `DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=1 python scripts/recalculate_model.py`. This test checks cached values in memory and never writes a replacement workbook. It does not substitute for human review.

Run `python scripts/build_package.py` before exporting the brief. Use an empty RESEARCH_OUTPUT directory for each candidate. The browser check takes an evidence directory and the site path. Use the pinned CI dependencies and commands in .github/workflows/ci.yml. After checking the new export, replace the published snapshot with its contents and verify its checksums. Keep completed [diligence inputs](diligence/README.md) outside the repository. The public case remains hypothetical with independent review outstanding.

## Repository layout

- `01-brief/` to `06-execution/`: the project records, in order: brief, research and frozen sources, design, deliverable specifications, validation and the original build plan.
- `artifacts/`: generated registers, analyses, audits and reports.
- `data/case/`: case inputs for the facility, collateral, policy, scenarios and issuer facts.
- `docs/`: the README figure, an earlier screenshot and the social card.
- `diligence/`: the scripts and guide for checking diligence inputs.
- `outputs/`: the memos, workbook, decision view, demo video and review package. The demo video still shows June 30 figures.
- `published/`: the checksummed site snapshot that Vercel and GitHub Pages serve.
- `research/`: the research page source and reproduction notes.
- `scripts/`: the artifact builders, the filing-fact extractor, the audits and the validator.
- `src/credit_risk/`: the decision engine and its command-line entry point.
- `tests/`: the unit tests.
- `work/`: the PDF, decision-view and demo builders.

## Documentation

- [Decision brief](01-brief/decision-brief.md) and [design options](03-design/options.md): the decision the case answers and the three designs compared.
- [Architecture](03-design/architecture.md) and [data model](03-design/data-model.md): the components and the calculation contract.
- [Data feasibility](02-research/data-feasibility.md) and [source register](02-research/source-register.csv): what public evidence exists and how it is frozen.
- [Validation plan](05-validation/validation-plan.md), [executed checks](05-validation/executed-checks.md) and [adversarial review](05-validation/adversarial-review.md): what is checked, how, and the scope cuts.
- [Validation report](artifacts/validation-report.md): the latest result of every validator check.
- [Reproducibility guide](artifacts/reproducibility.md) and [artifact manifest](artifacts/manifest.md): how to rebuild each artifact and its status.
- [Domain context](CONTEXT.md): the credit-decision terms the project uses.

## Sources

The source register is `02-research/source-register.csv`. Four sources were retrieved on 20 Sep 2026 and frozen as HTML snapshots under `02-research/snapshots/2026-09-20/`; the MARA 10-Q was refreshed to the 30 Sep 2026 filing and frozen on 15 Nov 2026 under `02-research/snapshots/2026-11-15/`. The November 30 closing 8-K is under `02-research/snapshots/2026-12-26/`. The validator checks all six hashes.

- MARA Holdings Form 10-Q for the period ended 30 September 2026 (SEC EDGAR).
- MARA Holdings Form 8-K on the Long Ridge closing, filed 30 November 2026 (SEC EDGAR).
- MARA Holdings Form 10-K for the year ended 31 December 2025 (SEC EDGAR).
- Coinbase Exchange API documentation for product candles and the product book.
- Base protocol documentation on derivation and finality.

The repository license covers this project's code and writing. It does not cover the SEC filings or the third-party documentation.

## Scope and limits

- This is an independent, hypothetical case. It is not affiliated with or endorsed by MARA Holdings or Coinbase, and it does not claim that MARA is a Coinbase customer. The 10-Q does report a real loan: Coinbase Credit, Inc. made MARA a $450.0 million term loan in August 2026 ($300.0 million new, $150.0 million refinanced), repaid after quarter end. This case has no connection to that loan.
- It is not a lending recommendation. The facility, collateral, Base route, covenants, policy limits, rating and portfolio are fictional.
- No private borrower data, facility documents, lien search, legal opinion or wallet evidence was reviewed.
- The caps and costs are illustrative, not calibrated credit policy.
- No independent reviewer has reproduced the numbers yet. `artifacts/external-review-kit.md` describes those checks.
- The validator does not recalculate the workbook in Excel or prove legal enforceability.

## License

MIT. See [LICENSE](LICENSE).

---

Part of [Rahil Bhavan's projects](https://github.com/RahilBhavan).
