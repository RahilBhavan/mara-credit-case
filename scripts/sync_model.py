"""Synchronize decision formulas in the existing 16-sheet template without dropping Excel formatting."""

import io
import json
import re
import zipfile
from xml.etree import ElementTree as ET
from audit_workbook import WORKBOOK, MAIN, ROOT
from credit_risk.engine import evaluate_all

ET.register_namespace("x", MAIN)
tag = "{" + MAIN + "}"
case = ROOT / "data/case"


def read(name):
    return json.loads((case / f"{name}.json").read_text())


facility, policy = read("facility"), read("policy")
results = {r["scenario_id"]: r for r in evaluate_all(case)}
joint = results["correlated_portfolio_stress"]["scenario_drivers"]
base = results["base"]
source = zipfile.ZipFile(io.BytesIO(WORKBOOK.read_bytes()))
changed = {}
for n in (1, 2, 6, 7, 8, 9, 10):
    path = f"xl/worksheets/sheet{n}.xml"
    root = ET.fromstring(source.read(path))
    cells = {c.get("r"): c for c in root.findall(".//{*}c")}

    def put(addr, value, formula=None, style=None):
        if addr not in cells:
            index = re.search(r"\d+", addr)[0]
            row = root.find(f".//{{*}}row[@r='{index}']")
            cells[addr] = ET.SubElement(row, tag + "c", r=addr, s="2")
        c = cells[addr]
        for child in list(c):
            c.remove(child)
        c.set("t", "str" if isinstance(value, str) else "n")
        if style:
            c.set("s", str(style))
        if formula:
            ET.SubElement(c, tag + "f").text = formula
        ET.SubElement(c, tag + "v").text = str(value)

    if n == 1:
        put(
            "D14",
            3000000,
            'IF(D9="YES",0,FLOOR(MIN(D8,D10:D13,Assumptions!D33),Assumptions!D14))',
        )
        put(
            "D24",
            0,
            'IF(AND(D16="CLEARED TO FUND",D9="NO"),MAX(0,D14-Assumptions!D9),0)',
        )
        put("F24", "Synthetic only. Entity repayment capacity remains unknown.")
    if n == 2:
        assumption = next(
            row
            for row in read("assumption_governance")["assumptions"]
            if row["assumption_id"] == "ASM-C006"
        )
        for addr, key in [
            ("F50", "assumption"),
            ("I50", "workbook_inputs"),
            ("J50", "validation_method"),
        ]:
            put(addr, assumption[key])
        put("C9", "Current drawn balance")
        put("D9", int(facility["funded_exposure_usd"]))
        for row, label, val in [
            (33, "Maximum commitment", policy["maximum_commitment_usd"]),
            (
                34,
                "USDC share (fraction)",
                policy["collateral_asset_concentration_limit"],
            ),
            (35, "Joint borrower cap", joint["obligor_cap_usd_override"]),
            (36, "Joint USDC cap", joint["concentration_cap_usd_override"]),
        ]:
            put(f"C{row}", label)
            put(f"D{row}", float(val), style=2 if row == 34 else 57)
            put(f"E{row}", "fraction" if row == 34 else "USD")
    if n == 6:
        put("D27", 5050000, "Assumptions!D8+Assumptions!D10")
        put("C27", "Full request plus accrual")
    if n == 7:
        for i, row in enumerate(read("portfolio")["exposures"], 7):
            for col, val in zip(
                "CDEFGHIJ",
                [
                    row["name"],
                    int(row["funded_usd"]),
                    0,
                    "Unspecified",
                    row["collateral_asset"],
                    "Unknown",
                    "Unknown",
                    "Simulated",
                ],
            ):
                put(col + str(i), val)
        put(
            "C4",
            "Synthetic existing exposures only. USDC concentration uses current funded amounts.",
        )
        put("C17", "USDC share (fraction)")
        put("D17", 0.4, "Assumptions!D34", 2)
        put("E17", 5600000, 'SUMIF(G7:G9,"USDC",D7:D9)')
        put(
            "F17",
            4000000,
            "IF(D17>=1,Assumptions!D33,MAX(0,(D17*SUM(D7:D9)-E17)/(1-D17)))",
        )
        put("C18", "Portfolio funded")
        put("D18", 20000000, "SUM(D7:D9)")
        put("E18", "")
        put("F18", "")
        put("D25", 4000000, "F17")
        put("F25", "USDC share after the proposed draw")
    if n == 8:
        put(
            "C4",
            "Synthetic sizing only. Linked assumptions unless a shock is specified. All draws require separate clearance.",
        )
        put("C7", "Base sizing")
        put("C11", "Missing ownership evidence")
        put("O6", "Sizing result")
        put("P6", "Limit (USD)", style=24)
        put("C13", "Joint overrides")
        put(
            "D13",
            "Assumptions D35 and D36. The 24-hour shock retains the base discount.",
        )
        for i, key in enumerate(
            [
                "base",
                "collateral_down_30",
                "route_delay_24h",
                "route_failure",
                "missing_ownership_evidence",
                "correlated_portfolio_stress",
            ],
            7,
        ):
            r = results[key]
            lot = r["collateral_lots"][0]
            d = r["scenario_drivers"]
            put(
                f"D{i}",
                float(d["price_shock_pct"]),
                None if i in (8, 12) else "Assumptions!D20",
            )
            put(
                f"E{i}",
                0.01 if i == 12 else 0.005,
                "Assumptions!D21" + ("+0.005" if i == 12 else ""),
            )
            put(
                f"F{i}",
                int(lot["effective_delay_hours"]),
                "Assumptions!D22+" + d["additional_route_delay_hours"],
            )
            put(f"G{i}", 0.00125, "Assumptions!D23")
            put(f"H{i}", 4000000, "Assumptions!D18")
            put(
                f"J{i}",
                int(float(lot["stressed_gross_value_usd"])),
                f"H{i}*Assumptions!D19*(1-D{i})",
            )
            put(
                f"K{i}",
                int(float(r["available_proceeds_usd"])),
                f'IF(OR(I{i}<>"Clear",Collateral!D20="YES",MIN(D{i}:H{i})<0,D{i}>1),0,MAX(0,J{i}*(1-E{i}-F{i}*G{i})-Assumptions!D24))',
            )
            for col, value, expr in [
                (
                    "L",
                    r["caps_usd"]["collateral"],
                    f"MAX(0,K{i}/Assumptions!D12-Assumptions!D10)",
                ),
                ("M", r["exposure_usd"], "Assumptions!D8+Assumptions!D10"),
                ("N", r["shortfall_usd"], f"MAX(0,M{i}-K{i})"),
            ]:
                put(col + str(i), int(float(value)), expr)
            overrides = ",Assumptions!D35,Assumptions!D36" if i == 12 else ""
            limit = int(float(r["recommended_amount_usd"]))
            put(
                f"P{i}",
                limit,
                f"FLOOR(MAX(0,MIN(L{i},Assumptions!D8,Assumptions!D33,Portfolio!D22,Portfolio!D24,Portfolio!D25{overrides})),Assumptions!D14)",
                57,
            )
            put(
                f"O{i}",
                "Conditional" if limit else "Decline",
                f'IF(P{i}>0,"Conditional","Decline")',
            )
    if n == 9:
        for c in root.findall(".//{*}f"):
            if "Assumptions!D33" not in c.text:
                c.text = c.text.replace("MIN(", "MIN(Assumptions!D33,")
    if n == 10:
        put(
            "E11",
            "Simulation only. Verified status and future expiry do not prove legal rights.",
        )
        put("C12", "Evaluation date")
        put("D12", facility["evaluation_date"])
        for col, title in zip(
            "NOPQRS",
            ["Document ID", "Verifier", "Lot ID", "Account", "Quote date", "Quote ref"],
        ):
            put(col + "13", title, style=24)
        put(
            "E11",
            "G = Verified, L = future expiry. N:O evidence for all. P:Q for CPs. R:S for CP-04.",
        )
        put(
            "E12",
            "Use SIM-USDC-BASE-01 and SIM-CUSTODY-01. Dates in L and R must be Excel dates.",
        )
        for i, row in enumerate(read("conditions"), 14):
            asof = "DATE(LEFT(D12,4),MID(D12,6,2),RIGHT(D12,2))"
            checks = [
                f'C{i}="{row["condition_id"]}"',
                f'K{i}="Yes"',
                f'G{i}="Verified"',
                f"ISNUMBER(L{i})",
                f"L{i}>{asof}",
                f"L{i}<=2958465",
                f"LEN(TRIM(N{i}))>0",
                f"LEN(TRIM(O{i}))>0",
            ]
            if row["condition_id"].startswith("CP-"):
                checks.extend([f'P{i}="SIM-USDC-BASE-01"', f'Q{i}="SIM-CUSTODY-01"'])
            if row["condition_id"] == "CP-04":
                checks.extend([f"R{i}={asof}", f"LEN(TRIM(S{i}))>0"])
            put(f"M{i}", 0, "IFERROR(IF(AND(" + ",".join(checks) + "),1,0),0)")
    changed[path] = ET.tostring(root, encoding="utf-8", xml_declaration=True)
tmp = WORKBOOK.with_suffix(".tmp")
with zipfile.ZipFile(tmp, "w") as out:
    for info in source.infolist():
        out.writestr(info, changed.get(info.filename, source.read(info)))
tmp.replace(WORKBOOK)
