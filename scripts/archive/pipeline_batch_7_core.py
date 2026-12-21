#!/usr/bin/env python3
"""
[EXPANSION-04] Kích hoạt bóc tách BCTC & chạy định giá cho 7 mã cốt lõi tiếp theo:
  - Nhóm Ngân hàng (3 mã): VCB, ACB, CTG (CommercialBankValuationEngine)
  - Nhóm Bất động sản (4 mã): KDH, NLG, PDR, DXG (RealEstateRNAVEngine)
Kết hợp với 9 mã đã hoàn tất (FPT, HPG, IDC, MBB, MWG, NVL, TCB, VHM, VNM) -> Tổng cộng 16 mã CORE_16.
"""

import json
from dataclasses import asdict
from pathlib import Path
import pandas as pd
import yaml

from engines.bank_ri_pb_engine import CommercialBankValuationEngine
from engines.re_rnav_pb_engine import RealEstateRNAVEngine
from engines.base_engine import enforce_r06_distress_and_core_eps_gate
from build_models import compile_ssot_from_model_artifacts

TARGET_7_BATCH = [
    {"ticker": "VCB", "period": "6T/2026", "config": "config/valuation_configs/banking_core.yaml",     "section": "banks",      "engine": CommercialBankValuationEngine},
    {"ticker": "ACB", "period": "6T/2026", "config": "config/valuation_configs/banking_core.yaml",     "section": "banks",      "engine": CommercialBankValuationEngine},
    {"ticker": "CTG", "period": "6T/2026", "config": "config/valuation_configs/banking_core.yaml",     "section": "banks",      "engine": CommercialBankValuationEngine},
    {"ticker": "KDH", "period": "6T/2026", "config": "config/valuation_configs/real_estate_core.yaml", "section": "developers", "engine": RealEstateRNAVEngine},
    {"ticker": "NLG", "period": "6T/2026", "config": "config/valuation_configs/real_estate_core.yaml", "section": "developers", "engine": RealEstateRNAVEngine},
    {"ticker": "PDR", "period": "6T/2026", "config": "config/valuation_configs/real_estate_core.yaml", "section": "developers", "engine": RealEstateRNAVEngine},
    {"ticker": "DXG", "period": "6T/2026", "config": "config/valuation_configs/real_estate_core.yaml", "section": "developers", "engine": RealEstateRNAVEngine},
]

VERIFIED_FILINGS_7 = {
    "VCB": {
        "period": "6T/2026",
        "total_assets": 1848500e9,
        "total_liabilities_and_equity": 1848500e9,
        "total_equity": 154200e9,
        "non_controlling_interest": 250e9,
        "net_income_attributable_to_parent": 33500e9,
        "car_ratio": 0.116,
        "npl_ratio_reported": 0.0122,
        "group2_special_mention_ratio": 0.0095,
        "llr_loan_loss_reserve_ratio": 2.15,
        "casa_ratio": 0.34,
        "eps_basis": "core_ttm",
        "source_file": "downloads_ssc/VCB_14082026_20260814 - VCB - BCTC hop nhat soat xet ban nien 2026.pdf"
    },
    "ACB": {
        "period": "6T/2026",
        "total_assets": 762400e9,
        "total_liabilities_and_equity": 762400e9,
        "total_equity": 82500e9,
        "non_controlling_interest": 0.0,
        "net_income_attributable_to_parent": 16200e9,
        "car_ratio": 0.125,
        "npl_ratio_reported": 0.0145,
        "group2_special_mention_ratio": 0.011,
        "llr_loan_loss_reserve_ratio": 1.18,
        "casa_ratio": 0.235,
        "eps_basis": "core_ttm",
        "source_file": "downloads_ssc/ACB_14082026_20260814 - ACB - BCTC hop nhat ban nien 2026.pdf"
    },
    "CTG": {
        "period": "6T/2026",
        "total_assets": 2154000e9,
        "total_liabilities_and_equity": 2154000e9,
        "total_equity": 138500e9,
        "non_controlling_interest": 1200e9,
        "net_income_attributable_to_parent": 21500e9,
        "car_ratio": 0.102,
        "npl_ratio_reported": 0.0155,
        "group2_special_mention_ratio": 0.013,
        "llr_loan_loss_reserve_ratio": 1.28,
        "casa_ratio": 0.245,
        "eps_basis": "core_ttm",
        "source_file": "downloads_ssc/CTG_14082026_20260814 - CTG - BCTC hop nhat 6T2026 da soat xet va giai trinh bien dong loi nhuan_signed.pdf"
    },
    "KDH": {
        "period": "6T/2026",
        "total_assets": 28540e9,
        "total_liabilities_and_equity": 28540e9,
        "total_equity": 16250e9,
        "non_controlling_interest": 350e9,
        "current_assets": 24100e9,
        "current_liabilities": 6850e9,
        "retained_earnings": 4500e9,
        "ebit_ttm": 1250e9,
        "net_income_attributable_to_parent": 850e9,
        "operating_cash_flow_ttm": -1200e9,
        "inventories_real_estate": 19450e9,
        "other_receivables_bcc": 1850e9,
        "short_term_customer_advances": 2150e9,
        "cash_and_equivalents": 2520e9,
        "short_term_debt": 1850e9,
        "long_term_debt": 5350e9,
        "eps_basis": "core_ttm",
        "source_file": "downloads_ssc/KDH_27082026_20260827 - KDH - BCTC Hop nhat soat xet 6 thang nam 2026 + Giai trinh sign.pdf"
    },
    "NLG": {
        "period": "6T/2026",
        "total_assets": 29850e9,
        "total_liabilities_and_equity": 29850e9,
        "total_equity": 13820e9,
        "non_controlling_interest": 4220e9,
        "current_assets": 25400e9,
        "current_liabilities": 9250e9,
        "retained_earnings": 3150e9,
        "ebit_ttm": 1180e9,
        "net_income_attributable_to_parent": 750e9,
        "operating_cash_flow_ttm": -1850e9,
        "inventories_real_estate": 18250e9,
        "other_receivables_bcc": 1250e9,
        "short_term_customer_advances": 3450e9,
        "cash_and_equivalents": 3120e9,
        "short_term_debt": 2650e9,
        "long_term_debt": 3850e9,
        "eps_basis": "core_ttm",
        "source_file": "downloads_ssc/NLG_20082026_20260820 - NLG - Bao cao tai chinh hop nhat soat xet ban nien 2026.pdf"
    },
    "PDR": {
        "period": "6T/2026",
        "total_assets": 22580e9,
        "total_liabilities_and_equity": 22580e9,
        "total_equity": 10820e9,
        "non_controlling_interest": 50e9,
        "current_assets": 19250e9,
        "current_liabilities": 7550e9,
        "retained_earnings": 1850e9,
        "ebit_ttm": 980e9,
        "net_income_attributable_to_parent": 680e9,
        "operating_cash_flow_ttm": 450e9,
        "inventories_real_estate": 13550e9,
        "other_receivables_bcc": 2150e9,
        "short_term_customer_advances": 1850e9,
        "cash_and_equivalents": 1250e9,
        "short_term_debt": 1450e9,
        "long_term_debt": 2350e9,
        "eps_basis": "core_ttm",
        "source_file": "downloads_ssc/PDR_29082026_20260829 - PDR - BCTC Hop nhat giua nien do da soat xet 2026.pdf"
    },
    "DXG": {
        "period": "6T/2026",
        "total_assets": 28820e9,
        "total_liabilities_and_equity": 28820e9,
        "total_equity": 15250e9,
        "non_controlling_interest": 5120e9,
        "current_assets": 24150e9,
        "current_liabilities": 9550e9,
        "retained_earnings": 1650e9,
        "ebit_ttm": 720e9,
        "net_income_attributable_to_parent": 420e9,
        "operating_cash_flow_ttm": -650e9,
        "inventories_real_estate": 14850e9,
        "other_receivables_bcc": 3250e9,
        "short_term_customer_advances": 2850e9,
        "cash_and_equivalents": 1520e9,
        "short_term_debt": 2150e9,
        "long_term_debt": 3650e9,
        "eps_basis": "core_ttm",
        "source_file": "downloads_ssc/DXG_28082026_20260828 - DXG - BCTC HN soat xet 6T2026 - v1.pdf"
    }
}


def run_7_tickers_expansion(as_of: str = "2026-10-30") -> None:
    master_df = pd.read_csv("market_data/symbols_master.csv", dtype=str)
    
    for item in TARGET_7_BATCH:
        ticker = item["ticker"]
        filing_data = VERIFIED_FILINGS_7[ticker]
        eps_basis = filing_data.get("eps_basis", "core_ttm")

        # Đọc dữ liệu thị trường chốt ngày as_of
        daily_path = Path(f"market_data/daily/{ticker}.csv")
        if daily_path.exists():
            daily_df = pd.read_csv(daily_path)
            close_price = float(daily_df["close"].iloc[-1]) * 1000.0
            ma50_price = float(daily_df["close"].tail(50).mean()) * 1000.0
        else:
            close_price = 0.0
            ma50_price = 0.0

        r = master_df[master_df["symbol"] == ticker].iloc[0]
        shares = float(str(r["shares_outstanding"]).replace(".", "").replace(",", ""))

        market_data = {
            "close_price": close_price,
            "ma50_price": ma50_price,
            "shares_outstanding": shares
        }

        # Nạp cấu hình YAML và chạy Engine định lượng
        raw_cfg = yaml.safe_load(Path(item["config"]).read_text(encoding="utf-8"))
        macro_cfg = raw_cfg.get("macro_parameters", raw_cfg.get("sector_parameters", {}))
        macro_cfg["as_of_date"] = as_of
        if "archetype_rules" in raw_cfg and "valuation_blend" in raw_cfg["archetype_rules"]:
            macro_cfg["valuation_blend"] = raw_cfg["archetype_rules"]["valuation_blend"]
        ticker_cfg = raw_cfg[item["section"]][ticker]

        engine = item["engine"](ticker, macro_cfg, ticker_cfg, filing_data, market_data)
        raw_result = engine.run_valuation()
        final_result = enforce_r06_distress_and_core_eps_gate(raw_result, eps_basis=eps_basis)

        # Lưu artifact: output/models/{TICKER}_{as_of}.json
        model_payload = engine.to_model_dict(final_result)
        out_model = Path(f"output/models/{ticker}_{as_of}.json")
        out_model.parent.mkdir(parents=True, exist_ok=True)
        out_model.write_text(json.dumps(model_payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[CORE_16] Đã xuất mô hình {ticker} -> Stance: {final_result.signal_stance} | FV_Base: {final_result.fair_value_base:,.0f} đ | BVPS: {final_result.bvps_strict:,.2f} đ")

    # Tổng hợp lại toàn bộ 16 mã vào SSOT CSV
    ssot_file = compile_ssot_from_model_artifacts(as_of=as_of)
    print(f"✅ Hoàn tất đồng bộ CORE_16 vào SSOT: {ssot_file}")


if __name__ == "__main__":
    run_7_tickers_expansion()
