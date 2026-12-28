# Illustrative credit memorandum: MARA Holdings, Inc.

**Status:** Draft for self-review; not externally reviewed  
**Case version:** MARA-CR-001  
**Quarter ended** September 30, 2026. Subsequent event from the November 30 Form 8-K.

**Decision:** Conditionally approve a maximum **$3.0 million** commitment, subject to the pre-funding conditions below; otherwise decline.

> This is a hypothetical exercise using public issuer information. MARA is not represented as a Coinbase customer. The facility, collateral, Base location, covenants, portfolio, policy limits, and internal rating are fictional. Nine conditions block funding. The modeled drawable amount is $0.

## Request and recommendation

The fictional request is a $5.0 million, 12-month revolving working-capital facility with a bullet maturity (ASM-C001). I would not approve it as proposed. I would permit a rounded $3.0 million commitment only after the lender obtains satisfactory evidence of collateral ownership, first priority, and legal control and validates the repayment route (ASM-C002, ASM-C007).

The $3.0 million limit is below the illustrative collateral cap of $3.046 million and is the lowest of the four assumed caps. It is not supported by MARA's reported bitcoin holdings. The collateral schedule instead assumes 4.0 million USDC on Base in a lender-controlled structure that has not been evidenced (ASM-C002).

| Cap | Illustrative amount | Basis |
|---|---:|---|
| Obligor | $7.5m | Fictional policy judgment; no calibrated probability of default (ASM-C004) |
| Collateral | $3.046m | Fictional waterfall shown below (ASM-C002, ASM-C003) |
| Single-name | $6.0m | Fictional policy limit (ASM-C005) |
| Concentration | $4.0m | Fictional USDC exposure limit (ASM-C006) |
| **Recommended commitment** | **$3.0m** | Rounded below the binding collateral cap |

## Credit view

MARA reported $946.5 million of cash and cash equivalents at September 30, 2026, but approximately 11% was held by majority-owned Exaion and designated for its operations over the following year (SRC-001). MARA also reported 34,012 bitcoin with a $2.8 billion fair value: 1,408 loaned, 17,852 pledged, and 14,752 described as unrestricted (SRC-001). None is assumed to secure this facility.

Liquidity must be read beside leverage and cash use. MARA reported $3.0 billion of debt at September 30, 2026, including $750.0 million of bitcoin-collateralized loans maturing in August 2028, $48.1 million of December 2026 notes, and $291.6 million classified current because holders can require repurchase in June 2027; no borrowings remained outstanding under its 2026 line of credit (SRC-001). One lender was Coinbase Credit, Inc., with $450.0 million; this hypothetical facility has no connection to that loan. After quarter end MARA repaid all $750.0 million (SRC-001). The 2025 Form 10-K reported $802.7 million of net cash used in operating activities and $3.6 billion of year-end debt (SRC-002). These facts support capacity at the requested scale but also argue against treating headline liquidity as an uncomplicated repayment source.

A static public-data bridge shows the September 30 position. Reported cash less the approximate Exaion designation, the line of credit (none outstanding), and the $48.1 million December 2026 notes leaves **$794.29 million**. Deducting the $291.6 million holder-put sensitivity leaves **$502.69 million**. The bridge leaves out events after quarter end, when MARA sold 13,597 bitcoin for about $1.1 billion and used $750.0 million of the proceeds to repay its bitcoin-collateralized loans. This is not a liquidity forecast: it excludes inflows, operating needs, capex, taxes, other restrictions, and unlisted obligations, and it does not assert that holders will exercise the put.

The **primary repayment source is not yet established**. For this draft, it is assumed to be unrestricted operating liquidity and working-capital cash generation, not collateral liquidation (ASM-C001). That assumption requires a current cash forecast, facility purpose, legal-entity cash map, and debt-service schedule before funding. The illustrative internal grade is **3 / Watchful**, produced by five declared factors with a weighted score of **3.10**: ample reported asset liquidity relative to the request, offset by material leverage, historical operating cash use, bitcoin price exposure, and incomplete private diligence (ASM-C004). It is an ordinal judgment, not a calibrated probability of default or Coinbase rating.

## What changed from the June 30 information

The after-put screen moved from a $194.79 million shortfall to a $502.69 million surplus, mainly because MARA took $600.0 million of new bitcoin-collateralized loans in August 2026. Operations used $642.7 million in the nine months to September 30, so they were not the source (SRC-001). Reported debt rose from $2.4 billion to $3.0 billion.

The surplus does not settle the liquidity question. On November 27, 2026 MARA completed its purchase of Long Ridge for about $1.5 billion, paid with cash, bitcoin sales and debt. New and rolled notes totaled $785 million (calculated). The rolled CanAm facility had $115.2 million outstanding at September 30 (SRC-006). The filing does not quantify the cash contribution. MARA also authorized up to $500.0 million of share repurchases (SRC-001). The closing filing gives no updated cash or bitcoin balance.

The $3.0 million limit, the binding collateral cap and the 3 / Watchful grade are unchanged because they rest on assumed inputs. The model retains the quarter-end scores as an illustrative judgment. In a sensitivity test, one point worse on either liquidity or leverage leaves the grade unchanged, and one point worse on both moves it to 4 / Weak (ASM-C004).

## Illustrative collateral waterfall

The schedule assumes 4.0 million USDC on Base at $1.00, a 2% price/convertibility stress, 50 basis points of execution cost on stressed gross value, $9,800 of delay cost, $20,000 of fixed cost, and 1.25x required coverage (ASM-C002, ASM-C003).

| Step | Calculation | Amount |
|---|---|---:|
| Quoted value | 4,000,000 × $1.00 | $4,000,000 |
| Stressed gross value | $4,000,000 × 98% | $3,920,000 |
| Execution cost | $3,920,000 × 0.50% | ($19,600) |
| Delay cost | Assumed | ($9,800) |
| Fixed cost | Assumed | ($20,000) |
| Available proceeds | Stressed value less costs | $3,870,600 |
| **Collateral cap** | $3,870,600 ÷ 1.25 − $50,000 accrued | **$3,046,480** |

The waterfall applies only if ownership, lien priority, legal control, custody, and the route to the repayment rail are evidenced. A Base transaction state does not prove any of those facts. If a canonical Base-to-Ethereum withdrawal is required, the route may face a roughly one-week challenge window; that delay should not be imposed on a Base-to-Base transfer (SRC-005). Unknown enforceability means zero collateral credit, not a larger haircut.

## Conditions precedent

1. Obtain satisfactory evidence of beneficial ownership, no prior lien, first-priority security, and enforceable lender control over the fictional collateral lot.
2. Test a read-only route from custody through liquidation and settlement to the contractual repayment rail; do not require a wallet transaction for this project.
3. Receive a 13-week cash forecast, use-of-proceeds schedule, legal-entity cash map, and complete debt-service schedule supporting primary repayment.
4. Cap commitment at $3.0 million, require collateral coverage of at least 1.25x under the stated waterfall, and prohibit substitution without a new case version.
5. Confirm the fictional single-name and USDC exposure limits before funding; any hard-limit breach reduces the commitment.

## Principal risks and monitoring

The post-close design contains eight owned rules with stated thresholds, frequency, breach actions, and escalation. It is not active monitoring or evidence of compliance. At the current base projection, collateral coverage at the recommended limit is **1.269x** and concentration headroom is **$1.0 million**. Ownership, priority, and control remain blocked before funding. Five borrower-reporting and route-test measures remain unmeasured.

- **Repayment risk:** require at least $25 million of borrowing-entity unrestricted cash, no adverse operating-cash variance greater than 20% to the approved forecast, and monthly reporting within 15 business days. A breach freezes new availability or refreshes the rating and repayment analysis.
- **Collateral-access risk:** maintain at least 1.25x coverage, continuous verified ownership/priority/control, and a monthly Base-to-cash route test completed within four hours. Failure blocks draws or assigns zero collateral credit.
- **Wrong-way and concentration risk:** require nonnegative USDC concentration headroom before each draw and lender consent for any additional secured debt or lien. A breach rejects the draw and triggers portfolio, credit, and legal review.

## Sale alternative and timing

Under the same fictional price, fees and delay, selling 3,104,920 whole USDC raises $3 million and leaves 895,080 USDC unencumbered. Obtain a competing unsecured quote and quantify the value of keeping the tokens before incurring interest and restrictions. The $50,000 allowance does not establish a borrowing rate. The forecast, pricing, cutoff and executable depth remain unknown.

At a 2% discount the minimum whole-token pledge is 3,940,267 USDC. A 24-hour delay beyond the two-hour route yields $3,753,000 at hour 26. The conditional limit falls to $2.9 million and no recovery arrives by the assumed hour-24 deadline. A separate par-price sensitivity supports $3 million.

## Reversal evidence

Require a refreshed cash forecast and debt schedule supporting repayment before any increase. A larger pledge alone cannot overcome the $4 million USDC concentration ceiling. Decline if ownership, priority, control, or repayment-route evidence cannot be obtained; if the cash forecast does not support debt service; or if correlated stress makes the $3.0 million limit inconsistent with the fictional portfolio limits.

## Sources

See [source-register.csv](source-register.csv). Rebuild instructions and limitations are in [reproducibility.md](reproducibility.md). The strongest case against this recommendation is in [opposing-memo.md](opposing-memo.md).
