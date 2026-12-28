import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from credit_risk.engine import evaluate_all, evaluate_case


CASE_DIR = Path(__file__).resolve().parents[1] / "data" / "case"


class EngineTests(unittest.TestCase):
    def _modified_case(self, filename, mutate):
        temporary = tempfile.TemporaryDirectory()
        root = Path(temporary.name)
        for source in CASE_DIR.glob("*.json"):
            (root / source.name).write_bytes(source.read_bytes())
        path = root / filename
        payload = json.loads(path.read_text(encoding="utf-8"))
        mutate(payload)
        path.write_text(json.dumps(payload), encoding="utf-8")
        self.addCleanup(temporary.cleanup)
        return root

    def test_lower_price_cannot_increase_available_proceeds(self):
        base = evaluate_case(CASE_DIR, "base")
        stressed = evaluate_case(CASE_DIR, "collateral_down_30")
        self.assertLessEqual(
            Decimal(stressed["available_proceeds_usd"]),
            Decimal(base["available_proceeds_usd"]),
        )

    def test_funded_balance_above_request_fails(self):
        base = evaluate_case(CASE_DIR)
        root = self._modified_case(
            "facility.json",
            lambda facility: facility.update({"funded_exposure_usd": "7000000"}),
        )
        with self.assertRaisesRegex(ValueError, "Funded balance"):
            evaluate_case(root)

    def test_unknown_enforceability_blocks_and_grants_no_credit(self):
        root = self._modified_case(
            "collateral.json",
            lambda rows: rows[0].update({"legal_control": "unknown"}),
        )
        result = evaluate_case(root)
        self.assertEqual(result["available_proceeds_usd"], "0.00")
        self.assertEqual(result["recommended_amount_usd"], "0.00")
        self.assertIn("SIM-USDC-BASE-01:legal_control_not_enforceable", result["hard_blockers"])

    def test_covenant_headroom_distinguishes_recovery_cushion_and_decline(self):
        for scenario, cushion, headroom in (
            ("base", "820600.00", "58100.00"),
            ("collateral_down_30", "609000.00", "71500.00"),
            ("missing_ownership_evidence", "0.00", None),
        ):
            with self.subTest(scenario=scenario):
                result = evaluate_case(CASE_DIR, scenario)
                self.assertEqual(result["recommended_pro_forma_coverage_surplus_usd"], cushion)
                self.assertEqual(result["recommended_pro_forma_covenant_headroom_usd"], headroom)

    def test_declared_scenario_suite_is_complete_and_directional(self):
        results = {row["scenario_id"]: row for row in evaluate_all(CASE_DIR)}
        self.assertEqual(len(results), 11)
        self.assertEqual(results["stale_price"]["decision"], "decline")
        self.assertIn("SIM-USDC-BASE-01:price_stale", results["stale_price"]["hard_blockers"])
        self.assertEqual(results["zero_collateral"]["available_proceeds_usd"], "0.00")
        self.assertEqual(results["missing_ownership_evidence"]["decision"], "decline")
        self.assertEqual(results["borrower_cash_stress"]["recommended_amount_usd"], "2000000.00")
        self.assertEqual(results["borrower_cash_stress"]["binding_cap"], "obligor")
        self.assertEqual(results["correlated_portfolio_stress"]["recommended_amount_usd"], "1000000.00")
        self.assertEqual(results["correlated_portfolio_stress"]["binding_cap"], "concentration")
        self.assertLess(
            Decimal(results["canonical_withdrawal_168h"]["available_proceeds_usd"]),
            Decimal(results["route_delay_24h"]["available_proceeds_usd"]),
        )

    def test_decision_record_contract_is_complete_and_traced(self):
        result = evaluate_case(CASE_DIR, "base")
        required = {
            "illustrative_rating", "rating_rationale", "reversal_trigger",
            "source_coverage_rate", "source_coverage_scope", "preparer",
            "review_status", "calculation_trace", "condition_register",
            "outstanding_blocking_conditions", "funding_gate_status",
            "rating_score", "rating_factors", "rating_scale", "rating_method_limit",
            "exposure_basis", "recommended_pro_forma_exposure_usd",
            "recommended_pro_forma_coverage_surplus_usd",
        }
        self.assertTrue(required.issubset(result))
        self.assertEqual(result["source_coverage_rate"], "1.0")
        self.assertEqual(
            result["calculation_trace"]["rounded_recommended_amount_usd"],
            result["recommended_amount_usd"],
        )
        self.assertIn("independent practitioner review outstanding", result["review_status"])
        self.assertEqual(result["rating_score"], "3.10")
        self.assertEqual(result["illustrative_rating"], "3 / Watchful")
        self.assertEqual(len(result["rating_factors"]), 5)
        self.assertEqual(result["exposure_usd"], "5050000.00")
        self.assertEqual(result["shortfall_usd"], "1179400.00")
        self.assertEqual(result["recommended_pro_forma_exposure_usd"], "3050000.00")
        self.assertEqual(result["recommended_pro_forma_coverage_surplus_usd"], "820600.00")
        self.assertIn("requested fully drawn recovery case", result["exposure_basis"])

    def test_declined_case_has_no_recommended_pro_forma_exposure(self):
        result = evaluate_case(CASE_DIR, "route_failure")
        self.assertEqual(result["decision"], "decline")
        self.assertEqual(result["recommended_pro_forma_exposure_usd"], "0.00")
        self.assertEqual(result["recommended_pro_forma_coverage_surplus_usd"], "0.00")

    def test_worsening_a_rating_factor_cannot_improve_score(self):
        base = evaluate_case(CASE_DIR, "base")
        root = self._modified_case(
            "rating.json",
            lambda rating: rating["factors"][0].update({"score": "2"}),
        )
        worsened = evaluate_case(root, "base")
        self.assertGreaterEqual(Decimal(worsened["rating_score"]), Decimal(base["rating_score"]))

    def test_conditional_approval_is_not_cleared_to_fund(self):
        result = evaluate_case(CASE_DIR, "base")
        self.assertEqual(result["decision"], "approve_reduced")
        self.assertEqual(result["funding_gate_status"], "blocked_pending_conditions")
        self.assertEqual(len(result["condition_register"]), 9)
        self.assertEqual(len(result["outstanding_blocking_conditions"]), 9)
        root = self._modified_case(
            "conditions.json",
            lambda rows: [row.update({"evidence_status": "verified", "expires_on": "2099-01-01"}) for row in rows],
        )
        self.assertEqual(evaluate_case(root)["drawable_usd"], "0.00")
        conditions = json.loads((root/"conditions.json").read_text())
        for row in conditions:
            row.update(document_id="SIM-"+row["condition_id"], verifier="SIM-TEST",
                       lot_id="SIM-USDC-BASE-01", account="SIM-CUSTODY-01")
        (root/"conditions.json").write_text(json.dumps(conditions))
        lots = json.loads((root/"collateral.json").read_text())
        for day, account in [("2026-12-27","SIM-CUSTODY-01"), ("2026-12-28","SIM-WRONG")]:
            lots[0].update(quote_date=day, quote_reference="SIM-PRICE", account=account)
            (root/"collateral.json").write_text(json.dumps(lots))
            self.assertEqual(evaluate_case(root)["drawable_usd"], "0.00")
        lots[0]["account"]="SIM-CUSTODY-01"
        (root/"collateral.json").write_text(json.dumps(lots))
        cleared = evaluate_case(root, "base")
        self.assertEqual(cleared["funding_gate_status"], "cleared_to_fund")
        self.assertEqual(cleared["outstanding_blocking_conditions"], [])

        self.assertEqual(cleared["drawable_usd"], "3000000.00")
        self.assertEqual(evaluate_case(root, "route_failure")["drawable_usd"], "0.00")

    def test_each_hard_condition_fails_closed(self):
        from datetime import date
        from credit_risk.engine import funding_blockers
        rows = json.loads((CASE_DIR / "conditions.json").read_text())
        for row in rows:
            row.update(evidence_status="verified", expires_on="2027-01-01")
        today = date(2026, 12, 28)
        self.assertFalse(funding_blockers(rows, today))
        for i, row in enumerate(rows):
            others = rows[:i] + rows[i+1:]
            for change in (None, {"blocking": False}, {"evidence_status": "outstanding"},
                           {"expires_on": None}, {"expires_on": "invalid"},
                           {"expires_on": "2026-12-27"}, {"expires_on": "2026-12-28"}):
                with self.subTest(condition=row["condition_id"], change=change):
                    trial = others if change is None else others + [row | change]
                    self.assertEqual(funding_blockers(trial, today), [row["condition_id"]])
            self.assertTrue(funding_blockers(rows + [row], today))

    def test_headroom_and_joint_stress(self):
        for cost, limit in [(78100, "3000000.00"), (78101, "2900000.00")]:
            root = self._modified_case("collateral.json",
                lambda lots: lots[0].update(fixed_cost_usd=str(cost)))
            self.assertEqual(evaluate_case(root)["recommended_amount_usd"], limit)
        joint = evaluate_case(CASE_DIR, "correlated_portfolio_stress")
        self.assertEqual(joint["binding_cap"], "concentration")
        self.assertEqual(joint["collateral_lots"][0]["effective_delay_hours"], "26")
        self.assertEqual(joint["shortfall_usd"], "2389000.00")
        self.assertEqual(joint["drawable_usd"], "0.00")

    def test_route_delay_reduces_only_matching_route_proceeds(self):
        base = evaluate_case(CASE_DIR, "base")
        delayed = evaluate_case(CASE_DIR, "route_delay_24h")
        self.assertLess(
            Decimal(delayed["available_proceeds_usd"]),
            Decimal(base["available_proceeds_usd"]),
        )
        self.assertEqual(delayed["collateral_lots"][0]["effective_delay_hours"], "26")

    def test_tighter_concentration_limit_cannot_raise_recommendation(self):
        base = evaluate_case(CASE_DIR)
        root = self._modified_case(
            "policy.json",
            lambda policy: policy.update({"collateral_asset_concentration_limit": "0.25"}),
        )
        tighter = evaluate_case(root)
        self.assertLessEqual(
            Decimal(tighter["recommended_amount_usd"]),
            Decimal(base["recommended_amount_usd"]),
        )
        self.assertEqual(tighter["caps_usd"]["concentration"], "0.00")

    def test_collateral_cap_keeps_pro_forma_exposure_within_proceeds(self):
        root = self._modified_case(
            "scenarios.json",
            lambda rows: rows[0].update({"accessible_quantity_pct": "0.0385"}),
        )
        result = evaluate_case(root, "base")
        available = Decimal(result["available_proceeds_usd"])
        pro_forma = Decimal(result["recommended_pro_forma_exposure_usd"])
        self.assertLessEqual(pro_forma * Decimal("1.25"), available)
        self.assertEqual(Decimal(result["recommended_pro_forma_coverage_surplus_usd"]), available - pro_forma)

    def test_unknown_scenario_key_is_rejected(self):
        root = self._modified_case(
            "scenarios.json",
            lambda rows: rows[0].update({"price_shock": "0.9"}),
        )
        with self.assertRaisesRegex(ValueError, "price_shock"):
            evaluate_case(root, "base")

    def test_request_below_every_cap_binds_as_requested(self):
        root = self._modified_case(
            "facility.json",
            lambda facility: facility.update({"requested_commitment_usd": "1000000"}),
        )
        result = evaluate_case(root, "base")
        self.assertEqual(result["recommended_amount_usd"], "1000000.00")
        self.assertEqual(result["binding_cap"], "requested")

    def test_route_failure_is_a_hard_blocker(self):
        result = evaluate_case(CASE_DIR, "route_failure")
        self.assertEqual(result["decision"], "decline")
        self.assertIn("SIM-USDC-BASE-01:repayment_route_unavailable", result["hard_blockers"])


if __name__ == "__main__":
    unittest.main()
