"""Private, read-only screening supplement for MARA-CR-001 v1.2.0."""

import csv
import json
import sys
from datetime import datetime, timedelta
from decimal import Decimal as D
from hashlib import sha256
from pathlib import Path

PERIODS = [f"week_{i}" for i in range(1, 14)] + [f"month_{i}" for i in range(4, 13)]
DRAW = D(3000000)
LOT = "SIM-USDC-BASE-01"
ACCOUNT = "SIM-CUSTODY-01"


def blank():
    return {
        "opening_cash_before_draw": None,
        "opening_reference": "",
        "flows": {
            p: {
                "receipts": None,
                "operating_uses": None,
                "scheduled_debt": None,
                "interest_and_fees": None,
                "reference": "",
            }
            for p in PERIODS
        },
        "quote": {
            "lot": "",
            "account": "",
            "asset": "",
            "network": "",
            "currency": "",
            "firm": False,
            "quantity": None,
            "net_bank_usd": None,
            "observed_at": "",
            "expires_at": "",
            "bank_by": "",
            "reference": "",
        },
        "route_test": {
            "lot": "",
            "account": "",
            "quantity": None,
            "started_at": "",
            "credited_at": "",
            "bank_reference": "",
            "credited_usd": None,
        },
        "overlap": {
            k: {
                "existing": None,
                "portfolio": None,
                "cap_fraction": None,
                "reference": "",
            }
            for k in ("sector", "custodian")
        },
    }


def amount(x):
    v = D(str(x))
    if not v.is_finite() or v < 0 or v > D("1e15") or v != v.quantize(D(".01")):
        raise ValueError("invalid amount")
    return v


def instant(s):
    t = datetime.fromisoformat(s)
    if t.utcoffset() is None:
        raise ValueError("include UTC offset")
    return t


def require(test):
    if not test:
        raise ValueError("missing or inconsistent evidence")


def ref(s):
    return isinstance(s, str) and bool(s.strip())


def repayment(data, now):
    require(ref(data["opening_reference"]) and set(data["flows"]) == set(PERIODS))
    cash = amount(data["opening_cash_before_draw"]) + DRAW
    balances = [cash]
    cost = D(0)
    for p in PERIODS:
        row = data["flows"][p]
        require(ref(row["reference"]))
        fee = amount(row["interest_and_fees"])
        cost += fee
        cash += (
            amount(row["receipts"])
            - amount(row["operating_uses"])
            - amount(row["scheduled_debt"])
            - fee
        )
        if p == PERIODS[-1]:
            cash -= DRAW
        balances.append(cash)
    return {
        "low_13_weeks": min(balances[:14]),
        "low_to_maturity": min(balances),
        "after_bullet": cash,
        "financing_cost": cost,
        "passes": min(balances) >= 0,
    }


def execution(data, now):
    q = data["quote"]
    require(q["firm"] is True and ref(q["reference"]))
    require(
        (q["lot"], q["account"], q["asset"], q["network"], q["currency"])
        == (LOT, ACCOUNT, "USDC", "Base", "USD")
    )
    require(amount(q["quantity"]) == 4000000)
    require(instant(q["observed_at"]) <= now < instant(q["expires_at"]))
    eta = instant(q["bank_by"]) - now
    require(eta > timedelta(0))
    net = amount(q["net_bank_usd"])
    headroom = net - D(3812500)
    return {
        "coverage_headroom": headroom,
        "cash_by_deadline": net if eta <= timedelta(hours=24) else 0,
        "passes": headroom >= 0 and eta <= timedelta(hours=24),
    }


def settlement(data, now):
    r = data["route_test"]
    require(r["lot"] == LOT and r["account"] == ACCOUNT and ref(r["bank_reference"]))
    start, end = instant(r["started_at"]), instant(r["credited_at"])
    require(start <= end <= now and amount(r["quantity"]) == 4000000)
    net = amount(r["credited_usd"])
    return {
        "elapsed_seconds": (end - start).total_seconds(),
        "credited": net,
        "passes": net >= 3812500 and end - start <= timedelta(hours=24),
    }


def overlap(row):
    used, total = amount(row["existing"]), amount(row["portfolio"])
    cap = D(str(row["cap_fraction"]))
    require(0 <= used <= total and 0 < cap <= 1 and ref(row["reference"]))
    room = (total + DRAW) * cap - used - DRAW
    return {"post_draw_headroom": room, "passes": room >= 0}


def screen(data, now):
    checks = {}
    for name, fn in [
        ("repayment", repayment),
        ("execution", execution),
        ("settlement", settlement),
        ("sector", None),
        ("custodian", None),
    ]:
        try:
            checks[name] = fn(data, now) if fn else overlap(data["overlap"][name])
        except (ArithmeticError, KeyError, TypeError, ValueError, OverflowError):
            checks[name] = {
                "passes": False,
                "status": "missing, invalid or out of scope",
            }
    return {
        "as_of": now.isoformat(),
        "checks": checks,
        "drawable_usd": 0,
        "decision": "manual review only"
        if all(c["passes"] for c in checks.values())
        else "hold",
    }


def verify(site, receipt):
    manifest = site / "SHA256SUMS"
    require(sha256(manifest.read_bytes()).hexdigest() == receipt["site_manifest"])
    require(
        receipt["status"] == "pass"
        and {"chromium", "firefox"} <= set(receipt["browsers"])
    )
    paths = set()
    for line in manifest.read_text().splitlines():
        digest, name = line.split("  ", 1)
        path = site / name
        require(path.resolve().is_relative_to(site.resolve()) and name not in paths)
        require(sha256(path.read_bytes()).hexdigest() == digest)
        paths.add(name)
    require(
        paths
        == {
            str(p.relative_to(site))
            for p in site.rglob("*")
            if p.is_file() and p != manifest
        }
    )
    release = json.loads((site / "release.json").read_text())
    require(release["version"] == "1.2.0" and release["case"] == "MARA-CR-001")
    require(
        len(release["validation"]["results"]) == 49
        and set(release["validation"]["results"].values()) == {"PASS"}
    )
    with (site / "condition-register.csv").open() as f:
        rows = list(csv.DictReader(f))
    require(len(rows) == 9 and len({r["condition_id"] for r in rows}) == 9)
    return {
        "site_files": len(paths),
        "reviews": release["review_status"],
        "open_conditions": [
            r["condition_id"] for r in rows if r["evidence_status"] != "verified"
        ],
        "publication": "hold",
    }


if __name__ == "__main__":
    if sys.argv[1:] == ["blank"]:
        result = blank()
    elif len(sys.argv) == 4 and sys.argv[1] == "verify":
        result = verify(Path(sys.argv[2]), json.loads(Path(sys.argv[3]).read_text()))
    elif len(sys.argv) == 4 and sys.argv[1] == "screen":
        result = screen(
            json.loads(Path(sys.argv[2]).read_text(), parse_float=D),
            instant(sys.argv[3]),
        )
    else:
        raise SystemExit(
            "blank | verify SITE RECEIPT | screen INPUT ISO_TIME_WITH_OFFSET"
        )
    print(json.dumps(result, indent=2, default=str))
    if result.get("publication") == "hold" or result.get("decision") == "hold":
        raise SystemExit(2)
