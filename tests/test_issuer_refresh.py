"""The shipped documents must agree with the filing and with the liquidity bridge."""

import csv
import json
import unittest
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]


def pdf_text(name: str) -> str:
    return " ".join(" ".join(page.extract_text() for page in PdfReader(ROOT / "outputs" / name).pages).split())


class IssuerRefreshTests(unittest.TestCase):
    def test_committee_packet_shows_the_sign_of_the_after_put_residual(self):
        liquidity = json.loads((ROOT / "artifacts/liquidity-analysis.json").read_text(encoding="utf-8"))
        before = Decimal(liquidity["residual_before_potential_put_usd"])
        after = Decimal(liquidity["residual_after_potential_put_usd"])

        def shown(value):
            millions = (abs(value) / 1_000_000).quantize(Decimal("0.01"), ROUND_HALF_UP)
            return f"{'negative ' if value < 0 else ''}${millions}m"

        self.assertIn(f"{shown(before)} before and {shown(after)} after the potential holder put", pdf_text("committee-packet.pdf"))

    def test_loan_repayment_is_attributed_to_bitcoin_sales(self):
        with (ROOT / "artifacts/issuer-fact-ledger.csv").open(newline="", encoding="utf-8") as handle:
            facts = {row["metric"]: Decimal(row["filing_value"]) for row in csv.DictReader(handle)}
        self.assertEqual(facts["bitcoin_sold_after_quarter_end"], Decimal("13597"))
        self.assertEqual(facts["bitcoin_collateralized_loans_repaid_after_quarter_end_usd"], Decimal("750000000"))
        documents = {name: " ".join((ROOT / name).read_text(encoding="utf-8").split()) for name in ("README.md", "artifacts/credit-memo.md")}
        documents.update({name: pdf_text(name) for name in ("credit-memo.pdf", "committee-packet.pdf")})
        for name, text in documents.items():
            with self.subTest(document=name):
                self.assertIn("13,597 bitcoin", text)
                self.assertIn("Long Ridge", text)
                self.assertIn("November 27, 2026", text)
                self.assertNotIn("pending Long Ridge", text)
                self.assertNotRegex(text, r"does not (say|state) how it was funded")

    def test_no_pdf_is_dated_before_the_information_it_reports(self):
        for name in ("credit-memo.pdf", "opposing-memo.pdf", "reviewer-brief.pdf", "committee-packet.pdf"):
            with self.subTest(document=name):
                self.assertNotIn("September 20, 2026", pdf_text(name))


if __name__ == "__main__":
    unittest.main()
