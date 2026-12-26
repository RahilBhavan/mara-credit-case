# Changelog

## Unreleased

- Issuer facts now come from the Form 10-Q for September 30, 2026. The README lists which conclusions changed.
- The committee packet no longer prints "negative" before a positive after-put liquidity figure.
- The workbook's period dates, source row and three saved results now match the September 30 filing, and the workbook audit checks them.
- The memos now cover the Long Ridge acquisition, which closed on November 27, 2026 (new source SRC-006).
- The memos now say that MARA repaid its bitcoin-collateralized loans from bitcoin sales, as Note 18 of the filing states.
- The fact ledger grew from 13 to 29 filing facts. PDF footers show the information date.
- `outputs/demo.mp4` has not been re-recorded and still shows June 30 figures.

## v1.1.0 (2026-09-23)

- Case version is now 1.1.0. The collateral cap is sized on pro forma exposure: stressed proceeds divided by 1.25x coverage, less the $50,000 accrued amount ($3,046,480 in the base case). The base recommendation stays at $3.0 million; the 30% collateral decline now rounds to $2.1 million.
- Renamed the repository to `mara-credit-case` and updated the badge, live-site, and README links.
- Added link previews to the decision view: a page title, description, Open Graph and Twitter tags, a canonical URL, and a favicon.
- Added a social card (`docs/social-card.png`) and a README screenshot (`docs/screenshot.png`).
- PDF and workbook rebuilds are now byte-identical, so a second `scripts/build_package.py` run leaves the tree clean.
- Added a weekly link check and Dependabot updates for GitHub Actions.

