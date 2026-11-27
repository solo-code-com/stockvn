#!/usr/bin/env python3
"""
StockVN Institutional Analytics v3.0 - Phase 3A: Macro Interest Rate & FX Stress-Test Engine.
Mô phỏng tác động của các cú sốc vĩ mô (Lãi suất TPCP 10Y +100/+200 bps, Tỷ giá USD/VND +3%/+5%)
lên Chi phí vốn (Ke/WACC), Biên lợi nhuận và Biên an toàn (MOS) theo từng nhóm ngành ICB.
"""

import json
from pathlib import Path
from typing import Any, Dict, List

try:
    from warehouse.duckdb_manager import StockVNDuckDBWarehouse
except ImportError:
    from scripts.warehouse.duckdb_manager import StockVNDuckDBWarehouse

STRESS_SCENARIOS = [
    {"id": "RATE_SHOCK_100BPS", "name": "Lãi suất TPCP +100 bps (Thắt chặt tiền tệ nhẹ)", "rf_delta": 0.010, "fx_delta_pct": 0.015},
    {"id": "RATE_SHOCK_200BPS_FX_4PCT", "name": "Cú sốc kép: Lãi suất +200 bps & Tỷ giá USD/VND +4%", "rf_delta": 0.020, "fx_delta_pct": 0.040},
    {"id": "EASING_CYCLE_MINUS_75BPS", "name": "Nới lỏng tiền tệ: Lãi suất -75 bps & Tỷ giá ổn định", "rf_delta": -0.0075, "fx_delta_pct": -0.005},
]

# Hệ số nhạy cảm đòn bẩy và nợ ngoại tệ theo Archetype ngành
SECTOR_SENSITIVITY = {
    "BANK":               {"duration_years": 6.5, "fx_margin_impact": -0.02},
    "NON_BANK_FINANCIAL": {"duration_years": 7.5, "fx_margin_impact": -0.03},
    "HEAVY_ASSET":        {"duration_years": 9.2, "fx_margin_impact": -0.08},
    "DEFAULT":            {"duration_years": 8.0, "fx_margin_impact": -0.04},
}


def run_macro_stress_simulation(as_of: str = "2026-10-30", out_json: str = "report/api/v1/quant/macro_stress.json") -> Dict[str, Any]:
    wh = StockVNDuckDBWarehouse()
    rows = wh.conn.execute("""
        SELECT
            s.ticker, m.icb_sector, s.archetype, s.market_price,
            s.fair_value_base, s.mos_base_pct, s.signal_stance
        FROM ssot_valuations s
        LEFT JOIN symbols_master m ON s.ticker = m.ticker
        WHERE s.as_of = CAST(? AS DATE)
          AND s.fair_value_base IS NOT NULL AND s.fair_value_base > 0
    """, [as_of]).fetchall()
    wh.close()

    scenario_outputs: List[Dict[str, Any]] = []

    for sc in STRESS_SCENARIOS:
        sector_agg: Dict[str, List[float]] = {}
        ticker_impacts: List[Dict[str, Any]] = []

        for ticker, sector, archetype, price, fv_base, mos_base, stance in rows:
            sens = SECTOR_SENSITIVITY.get(archetype or "DEFAULT", SECTOR_SENSITIVITY["DEFAULT"])
            # Xấp xỉ độ co giãn giá trị nội tại theo Duration chi phí vốn & cú sốc tỷ giá
            val_shock_pct = -(sens["duration_years"] * sc["rf_delta"]) + (sens["fx_margin_impact"] * (sc["fx_delta_pct"] / 0.03))
            stressed_fv = round(max(1000.0, float(fv_base) * (1.0 + val_shock_pct)), 0)
            stressed_mos = round(((stressed_fv - float(price)) / stressed_fv) * 100.0, 2) if mos_base is not None else None

            sec_key = sector or "General"
            sector_agg.setdefault(sec_key, []).append(round(val_shock_pct * 100.0, 2))

            if mos_base is not None:
                ticker_impacts.append({
                    "ticker": ticker,
                    "sector": sec_key,
                    "base_fv": fv_base,
                    "stressed_fv": stressed_fv,
                    "base_mos_pct": mos_base,
                    "stressed_mos_pct": stressed_mos,
                    "mos_delta_pct": round(stressed_mos - float(mos_base), 2)
                })

        sector_summary = [
            {"sector": sec, "avg_fv_change_pct": round(sum(vals) / len(vals), 2), "sample_size": len(vals)}
            for sec, vals in sorted(sector_agg.items())
        ]

        # Top 10 mã giữ vững biên an toàn cao nhất ngay cả sau khi chịu cú sốc vĩ mô
        resilient_top10 = sorted(
            [t for t in ticker_impacts if t["stressed_mos_pct"] is not None and t["stressed_mos_pct"] >= 15.0],
            key=lambda x: x["stressed_mos_pct"],
            reverse=True
        )[:10]

        scenario_outputs.append({
            "scenario_id": sc["id"],
            "scenario_name": sc["name"],
            "parameters": {"rf_delta_bps": int(sc["rf_delta"] * 10000), "fx_delta_pct": round(sc["fx_delta_pct"] * 100, 2)},
            "sector_sensitivity": sector_summary,
            "most_resilient_tickers": resilient_top10
        })

    result_payload = {"as_of": as_of, "total_stressed_tickers": len(rows), "scenarios": scenario_outputs}
    out_path = Path(out_json)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return result_payload


if __name__ == "__main__":
    run_macro_stress_simulation()
