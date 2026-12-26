#!/usr/bin/env python3
"""Extract and reconcile cited issuer facts from frozen SEC filings."""

from __future__ import annotations

import csv
import html
import json
import re
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SNAPSHOTS = ROOT / "02-research" / "snapshots" / "2026-09-20"  # 10-K (SRC-002)
Q3_SNAPSHOTS = ROOT / "02-research" / "snapshots" / "2026-11-15"  # Sept 30, 2026 10-Q (SRC-001)
CLOSING_SNAPSHOTS = ROOT / "02-research" / "snapshots" / "2026-12-26"  # Nov 27, 2026 closing 8-K (SRC-006)
SNAPSHOT_DATES = {"SRC-001": "2026-11-15", "SRC-002": "2026-09-20", "SRC-006": "2026-12-26"}
OUTPUT = ROOT / "artifacts" / "issuer-fact-ledger.csv"


@dataclass(frozen=True)
class Fact:
    fact_id: str
    metric: str
    source_id: str
    filename: str
    period_end: str
    extraction: str
    locator: str
    filing_value: Decimal
    model_value: Decimal
    tolerance: Decimal
    unit: str
    precision: str


def text_content(raw: str) -> str:
    without_scripts = re.sub(r"<(script|style)\b.*?</\1>", " ", raw, flags=re.I | re.S)
    without_tags = re.sub(r"<[^>]+>", " ", without_scripts)
    return " ".join(html.unescape(without_tags).split())


def attributes(raw: str) -> dict[str, str]:
    return {key.lower(): html.unescape(value) for key, _, value in re.findall(r"([\w:-]+)\s*=\s*(['\"])(.*?)\2", raw, flags=re.S)}


def xbrl_value(raw: str, name: str, context: str) -> Decimal:
    pattern = re.compile(r"<ix:nonfraction\b([^>]*)>(.*?)</ix:nonfraction>", re.I | re.S)
    matches: list[tuple[int, Decimal]] = []
    for attribute_text, body in pattern.findall(raw):
        attrs = attributes(attribute_text)
        if attrs.get("name", "").lower() != name.lower() or attrs.get("contextref") != context:
            continue
        display = text_content(body).replace(",", "").replace("—", "0").strip()
        value = Decimal(display) * (Decimal(10) ** int(attrs.get("scale", "0")))
        if attrs.get("sign") == "-":
            value = -value
        decimals = int(attrs.get("decimals", "0")) if attrs.get("decimals", "0").lstrip("-").isdigit() else -999
        matches.append((decimals, value))
    if not matches:
        raise ValueError(f"missing XBRL fact {name} in {context}")
    best_precision = max(decimals for decimals, _ in matches)
    best_values = {value for decimals, value in matches if decimals == best_precision}
    if len(best_values) != 1:
        raise ValueError(f"conflicting highest-precision XBRL values for {name} in {context}: {matches}")
    return best_values.pop()


def narrative_value(text: str, pattern: str) -> Decimal:
    match = re.search(pattern, text, flags=re.I)
    if not match:
        raise ValueError(f"missing narrative pattern: {pattern}")
    return Decimal(match.group(1).replace(",", ""))


def narrative_present(text: str, pattern: str) -> Decimal:
    """Zero, for a filing sentence that states there is none; raises if the sentence is absent."""
    if not re.search(pattern, text, flags=re.I):
        raise ValueError(f"missing narrative pattern: {pattern}")
    return Decimal(0)


def load_model_values() -> dict[str, Decimal]:
    issuer = json.loads((ROOT / "data" / "case" / "issuer_facts.json").read_text(encoding="utf-8"))
    return {
        "cash_and_equivalents_usd": Decimal(issuer["cash_and_equivalents_usd"]),
        "bitcoin_total": Decimal(issuer["bitcoin_total"]),
        "bitcoin_unrestricted": Decimal(issuer["bitcoin_unrestricted"]),
        "debt_usd": Decimal(issuer["debt_usd"]),
    }


def build_facts() -> list[Fact]:
    q_name = "mara-20260930-10q.html"
    k_name = "mara-20251231-10k.html"
    q_raw = (Q3_SNAPSHOTS / q_name).read_text(encoding="utf-8", errors="replace")
    k_raw = (SNAPSHOTS / k_name).read_text(encoding="utf-8", errors="replace")
    q_text, k_text = text_content(q_raw), text_content(k_raw)
    c_name = "mara-20261127-8k.html"
    c_text = text_content((CLOSING_SNAPSHOTS / c_name).read_text(encoding="utf-8", errors="replace"))
    model = load_model_values()
    return [
        Fact("FIN-001", "cash_and_equivalents_usd", "SRC-001", q_name, "2026-09-30", "xbrl", "us-gaap:CashAndCashEquivalentsAtCarryingValue context c-3 scale 3", xbrl_value(q_raw, "us-gaap:CashAndCashEquivalentsAtCarryingValue", "c-3"), model["cash_and_equivalents_usd"], Decimal("50000"), "USD", "rounded to nearest $0.1m in model"),
        Fact("FIN-002", "cash_designated_share", "SRC-001", q_name, "2026-09-30", "narrative", "Approximately ([0-9]+)% of cash and cash equivalents", narrative_value(q_text, r"Approximately ([0-9]+)% of cash and cash equivalents") / Decimal("100"), Decimal("0.11"), Decimal("0"), "ratio", "reported approximate percentage"),
        Fact("FIN-003", "bitcoin_total", "SRC-001", q_name, "2026-09-30", "narrative", "held approximately ([0-9,]+) bitcoin", narrative_value(q_text, r"held approximately ([0-9,]+) bitcoin"), model["bitcoin_total"], Decimal("0"), "BTC", "reported count"),
        Fact("FIN-004", "bitcoin_fair_value_usd", "SRC-001", q_name, "2026-09-30", "narrative", "total fair value of $([0-9.]+) billion", narrative_value(q_text, r"total fair value of \$([0-9.]+) billion") * Decimal("1000000000"), Decimal("2800000000"), Decimal("0"), "USD", "reported approximate amount"),
        Fact("FIN-005", "bitcoin_loaned", "SRC-001", q_name, "2026-09-30", "narrative", "we had loaned ([0-9,]+) bitcoin to various counterparties", narrative_value(q_text, r"we had loaned ([0-9,]+) bitcoin to various counterparties"), Decimal("1408"), Decimal("0"), "BTC", "reported count"),
        Fact("FIN-006", "bitcoin_pledged", "SRC-001", q_name, "2026-09-30", "xbrl", "mara:NumberOfBitcoinCollateralized context c-3", xbrl_value(q_raw, "mara:NumberOfBitcoinCollateralized", "c-3"), Decimal("17852"), Decimal("0"), "BTC", "reported count"),
        Fact("FIN-007", "bitcoin_unrestricted", "SRC-001", q_name, "2026-09-30", "narrative", "remaining ([0-9,]+) unrestricted bitcoin", narrative_value(q_text, r"remaining ([0-9,]+) unrestricted bitcoin"), model["bitcoin_unrestricted"], Decimal("0"), "BTC", "reported count"),
        Fact("FIN-008", "debt_usd", "SRC-001", q_name, "2026-09-30", "xbrl", "us-gaap:LongTermDebt context c-3 scale 3", xbrl_value(q_raw, "us-gaap:LongTermDebt", "c-3"), model["debt_usd"], Decimal("50000000"), "USD", "rounded to approximately $3.0bn in model"),
        Fact("FIN-009", "line_of_credit_usd", "SRC-001", q_name, "2026-09-30", "narrative", "no borrowings remained outstanding under the 2026 Line of Credit", narrative_present(q_text, r"no borrowings remained outstanding and no additional borrowings were available under the 2026 Line of Credit"), Decimal("0"), Decimal("0"), "USD", "reported: none outstanding"),
        Fact("FIN-010", "december_2026_notes_usd", "SRC-001", q_name, "2026-09-30", "xbrl", "us-gaap:LongTermDebt context c-255 scale 3", xbrl_value(q_raw, "us-gaap:LongTermDebt", "c-255"), Decimal("48100000"), Decimal("50000"), "USD", "rounded to nearest $0.1m in memo"),
        Fact("FIN-011", "operating_cash_flow_usd", "SRC-002", k_name, "2025-12-31", "xbrl", "us-gaap:NetCashProvidedByUsedInOperatingActivities context c-1 scale 3", xbrl_value(k_raw, "us-gaap:NetCashProvidedByUsedInOperatingActivities", "c-1"), Decimal("-802700000"), Decimal("50000"), "USD", "rounded to nearest $0.1m in memo"),
        Fact("FIN-012", "june_2031_notes_current_usd", "SRC-001", q_name, "2026-09-30", "xbrl", "us-gaap:LongTermDebtCurrent context c-261 scale 6", xbrl_value(q_raw, "us-gaap:LongTermDebtCurrent", "c-261"), Decimal("291600000"), Decimal("50000"), "USD", "rounded to nearest $0.1m in memo"),
        Fact("FIN-013", "debt_usd", "SRC-002", k_name, "2025-12-31", "xbrl", "us-gaap:LongTermDebt context c-4 scale 3", xbrl_value(k_raw, "us-gaap:LongTermDebt", "c-4"), Decimal("3600000000"), Decimal("50000000"), "USD", "rounded to approximately $3.6bn in memo"),
        Fact("FIN-014", "bitcoin_fair_value_per_btc_usd", "SRC-001", q_name, "2026-09-30", "narrative", "fair value of a single bitcoin of approximately $([0-9,]+)", narrative_value(q_text, r"fair value of a single bitcoin of approximately \$([0-9,]+)"), Decimal("83556"), Decimal("0"), "USD", "reported approximate amount"),
        Fact("FIN-015", "bitcoin_collateralized_loans_usd", "SRC-001", q_name, "2026-09-30", "xbrl", "us-gaap:DebtInstrumentCarryingAmount context c-121 scale 3", xbrl_value(q_raw, "us-gaap:DebtInstrumentCarryingAmount", "c-121"), Decimal("750000000"), Decimal("0"), "USD", "reported amount"),
        Fact("FIN-016", "bitcoin_pledged_for_loans", "SRC-001", q_name, "2026-09-30", "xbrl", "mara:NumberOfBitcoinCollateralized context c-121 scale 0", xbrl_value(q_raw, "mara:NumberOfBitcoinCollateralized", "c-121"), Decimal("17477"), Decimal("0"), "BTC", "reported count"),
        Fact("FIN-017", "debt_principal_usd", "SRC-001", q_name, "2026-09-30", "xbrl", "us-gaap:DebtInstrumentCarryingAmount context c-3 scale 3", xbrl_value(q_raw, "us-gaap:DebtInstrumentCarryingAmount", "c-3"), Decimal("3047200000"), Decimal("50000"), "USD", "rounded to nearest $0.1m in memo"),
        Fact("FIN-018", "coinbase_loan_usd", "SRC-001", q_name, "2026-08-04", "xbrl", "us-gaap:DebtInstrumentFaceAmount context c-288 scale 6", xbrl_value(q_raw, "us-gaap:DebtInstrumentFaceAmount", "c-288"), Decimal("450000000"), Decimal("0"), "USD", "reported amount at signing"),
        Fact("FIN-019", "nine_month_operating_cash_flow_usd", "SRC-001", q_name, "2026-09-30", "xbrl", "us-gaap:NetCashProvidedByUsedInOperatingActivities context c-1 scale 3", xbrl_value(q_raw, "us-gaap:NetCashProvidedByUsedInOperatingActivities", "c-1"), Decimal("-642700000"), Decimal("50000"), "USD", "rounded to nearest $0.1m in memo"),
        Fact("FIN-020", "incremental_bitcoin_collateralized_borrowings_usd", "SRC-001", q_name, "2026-09-30", "narrative", "consisting of $([0-9.]+) million of incremental borrowings", narrative_value(q_text, r"consisting of \$([0-9.]+) million of incremental borrowings") * Decimal("1000000"), Decimal("600000000"), Decimal("0"), "USD", "reported amount, August 4, 2026"),
        Fact("FIN-021", "long_ridge_enterprise_value_usd", "SRC-001", q_name, "2026-09-30", "narrative", "acquire Long Ridge, ... enterprise value of approximately $([0-9.]+) billion", narrative_value(q_text, r"to acquire Long Ridge, [^$]*? enterprise value of approximately \$([0-9.]+) billion") * Decimal("1000000000"), Decimal("1500000000"), Decimal("0"), "USD", "reported approximate amount, pending acquisition"),
        Fact("FIN-022", "bitcoin_sold_after_quarter_end", "SRC-001", q_name, "2026-11-09", "xbrl", "mara:NumberOfBitcoinSold context c-324 scale 0", xbrl_value(q_raw, "mara:NumberOfBitcoinSold", "c-324"), Decimal("13597"), Decimal("0"), "BTC", "reported count, October 1 to November 9, 2026"),
        Fact("FIN-023", "bitcoin_sale_proceeds_after_quarter_end_usd", "SRC-001", q_name, "2026-11-09", "xbrl", "us-gaap:ProceedsFromDisposalCryptoAsset context c-324 scale 9", xbrl_value(q_raw, "us-gaap:ProceedsFromDisposalCryptoAsset", "c-324"), Decimal("1100000000"), Decimal("0"), "USD", "reported approximate amount, October 1 to November 9, 2026"),
        Fact("FIN-024", "bitcoin_collateralized_loans_repaid_after_quarter_end_usd", "SRC-001", q_name, "2026-11-09", "xbrl", "us-gaap:RepaymentsOfSecuredDebt context c-297 scale 6", xbrl_value(q_raw, "us-gaap:RepaymentsOfSecuredDebt", "c-297"), Decimal("750000000"), Decimal("0"), "USD", "reported amount, October 1 to November 9, 2026"),
        Fact("FIN-025", "long_ridge_assumed_debt_limit_usd", "SRC-001", q_name, "2026-09-30", "narrative", "assumption of Long Ridge's existing indebtedness of up to approximately $([0-9.]+) million", narrative_value(q_text, r"existing indebtedness of up to approximately \$([0-9.]+) million") * Decimal("1000000"), Decimal("900000000"), Decimal("0"), "USD", "reported upper limit, pending acquisition"),
        Fact("FIN-026", "share_repurchase_authorization_usd", "SRC-001", q_name, "2026-11-09", "narrative", "may repurchase up to $([0-9.]+) million of the Company's common stock", narrative_value(q_text, r"may repurchase up to \$ ?([0-9.]+) million of the Company.s common stock") * Decimal("1000000"), Decimal("500000000"), Decimal("0"), "USD", "reported authorization, November 9, 2026"),
        Fact("FIN-027", "long_ridge_new_notes_usd", "SRC-006", c_name, "2026-11-27", "narrative", "offering of $([0-9.]+) million aggregate principal amount", narrative_value(c_text, r"completed its previously announced offering of \$([0-9.]+) million aggregate principal amount") * Decimal("1000000"), Decimal("185000000"), Decimal("0"), "USD", "reported amount"),
        Fact("FIN-028", "long_ridge_existing_notes_usd", "SRC-006", c_name, "2026-11-27", "narrative", "previously issued $([0-9.]+) million aggregate principal amount", narrative_value(c_text, r"previously issued \$([0-9.]+) million aggregate principal amount") * Decimal("1000000"), Decimal("600000000"), Decimal("0"), "USD", "reported amount"),
        Fact("FIN-029", "long_ridge_canam_facility_usd", "SRC-006", c_name, "2026-09-30", "narrative", "approximately $([0-9.]+) million of borrowings were outstanding under the CanAm Facility", narrative_value(c_text, r"approximately \$([0-9.]+) million of borrowings were outstanding under the CanAm Facility") * Decimal("1000000"), Decimal("115200000"), Decimal("0"), "USD", "reported approximate amount, all still outstanding after closing"),
    ]


def main() -> int:
    facts = build_facts()
    fieldnames = [
        "fact_id", "metric", "source_id", "snapshot_path", "period_end", "extraction",
        "locator", "filing_value", "model_or_memo_value", "difference", "tolerance",
        "unit", "precision", "status",
    ]
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for fact in facts:
            difference = abs(fact.filing_value - fact.model_value)
            writer.writerow({
                "fact_id": fact.fact_id,
                "metric": fact.metric,
                "source_id": fact.source_id,
                "snapshot_path": f"02-research/snapshots/{SNAPSHOT_DATES[fact.source_id]}/{fact.filename}",
                "period_end": fact.period_end,
                "extraction": fact.extraction,
                "locator": fact.locator,
                "filing_value": str(fact.filing_value),
                "model_or_memo_value": str(fact.model_value),
                "difference": str(difference),
                "tolerance": str(fact.tolerance),
                "unit": fact.unit,
                "precision": fact.precision,
                "status": "PASS" if difference <= fact.tolerance else "FAIL",
            })
    failures = [fact.fact_id for fact in facts if abs(fact.filing_value - fact.model_value) > fact.tolerance]
    print(f"Extracted {len(facts)} filing facts to {OUTPUT.relative_to(ROOT)}")
    print(f"Reconciliation: {len(facts) - len(failures)} PASS, {len(failures)} FAIL")
    if failures:
        print("Failures: " + ", ".join(failures))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
