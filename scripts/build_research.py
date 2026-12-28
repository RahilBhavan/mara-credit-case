"""Build the standalone research site from the checked case. Run from repo root."""

import os
import hashlib
import sys
import subprocess
import tempfile
import csv
import json
import shutil
import zipfile
from html import escape
from pathlib import Path

from playwright.sync_api import sync_playwright
from pypdf import PdfReader

sys.path.insert(0, "src")
from credit_risk.underwriting import compare
from credit_risk.engine import evaluate_all

site = Path(os.getenv("RESEARCH_OUTPUT", "research-dist"))
if site.exists() and any(site.iterdir()):
    raise SystemExit("Use an empty RESEARCH_OUTPUT to prevent stale files")


def require(ok, message):
    if not ok:
        raise ValueError(message)


source = Path("research")
artifacts = Path("artifacts")
with tempfile.TemporaryDirectory() as tmp:
    receipt = Path(tmp) / "result.json"
    subprocess.run(
        [sys.executable, "scripts/validate_package.py", "--receipt", str(receipt)],
        check=True,
    )
    validation = json.loads(receipt.read_text())
    require(
        validation["status"] == "pass"
        and validation["results"]
        and all(x == "PASS" for x in validation["results"].values()),
        "Validation failed",
    )
site.mkdir(exist_ok=True, parents=True)
shutil.copytree(source / "fonts", site / "fonts", dirs_exist_ok=True)
shutil.copy(source / "style.css", site)
for file in (
    "credit-model.xlsx",
    "decision-view.html",
    "credit-memo.pdf",
    "committee-packet.pdf",
    "reviewer-scorecard.pdf",
):
    shutil.copy(Path("outputs") / file, site)

analysis = compare("data/case")
# No operational data is implied by the scenario. A ruling on comparative
# economics requires actual quotes, fees and unrestricted borrower cash.

(site / "underwriting.json").write_text(json.dumps(analysis, indent=2) + "\n")
with (site / "repayment.csv").open("w", newline="") as handle:
    writer = csv.writer(handle)
    writer.writerow(
        [
            "Period",
            "Opening unrestricted USD",
            "Receipts USD",
            "Payments incl scheduled debt USD",
            "Bullet incl accrual USD",
            "Closing cash USD",
            "Evidence reference",
        ]
    )
    for i in range(2, 16):
        opening = "" if i == 2 else f'=IF(ISNUMBER(F{i - 1}),F{i - 1},"")'
        writer.writerow(
            [
                f"Week {i - 1}" if i < 15 else "After week 13 to maturity",
                opening,
                "",
                "",
                "",
                f'=IF(COUNT(B{i}:E{i})=4,B{i}+C{i}-D{i}-E{i},"Unknown")',
                "",
            ]
        )
    writer.writerow(
        [
            "13-week low including opening",
            '=IF(COUNT(F2:F14)=13,MIN(B2,F2:F14),"Unknown")',
        ]
    )

for name in (
    "decision-record.json",
    "scenario-results.csv",
    "condition-register.csv",
    "issuer-fact-ledger.csv",
    "liquidity-analysis.csv",
):
    shutil.copy(artifacts / name, site)

with zipfile.ZipFile(site / "technical.zip", "w", zipfile.ZIP_DEFLATED) as bundle:
    for pattern in (
        "LICENSE",
        "src/credit_risk/*.py",
        "data/case/*.json",
        "artifacts/scenario-results.json",
        "artifacts/decision-record.json",
        "artifacts/workbook-audit.csv",
        "artifacts/source-register.csv",
        "artifacts/condition-register.csv",
        "artifacts/issuer-fact-ledger.csv",
        "tests/test_engine.py",
        "research/REPRODUCE.md",
    ):
        for path in sorted(Path().glob(pattern)):
            if path.name != "reviewer_gates.json":
                bundle.writestr(
                    zipfile.ZipInfo(str(path)), path.read_bytes(), zipfile.ZIP_DEFLATED
                )

cases = json.loads((artifacts / "scenario-results.json").read_text())
require(cases == evaluate_all("data/case"), "Stale scenario results")
index = {r["scenario_id"]: r for r in cases}
base, joint = index["base"], index["correlated_portfolio_stress"]
require(
    base == json.loads((site / "decision-record.json").read_text()), "Base mismatch"
)
require(
    (
        base["caps_usd"]["collateral"],
        base["recommended_amount_usd"],
        base["drawable_usd"],
        base["recommended_pro_forma_covenant_headroom_usd"],
        len(base["outstanding_blocking_conditions"]),
    )
    == ("3046480.00", "3000000.00", "0.00", "58100.00", 9),
    "Refresh editorial decision",
)
require(
    analysis["deadline_hours"] == "24"
    and analysis["cases"]["delay_12h"]["recommended_amount_usd"] == "2900000.00",
    "Refresh timing",
)
names = {
    "base": "Base case",
    "collateral_down_30": "30% USDC discount",
    "collateral_down_50": "50% USDC discount",
    "stale_price": "Stale price",
    "zero_collateral": "No collateral",
    "route_delay_24h": "24 extra hours",
    "canonical_withdrawal_168h": "168 extra hours",
    "route_failure": "Bank route fails",
    "missing_ownership_evidence": "Ownership unknown",
    "borrower_cash_stress": "Cash stress",
    "correlated_portfolio_stress": "Joint stress",
}


def usd(value):
    return f"${float(value):,.0f}"


def panel(case):
    lot = case["collateral_lots"][0]
    delay = (
        lot["effective_delay_hours"] + " hours"
        if float(case["available_proceeds_usd"])
        else "Unavailable"
    )
    values = [
        ("Binding constraint", case["binding_cap"].replace("_", " ").capitalize()),
        ("Time to bank cash", delay),
        ("Net proceeds", usd(case["available_proceeds_usd"])),
        ("Cash by hour 24", usd(case["cash_by_deadline_usd"])),
        (
            "Gap at original limit",
            usd(
                max(
                    0,
                    float(base["recommended_pro_forma_exposure_usd"])
                    - float(case["available_proceeds_usd"]),
                )
            ),
        ),
        ("Full-request gap", usd(case["shortfall_usd"])),
        ("Conditional limit", usd(case["recommended_amount_usd"])),
        ("Drawable", usd(case["drawable_usd"])),
    ]
    return (
        "<dl>"
        + "".join(
            f"<div><dt>{key}</dt><dd>{escape(val)}</dd></div>" for key, val in values
        )
        + "</dl>"
    )


html = (source / "index.html").read_text()
with (artifacts / "issuer-fact-ledger.csv").open() as handle:
    ledger = {
        row["fact_id"]: float(row["model_or_memo_value"])
        for row in csv.DictReader(handle)
    }
require(
    [ledger[k] for k in ("FIN-001", "FIN-003", "FIN-022", "FIN-023", "FIN-024")]
    == [946500000, 34012, 13597, 1100000000, 750000000],
    "Refresh issuer narrative",
)
require(
    base["caps_usd"]
    == {
        "collateral": "3046480.00",
        "concentration": "4000000.00",
        "obligor": "7500000.00",
        "single_name": "6000000.00",
    }
    and base["available_proceeds_usd"] == "3870600.00"
    and base["exposure_usd"] == "5050000.00"
    and base["evaluation_date"] == "2026-12-28",
    "Refresh credit narrative",
)
require(
    index["route_delay_24h"]["available_proceeds_usd"] == "3753000.00"
    and analysis["cases"]["delay_11h"]["recommended_amount_usd"] == "3000000.00",
    "Refresh funding timeline",
)
notes = {
    "base": "Eligibility is assumed for sizing. Nine open conditions still prohibit a draw.",
    "collateral_down_30": "The price shock alone reduces proceeds. Keep both execution costs and timing fixed.",
    "collateral_down_50": "Half the quoted value disappears before fees. The lender would face a gap at the original limit.",
    "stale_price": "A stale quote blocks sizing. Obtain a current, independent executable price.",
    "zero_collateral": "No tokens are accessible. Assign no recovery value.",
    "route_delay_24h": "The extra day pushes bank receipt beyond the 24-hour deadline. The 2% discount stays in place.",
    "canonical_withdrawal_168h": "The assumed seven-day wait is added to the two-hour base route. Verify the actual withdrawal path.",
    "route_failure": "No bank route is available. Decline even if the tokens are visible on-chain.",
    "missing_ownership_evidence": "Ownership is unverified. Do not rely on a custody balance alone.",
    "borrower_cash_stress": "The assumed borrower cap falls to $2 million. The public financials do not determine that ceiling.",
    "correlated_portfolio_stress": "A $1 million USDC cap overrides the $2 million borrower ceiling. Removing that override leaves the borrower cap binding. Both are assumptions.",
}
fee = int(
    json.loads(Path("data/case/collateral.json").read_text())[0]["execution_cost_bps"]
)
panels = {}
for key, row in index.items():
    d = row["scenario_drivers"]
    params = f"{100 * float(d['price_shock_pct']):g}% discount · {fee + int(d['extra_execution_cost_bps'])} bp execution · {d['additional_route_delay_hours']} extra hours"
    panels[key] = {
        "panel": panel(row),
        "note": f"<p><b>{params}</b></p><p>{notes[key]}</p>",
        "data": {
            "name": names[key],
            "basis": "Synthetic USDC case",
            "interpretation": notes[key],
            "result": {
                k: v
                for k, v in row.items()
                if k not in ("rating_scale", "rating_factors", "condition_register")
            },
        },
    }
initial = "route_delay_24h"
options = "".join(
    f'<option value="{key}"{" selected" if key == initial else ""}>{names[key]}</option>'
    for key in panels
)
bars = ""
for label, value in [
    ("Request", base["requested_amount_usd"]),
    ("Collateral cap", base["caps_usd"]["collateral"]),
    ("Conditional limit", base["recommended_amount_usd"]),
    ("Drawable now", base["drawable_usd"]),
]:
    width = 100 * float(value) / float(base["requested_amount_usd"])
    bars += f'<div class="row"><span>{label}</span><b>{usd(value)}</b></div><div class="track" aria-hidden="true"><div style="width:{width}%"></div></div>'
conditions = "".join(
    f"<details><summary>{escape(row['condition_id'])} · {escape(row['requirement'])}</summary><p>{escape(row['owner_role'])} — {escape(row['verification_method'])}.</p></details>"
    for row in base["condition_register"]
)
with (artifacts / "source-register.csv").open() as f:
    urls = {r["source_id"]: r["source_url_or_assumption"] for r in csv.DictReader(f)}
revision = "5ec9b35357cd6df20e7913dba58276db62848991"
links = f'<a href="{urls["SRC-001"]}">Q3 10-Q · Note 18</a> <a href="{urls["SRC-006"]}">Closing 8-K</a> <a href="https://raw.githubusercontent.com/RahilBhavan/mara-credit-case/{revision}/artifacts/decision-record.json">Original model · {revision[:8]}</a>'
timing = "".join(
    f"<div><dt>{h} extra hours</dt><dd>{usd(analysis['cases'][f'delay_{h}h']['recommended_amount_usd'])}</dd></div>"
    for h in (11, 12, 24)
)
thresholds = json.loads((artifacts / "threshold-analysis.json").read_text())
values = {
    "sources": links,
    "conditions": conditions,
    "options": options,
    "bars": bars,
    "initial": panels[initial]["panel"],
    "initial-note": panels[initial]["note"],
    "sale": format(analysis["sale_quantity_usdc"], ","),
    "left": format(analysis["unpledged_after_sale_usdc"], ","),
    "minimum": format(
        int(thresholds["required_collateral_quantity_for_target"]["3000000"]), ","
    ),
    "depth": usd(analysis["cases"]["depth_75pct"]["recommended_amount_usd"]),
    "timing": timing,
    "version": base["case_version"],
}
for tag, value in values.items():
    html = html.replace(f"<!--{tag}-->", value)
require("<!--" not in html, "Missing render value")
page_path = site / "index.html"
page_path.write_text(
    html.replace("/*results*/", json.dumps(panels).replace("<", "\\u003c"))
)
with sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM") or shutil.which("chromium")
    )
    page = browser.new_page()
    page.goto(page_path.resolve().as_uri())
    page.emulate_media(media="print")
    page.evaluate("document.fonts.ready")
    memo = site / "mara-credit-case.pdf"
    page.pdf(path=memo, prefer_css_page_size=True, print_background=True, tagged=True)
    page.emulate_media(media="screen")
    page.set_viewport_size({"width": 1200, "height": 630})
    page.add_style_tag(content="""
        body {background:var(--i);color:var(--p);width:88%}
        header {padding:38px 0} header small,.brand {font-size:24px}
        .brand span {font-size:44px} main {padding-top:54px}
        footer,main > :not(.hero),figure,.hero p.limit {display:none}
        .hero {display:block} .tag {font-size:25px;color:var(--l)}
        .hero h1 {font:900 90px/1 A;letter-spacing:-.045em;margin:24px 0}
        .hero h1 span {display:block;color:var(--l)}
        .hero p {font:30px/1.35 P;max-width:none}
    """)
    page.evaluate("document.fonts.ready")
    page.screenshot(path=site / "social-card.png")
    browser.close()
pdf = PdfReader(memo)
print("A4 pages", len(pdf.pages))
require(
    len(pdf.pages) == 1 and pdf.trailer["/Root"].get("/StructTreeRoot"),
    "Expected one tagged page",
)
text = " ".join(pdf.pages[0].extract_text().split())
for value in ("$0 drawable", "$3,046,480", "$58,100", "$3,753,000", values["sale"]):
    require(value in text, f"Memo missing {value}")
require(
    validation["package_sha256"]
    == hashlib.sha256((artifacts / "package-integrity.json").read_bytes()).hexdigest(),
    "Package changed during export",
)
(site / "release.json").write_text(
    json.dumps(
        {
            "case": base["case_id"],
            "version": base["case_version"],
            "evaluation_date": base["evaluation_date"],
            "original_revision": revision,
            "validation": validation,
            "review_status": {
                r["id"]: r["status"]
                for r in json.loads((artifacts / "readiness-report.json").read_text())[
                    "human_gates"
                ]
            },
            "publication": "Public hypothetical case study. Independent review outstanding.",
        },
        indent=2,
    )
    + "\n"
)
(site / "SHA256SUMS").write_text(
    "".join(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(site)}\n"
        for p in sorted(site.rglob("*"))
        if p.is_file()
    )
)
