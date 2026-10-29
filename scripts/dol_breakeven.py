# -*- coding: utf-8 -*-
"""DOL, breakeven và sensitivity giá HRC (v2.2).

Mọi tham số đầu vào không có trong BCTC phải được truyền tường minh và gắn nhãn
[GIẢ ĐỊNH]. Module này không ghi vào SSOT registry.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List, Optional

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "dol_breakeven.json"


def contribution(revenue: float, variable_cost: float) -> float:
    return float(revenue) - float(variable_cost)


def degree_of_operating_leverage(revenue: float, variable_cost: float, fixed_cost: float) -> Optional[float]:
    c = contribution(revenue, variable_cost)
    ebit = c - float(fixed_cost)
    if ebit == 0:
        return None
    return c / ebit


def breakeven_revenue(fixed_cost: float, revenue: float, variable_cost: float) -> Optional[float]:
    if revenue <= 0:
        return None
    cm_ratio = contribution(revenue, variable_cost) / float(revenue)
    if cm_ratio <= 0:
        return None
    return float(fixed_cost) / cm_ratio


def hrc_sensitivity(
    revenue: float,
    variable_cost: float,
    fixed_cost: float,
    hrc_prices: List[float],
    revenue_sensitivity: float = 0.8,
    base_hrc: float = 600.0,
) -> List[Dict[str, Optional[float]]]:
    rows: List[Dict[str, Optional[float]]] = []
    for price in hrc_prices:
        rev = float(revenue) * (1.0 + revenue_sensitivity * (float(price) - base_hrc) / base_hrc)
        c = contribution(rev, variable_cost)
        rows.append(
            {
                "hrc_usd": float(price),
                "revenue": round(rev, 4),
                "contribution": round(c, 4),
                "dol": degree_of_operating_leverage(rev, variable_cost, fixed_cost),
                "ebit": round(c - float(fixed_cost), 4),
            }
        )
    return rows


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="DOL và điểm hòa vốn (scenario, không vào SSOT)")
    parser.add_argument("--revenue", type=float, required=True)
    parser.add_argument("--variable-cost", type=float, required=True)
    parser.add_argument("--fixed-cost", type=float, required=True)
    parser.add_argument("--out", default=str(OUT))
    args = parser.parse_args(argv)

    prices = [500.0, 525.0, 550.0, 575.0, 600.0, 625.0, 650.0]
    payload = {
        "assumptions": "[GIẢ ĐỊNH] revenue_sensitivity=0.8 theo giá HRC; fixed cost tách khỏi COGS theo giả định",
        "degree_of_operating_leverage": degree_of_operating_leverage(
            args.revenue, args.variable_cost, args.fixed_cost
        ),
        "breakeven_revenue": breakeven_revenue(args.fixed_cost, args.revenue, args.variable_cost),
        "hrc_sensitivity": hrc_sensitivity(
            args.revenue, args.variable_cost, args.fixed_cost, prices
        ),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] DOL/breakeven -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
