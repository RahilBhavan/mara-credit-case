"""Synthetic offers, liquidity timing and coverage tests. Never infer missing financials."""

from decimal import Decimal as D, ROUND_CEILING
from .engine import _evaluate, _index, _read_case
from pathlib import Path


def compare(case_dir):
    case = _read_case(Path(case_dir))
    scenarios = _index(case)

    def stress(**kwargs):
        return _evaluate(case, {**scenarios["base"], **kwargs}, "sensitivity")

    base = stress()
    pledge = case["collateral"][0]
    unit = (D(base["available_proceeds_usd"]) + D(pledge["fixed_cost_usd"])) / D(
        pledge["quantity"]
    )
    target = D(base["recommended_amount_usd"])
    sale = ((target + D(pledge["fixed_cost_usd"])) / unit).quantize(
        D(1), rounding=ROUND_CEILING
    )
    joint = scenarios["correlated_portfolio_stress"].copy()
    del joint["scenario_id"], joint["concentration_cap_usd_override"]
    no_override = stress(**joint)
    tests = {
        "base": base,
        "delay_11h": stress(additional_route_delay_hours="11"),
        "delay_12h": stress(additional_route_delay_hours="12"),
        "delay_24h": stress(additional_route_delay_hours="24"),
        "at_par_delay_24h": stress(
            additional_route_delay_hours="24", price_shock_pct="0"
        ),
        "depth_75pct": stress(accessible_quantity_pct="0.75"),
        "joint_without_concentration_override": no_override,
    }
    keys = (
        "recommended_amount_usd",
        "binding_cap",
        "available_proceeds_usd",
        "cash_by_deadline_usd",
        "full_request_gap_at_deadline_usd",
        "scenario_drivers",
    )
    return {
        "basis": "Synthetic sensitivities. Whole USDC sale at the base stressed price and costs. No live bid.",
        "repayment_status": "unknown",
        "cash_low_13_weeks_usd": None,
        "month_12_cash_after_bullet_usd": None,
        "missing": [
            "borrowing-entity cash map",
            "weekly flows",
            "debt service",
            "pricing and utilization",
            "executable depth",
            "bank receipt",
        ],
        "sale_quantity_usdc": int(sale),
        "unpledged_after_sale_usdc": int(D(pledge["quantity"]) - sale),
        "deadline_hours": base["cash_deadline_hours"],
        "cases": {k: {field: v[field] for field in keys} for k, v in tests.items()},
    }


def repayment(opening, weekly_net, later_net, debt_due):
    """Weekly flows cover weeks 1–13. Later flows cover the remaining tenor before the bullet."""
    if opening is None or len(weekly_net) != 13 or any(v is None for v in weekly_net):
        return None, None
    cash = low = D(opening)
    for net in weekly_net:
        cash += D(net)
        low = min(low, cash)
    return low, None if later_net is None or debt_due is None else cash + D(
        later_net
    ) - D(debt_due)
