"""Regression boundaries from the private audit. All perturbations are synthetic."""

import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
from credit_risk import engine as e
from scripts.audit_workbook import load_workbook, WORKBOOK
from scripts.build_threshold_analysis import analyze
from scripts.build_what_if_contract import build, evaluate

ROOT = Path(__file__).resolve().parents[1] / "data/case"


class RevisionTests(unittest.TestCase):
    def run_case(self, **changes):
        case = deepcopy(e._read_case(ROOT))
        for name, values in changes.items():
            data = case[name]
            (data[0] if isinstance(data, list) else data).update(values)
        with patch.object(e, "_read_case", return_value=case):
            return e.evaluate_case(ROOT)

    def test_delay(self):
        lab = next(
            v for v in build()["test_vectors"] if v["vector_id"] == "route_delay_24h"
        )
        self.assertEqual(
            e.evaluate_case(ROOT, "route_delay_24h")["available_proceeds_usd"],
            lab["expected"]["available_proceeds_usd"],
        )
        for hours, amount in [
            (11, "3000000.00"),
            (12, "2900000.00"),
            (24, "2900000.00"),
        ]:
            self.assertEqual(
                self.run_case(scenarios=dict(additional_route_delay_hours=hours))[
                    "recommended_amount_usd"
                ],
                amount,
            )

    def test_threshold(self):
        x = analyze()
        self.assertIsNone(x["max_price_decline_for_target"]["4000000"])
        self.assertEqual(
            x["required_collateral_quantity_for_target"]["3000000"], "3940267"
        )
        for q, amount in [(3940266, "2900000.00"), (3940267, "3000000.00")]:
            self.assertEqual(
                self.run_case(collateral=dict(quantity=q))["recommended_amount_usd"],
                amount,
            )
        shock = x["max_price_decline_for_target"]["3000000"]
        self.assertEqual(
            self.run_case(scenarios=dict(price_shock_pct=shock))[
                "recommended_amount_usd"
            ],
            "3000000.00",
        )

    def test_bounds(self):
        for key, value in [
            ("additional_route_delay_hours", -24),
            ("accessible_quantity_pct", 2),
            ("price_shock_pct", "NaN"),
            ("extra_execution_cost_bps", -1),
        ]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.run_case(scenarios={key: value})

    def test_ceiling_and_request(self):
        contract = dict(build(), maximum_commitment_usd="1000000")
        result = evaluate(contract, contract["defaults"])
        self.assertEqual(result["binding_cap"], "maximum_commitment")
        self.assertEqual(result["recommended_amount_usd"], "1000000.00")
        self.assertEqual(
            self.run_case(policy=dict(maximum_commitment_usd=1000000))[
                "recommended_amount_usd"
            ],
            "1000000.00",
        )
        self.assertEqual(
            self.run_case(facility=dict(requested_commitment_usd=2000000))[
                "shortfall_usd"
            ],
            "0.00",
        )

    def test_one_snapshot(self):
        with patch.object(e, "_load", wraps=e._load) as read:
            e.evaluate_all(ROOT)
            self.assertEqual(read.call_count, 9)

    def test_linked_rows(self):
        rows = load_workbook(WORKBOOK)["Scenarios"]
        for n in range(7, 13):
            self.assertTrue(rows[f"O{n}"].formula)
            self.assertTrue(rows[f"P{n}"].formula)

    def test_underwriting(self):
        from credit_risk.underwriting import compare, repayment

        x = compare(ROOT)
        self.assertEqual(x["cases"]["delay_24h"]["cash_by_deadline_usd"], "0.00")
        self.assertEqual(
            x["cases"]["delay_24h"]["available_proceeds_usd"], "3753000.00"
        )
        self.assertEqual(
            x["cases"]["joint_without_concentration_override"]["binding_cap"], "obligor"
        )
        self.assertEqual(repayment(None, [], None, None), (None, None))
        self.assertEqual(repayment(100, [0] * 12 + [-30], 10, 90), (70, -10))
        self.assertEqual(repayment(100, [0] * 13, None, 90), (100, None))

    def test_duplicate_and_freshness(self):
        fixture = e._read_case(ROOT)
        fixture["scenarios"].append(fixture["scenarios"][0])
        with self.assertRaises(ValueError):
            e._index(fixture)
        self.assertEqual(e.evaluate_case(ROOT)["quote_status"], "unverified")
        self.assertEqual(e.evaluate_case(ROOT)["funded_balance_usd"], "0.00")
