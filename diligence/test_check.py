"""Synthetic boundary tests only."""

import unittest

from check import ACCOUNT, LOT, blank, instant, screen

NOW = instant("2026-12-28T12:00:00Z")


class Checks(unittest.TestCase):
    def setUp(self):
        self.d = blank()
        self.d.update(opening_cash_before_draw=0, opening_reference="SIM")
        for r in self.d["flows"].values():
            r.update(
                receipts=0,
                operating_uses=0,
                scheduled_debt=0,
                interest_and_fees=0,
                reference="SIM",
            )
        self.d["quote"].update(
            lot=LOT,
            account=ACCOUNT,
            asset="USDC",
            network="Base",
            currency="USD",
            firm=True,
            quantity=4000000,
            net_bank_usd=3812500,
            observed_at=NOW.isoformat(),
            expires_at="2026-12-28T12:01:00Z",
            bank_by="2026-12-29T12:00:00Z",
            reference="SIM",
        )
        self.d["route_test"].update(
            lot=LOT,
            account=ACCOUNT,
            quantity=4000000,
            started_at="2026-12-27T12:00:00Z",
            credited_at=NOW.isoformat(),
            bank_reference="SIM",
            credited_usd=3812500,
        )
        for row in self.d["overlap"].values():
            row.update(
                existing=5600000,
                portfolio=20000000,
                cap_fraction=".40",
                reference="SIM",
            )

    def test_never_unlock(self):
        self.assertEqual(screen(blank(), NOW)["decision"], "hold")
        out = screen(self.d, NOW)
        self.assertEqual(out["decision"], "manual review only")
        self.assertEqual(out["drawable_usd"], 0)
        self.assertEqual(out["checks"]["repayment"]["after_bullet"], 0)

    def test_cash(self):
        f = self.d["flows"]
        f["week_1"]["operating_uses"] = 3000001
        f["week_2"]["receipts"] = 3000001
        self.assertEqual(screen(self.d, NOW)["checks"]["repayment"]["low_13_weeks"], -1)
        self.assertEqual(screen(self.d, NOW)["decision"], "hold")
        f["week_1"]["operating_uses"] = 3000000
        f["month_12"]["interest_and_fees"] = 2
        self.assertEqual(screen(self.d, NOW)["checks"]["repayment"]["after_bullet"], -1)
        for bad in [None, "NaN", "-1", "0.001", True]:
            f["month_12"]["interest_and_fees"] = bad
            self.assertEqual(screen(self.d, NOW)["decision"], "hold")

    def test_dates_and_amounts(self):
        for key, changes in [
            (
                "quote",
                {
                    "firm": False,
                    "quantity": 3999999,
                    "net_bank_usd": "3812499.99",
                    "reference": " ",
                    "network": "other",
                    "account": "x",
                    "expires_at": NOW.isoformat(),
                    "observed_at": "2026-12-28T12:00:01Z",
                    "bank_by": "2026-12-29T12:00:01Z",
                },
            ),
            (
                "route_test",
                {
                    "lot": "x",
                    "bank_reference": "",
                    "credited_usd": 3812499,
                    "credited_at": "2026-12-28T12:00:01Z",
                    "started_at": "2026-12-27T11:59:59Z",
                },
            ),
        ]:
            for field, v in changes.items():
                with self.subTest(field=field):
                    data = {**self.d, key: {**self.d[key], field: v}}
                    self.assertEqual(screen(data, NOW)["decision"], "hold")

    def test_overlap(self):
        for name, row in self.d["overlap"].items():
            row["existing"] = 6200001
            self.assertFalse(screen(self.d, NOW)["checks"][name]["passes"])
            row["existing"] = 6200000
            self.assertTrue(screen(self.d, NOW)["checks"][name]["passes"])


if __name__ == "__main__":
    unittest.main()
