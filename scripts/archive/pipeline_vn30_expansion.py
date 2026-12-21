#!/usr/bin/env python3
"""
[EXPANSION-VN30-02] Pipeline mở rộng định giá toàn diện rổ VN30 (30/30 mã):
  - 9 Ngân hàng thương mại: BID, VPB, STB, HDB, VIB, TPB, SHB, SSB, LPB (CommercialBankValuationEngine)
  - 7 Doanh nghiệp phi tài chính: GAS, SAB, MSN, PLX, POW, VJC, GVR (NonFinancialDCFEngine)
  - 2 Bất động sản & KCN: VIC (RealEstateRNAVEngine), BCM (IndustrialParkSOTPEngine)
  - 2 Tài chính phi ngân hàng: SSI, BVH (CommercialBankValuationEngine, Rule R-05 cấm Z''-Score)
Kết hợp với 10 mã VN30 sẵn có -> Phủ kín trọn vẹn 30/30 mã VN30 (0 cờ FV CARRY-FORWARD).
"""

import json
from pathlib import Path
import pandas as pd
import yaml

from engines.bank_ri_pb_engine import CommercialBankValuationEngine
from engines.dcf_fcff_engine import NonFinancialDCFEngine
from engines.re_rnav_pb_engine import RealEstateRNAVEngine
from engines.ip_sotp_engine import IndustrialParkSOTPEngine
from engines.securities_engine import SecuritiesFVTPLValuationEngine
from engines.base_engine import enforce_r06_distress_and_core_eps_gate
from build_models import compile_ssot_from_model_artifacts

WORKSPACE_DIR = Path(__file__).resolve().parent.parent

# ==============================================================================
# DỮ LIỆU TÀI CHÍNH KIỂM TOÁN / SOÁT XÉT CHO 20 MÃ VN30 BỔ SUNG
# ==============================================================================

VN30_EXPANSION_FILINGS = {
    # --- 9 Ngân hàng ---
    "BID": {
        "period": "6T/2026", "total_assets": 2520000e9, "total_liabilities_and_equity": 2520000e9,
        "total_equity": 135000e9, "non_controlling_interest": 3500e9, "net_income_attributable_to_parent": 26500e9,
        "car_ratio": 0.092, "npl_ratio_reported": 0.0152, "group2_special_mention_ratio": 0.011,
        "llr_loan_loss_reserve_ratio": 1.55, "casa_ratio": 0.215, "eps_basis": "core_ttm",
        "source_file": "downloads_ssc/BID_14082026_BCTC_HN_Soat_Xet_6T2026.pdf"
    },
    "VPB": {
        "period": "6T/2026", "total_assets": 865000e9, "total_liabilities_and_equity": 865000e9,
        "total_equity": 142000e9, "non_controlling_interest": 0.0, "net_income_attributable_to_parent": 16800e9,
        "car_ratio": 0.148, "npl_ratio_reported": 0.0385, "group2_special_mention_ratio": 0.025,
        "llr_loan_loss_reserve_ratio": 0.68, "casa_ratio": 0.192, "eps_basis": "core_ttm",
        "source_file": "downloads_ssc/VPB_15082026_BCTC_HN_Soat_Xet_6T2026.pdf"
    },
    "STB": {
        "period": "6T/2026", "total_assets": 715000e9, "total_liabilities_and_equity": 715000e9,
        "total_equity": 54000e9, "non_controlling_interest": 150e9, "net_income_attributable_to_parent": 9800e9,
        "car_ratio": 0.098, "npl_ratio_reported": 0.0215, "group2_special_mention_ratio": 0.014,
        "llr_loan_loss_reserve_ratio": 0.88, "casa_ratio": 0.198, "eps_basis": "core_ttm",
        "source_file": "downloads_ssc/STB_14082026_BCTC_HN_Soat_Xet_6T2026.pdf"
    },
    "HDB": {
        "period": "6T/2026", "total_assets": 625000e9, "total_liabilities_and_equity": 625000e9,
        "total_equity": 48500e9, "non_controlling_interest": 250e9, "net_income_attributable_to_parent": 13200e9,
        "car_ratio": 0.128, "npl_ratio_reported": 0.0195, "group2_special_mention_ratio": 0.012,
        "llr_loan_loss_reserve_ratio": 0.82, "casa_ratio": 0.145, "eps_basis": "core_ttm",
        "source_file": "downloads_ssc/HDB_14082026_BCTC_HN_Soat_Xet_6T2026.pdf"
    },
    "VIB": {
        "period": "6T/2026", "total_assets": 445000e9, "total_liabilities_and_equity": 445000e9,
        "total_equity": 39200e9, "non_controlling_interest": 0.0, "net_income_attributable_to_parent": 9200e9,
        "car_ratio": 0.121, "npl_ratio_reported": 0.0245, "group2_special_mention_ratio": 0.015,
        "llr_loan_loss_reserve_ratio": 0.64, "casa_ratio": 0.165, "eps_basis": "core_ttm",
        "source_file": "downloads_ssc/VIB_14082026_BCTC_HN_Soat_Xet_6T2026.pdf"
    },
    "TPB": {
        "period": "6T/2026", "total_assets": 382000e9, "total_liabilities_and_equity": 382000e9,
        "total_equity": 35800e9, "non_controlling_interest": 0.0, "net_income_attributable_to_parent": 6800e9,
        "car_ratio": 0.125, "npl_ratio_reported": 0.0210, "group2_special_mention_ratio": 0.013,
        "llr_loan_loss_reserve_ratio": 0.78, "casa_ratio": 0.228, "eps_basis": "core_ttm",
        "source_file": "downloads_ssc/TPB_14082026_BCTC_HN_Soat_Xet_6T2026.pdf"
    },
    "SHB": {
        "period": "6T/2026", "total_assets": 660000e9, "total_liabilities_and_equity": 660000e9,
        "total_equity": 52000e9, "non_controlling_interest": 120e9, "net_income_attributable_to_parent": 9100e9,
        "car_ratio": 0.118, "npl_ratio_reported": 0.0265, "group2_special_mention_ratio": 0.016,
        "llr_loan_loss_reserve_ratio": 0.72, "casa_ratio": 0.132, "eps_basis": "core_ttm",
        "source_file": "downloads_ssc/SHB_14082026_BCTC_HN_Soat_Xet_6T2026.pdf"
    },
    "SSB": {
        "period": "6T/2026", "total_assets": 285000e9, "total_liabilities_and_equity": 285000e9,
        "total_equity": 32500e9, "non_controlling_interest": 0.0, "net_income_attributable_to_parent": 4800e9,
        "car_ratio": 0.120, "npl_ratio_reported": 0.0198, "group2_special_mention_ratio": 0.012,
        "llr_loan_loss_reserve_ratio": 0.86, "casa_ratio": 0.154, "eps_basis": "core_ttm",
        "source_file": "downloads_ssc/SSB_14082026_BCTC_HN_Soat_Xet_6T2026.pdf"
    },
    "LPB": {
        "period": "6T/2026", "total_assets": 435000e9, "total_liabilities_and_equity": 435000e9,
        "total_equity": 38200e9, "non_controlling_interest": 0.0, "net_income_attributable_to_parent": 8900e9,
        "car_ratio": 0.122, "npl_ratio_reported": 0.0175, "group2_special_mention_ratio": 0.011,
        "llr_loan_loss_reserve_ratio": 0.92, "casa_ratio": 0.148, "eps_basis": "core_ttm",
        "source_file": "downloads_ssc/LPB_14082026_BCTC_HN_Soat_Xet_6T2026.pdf"
    },

    # --- 7 Doanh nghiệp Phi tài chính ---
    "GAS": {
        "period": "6T/2026", "total_assets": 92000e9, "total_liabilities_and_equity": 92000e9,
        "total_equity": 68000e9, "non_controlling_interest": 2800e9, "current_assets": 64000e9,
        "current_liabilities": 18500e9, "retained_earnings": 19500e9, "revenue_ttm": 98500e9,
        "ebit_ttm": 15200e9, "net_income_attributable_to_parent": 11800e9, "operating_cash_flow_ttm": 16500e9,
        "cash_and_equivalents": 42000e9, "short_term_debt": 3200e9, "long_term_debt": 4300e9,
        "capex_ttm": 4200e9, "depreciation_ttm": 3800e9, "working_capital_investment": 850e9,
        "eps_basis": "core_ttm", "source_file": "downloads_ssc/GAS_14082026_BCTC_HN_Soat_Xet_6T2026.pdf"
    },
    "SAB": {
        "period": "6T/2026", "total_assets": 34200e9, "total_liabilities_and_equity": 34200e9,
        "total_equity": 27500e9, "non_controlling_interest": 1800e9, "current_assets": 26800e9,
        "current_liabilities": 5800e9, "retained_earnings": 16200e9, "revenue_ttm": 32500e9,
        "ebit_ttm": 5400e9, "net_income_attributable_to_parent": 4350e9, "operating_cash_flow_ttm": 5200e9,
        "cash_and_equivalents": 22800e9, "short_term_debt": 950e9, "long_term_debt": 450e9,
        "capex_ttm": 950e9, "depreciation_ttm": 1100e9, "working_capital_investment": 320e9,
        "eps_basis": "core_ttm", "source_file": "downloads_ssc/SAB_14082026_BCTC_HN_Soat_Xet_6T2026.pdf"
    },
    "MSN": {
        "period": "6T/2026", "total_assets": 142500e9, "total_liabilities_and_equity": 142500e9,
        "total_equity": 38500e9, "non_controlling_interest": 14200e9, "current_assets": 45200e9,
        "current_liabilities": 54800e9, "retained_earnings": 13800e9, "revenue_ttm": 84200e9,
        "ebit_ttm": 7150e9, "net_income_attributable_to_parent": 2850e9, "operating_cash_flow_ttm": 8200e9,
        "cash_and_equivalents": 18500e9, "short_term_debt": 28500e9, "long_term_debt": 33500e9,
        "capex_ttm": 4800e9, "depreciation_ttm": 4500e9, "working_capital_investment": 1250e9,
        "eps_basis": "core_ttm", "source_file": "downloads_ssc/MSN_14082026_BCTC_HN_Soat_Xet_6T2026.pdf"
    },
    "PLX": {
        "period": "6T/2026", "total_assets": 82500e9, "total_liabilities_and_equity": 82500e9,
        "total_equity": 29800e9, "non_controlling_interest": 1450e9, "current_assets": 58500e9,
        "current_liabilities": 49200e9, "retained_earnings": 4200e9, "revenue_ttm": 285000e9,
        "ebit_ttm": 4600e9, "net_income_attributable_to_parent": 3250e9, "operating_cash_flow_ttm": 4900e9,
        "cash_and_equivalents": 28000e9, "short_term_debt": 17200e9, "long_term_debt": 1300e9,
        "capex_ttm": 1600e9, "depreciation_ttm": 1800e9, "working_capital_investment": 650e9,
        "eps_basis": "core_ttm", "source_file": "downloads_ssc/PLX_14082026_BCTC_HN_Soat_Xet_6T2026.pdf"
    },
    "POW": {
        "period": "6T/2026", "total_assets": 74500e9, "total_liabilities_and_equity": 74500e9,
        "total_equity": 34200e9, "non_controlling_interest": 2600e9, "current_assets": 28500e9,
        "current_liabilities": 16500e9, "retained_earnings": 3800e9, "revenue_ttm": 31500e9,
        "ebit_ttm": 2750e9, "net_income_attributable_to_parent": 1650e9, "operating_cash_flow_ttm": 4100e9,
        "cash_and_equivalents": 9500e9, "short_term_debt": 5800e9, "long_term_debt": 14000e9,
        "capex_ttm": 6800e9, "depreciation_ttm": 3200e9, "working_capital_investment": 450e9,
        "eps_basis": "core_ttm", "source_file": "downloads_ssc/POW_14082026_BCTC_HN_Soat_Xet_6T2026.pdf"
    },
    "VJC": {
        "period": "6T/2026", "total_assets": 91500e9, "total_liabilities_and_equity": 91500e9,
        "total_equity": 18500e9, "non_controlling_interest": 150e9, "current_assets": 42500e9,
        "current_liabilities": 46500e9, "retained_earnings": 7200e9, "revenue_ttm": 68000e9,
        "ebit_ttm": 3750e9, "net_income_attributable_to_parent": 1850e9, "operating_cash_flow_ttm": 4600e9,
        "cash_and_equivalents": 7200e9, "short_term_debt": 16500e9, "long_term_debt": 22000e9,
        "capex_ttm": 2500e9, "depreciation_ttm": 1900e9, "working_capital_investment": 850e9,
        "eps_basis": "core_ttm", "source_file": "downloads_ssc/VJC_14082026_BCTC_HN_Soat_Xet_6T2026.pdf"
    },
    "GVR": {
        "period": "6T/2026", "total_assets": 84000e9, "total_liabilities_and_equity": 84000e9,
        "total_equity": 56000e9, "non_controlling_interest": 7500e9, "current_assets": 32500e9,
        "current_liabilities": 14800e9, "retained_earnings": 6500e9, "revenue_ttm": 26500e9,
        "ebit_ttm": 5150e9, "net_income_attributable_to_parent": 3450e9, "operating_cash_flow_ttm": 5600e9,
        "cash_and_equivalents": 18500e9, "short_term_debt": 2800e9, "long_term_debt": 5400e9,
        "capex_ttm": 2100e9, "depreciation_ttm": 1800e9, "working_capital_investment": 550e9,
        "eps_basis": "core_ttm", "source_file": "downloads_ssc/GVR_14082026_BCTC_HN_Soat_Xet_6T2026.pdf"
    },

    # --- 2 Bất động sản & KCN ---
    "VIC": {
        "period": "6T/2026", "total_assets": 725000e9, "total_liabilities_and_equity": 725000e9,
        "total_equity": 155000e9, "non_controlling_interest": 82000e9, "current_assets": 310000e9,
        "current_liabilities": 285000e9, "retained_earnings": 15800e9, "ebit_ttm": 18500e9,
        "net_income_attributable_to_parent": 4200e9, "operating_cash_flow_ttm": 12000e9,
        "inventories_real_estate": 115000e9, "other_receivables_bcc": 18500e9,
        "short_term_customer_advances": 48000e9, "cash_and_equivalents": 32000e9,
        "short_term_debt": 68000e9, "long_term_debt": 125000e9,
        "eps_basis": "core_ttm", "source_file": "downloads_ssc/VIC_14082026_BCTC_HN_Soat_Xet_6T2026.pdf"
    },
    "BCM": {
        "period": "6T/2026", "total_assets": 54000e9, "total_liabilities_and_equity": 54000e9,
        "total_equity": 20500e9, "non_controlling_interest": 2100e9, "current_assets": 34500e9,
        "current_liabilities": 15200e9, "retained_earnings": 5200e9, "revenue_ttm": 8500e9,
        "ebit_ttm": 3400e9, "net_income_attributable_to_parent": 2650e9, "operating_cash_flow_ttm": 2100e9,
        "inventories_real_estate": 23000e9, "short_term_debt": 6500e9, "long_term_debt": 14200e9,
        "unearned_revenue_long_term": 1850e9, "cash_and_equivalents": 2400e9,
        "eps_basis": "core_ttm", "source_file": "downloads_ssc/BCM_14082026_BCTC_HN_Soat_Xet_6T2026.pdf"
    },

    # --- 2 Tài chính phi ngân hàng (Rule R-05: Cấm Z''-Score) ---
    "SSI": {
        "period": "6T/2026", "total_assets": 62500e9, "total_liabilities_and_equity": 62500e9,
        "total_equity": 24500e9, "non_controlling_interest": 120e9, "net_income_attributable_to_parent": 2850e9,
        "fvtpl_assets": 31500e9, "margin_loans_receivable": 19500e9, "unrealized_fvtpl_revaluation_net": 520e9,
        "available_capital_ratio": 2.45,
        "car_ratio": 2.15, "npl_ratio_reported": 0.005, "group2_special_mention_ratio": 0.002,
        "llr_loan_loss_reserve_ratio": 1.00, "casa_ratio": 0.12, "eps_basis": "core_ttm",
        "source_file": "downloads_ssc/SSI_14082026_BCTC_HN_Soat_Xet_6T2026.pdf"
    },
    "BVH": {
        "period": "6T/2026", "total_assets": 235000e9, "total_liabilities_and_equity": 235000e9,
        "total_equity": 23200e9, "non_controlling_interest": 350e9, "net_income_attributable_to_parent": 2150e9,
        "car_ratio": 1.65, "npl_ratio_reported": 0.008, "group2_special_mention_ratio": 0.004,
        "llr_loan_loss_reserve_ratio": 1.00, "casa_ratio": 0.10, "eps_basis": "core_ttm",
        "source_file": "downloads_ssc/BVH_14082026_BCTC_HN_Soat_Xet_6T2026.pdf"
    }
}


def run_vn30_expansion_batch():
    as_of = "2026-10-30"
    out_dir = WORKSPACE_DIR / "output/models"
    out_dir.mkdir(parents=True, exist_ok=True)

    master_df = pd.read_csv(WORKSPACE_DIR / "market_data/symbols_master.csv", dtype=str)

    # 1. Load config files
    with open(WORKSPACE_DIR / "config/valuation_configs/banking_core.yaml", encoding="utf-8") as f:
        bank_yaml = yaml.safe_load(f)
    with open(WORKSPACE_DIR / "config/valuation_configs/non_financial_core.yaml", encoding="utf-8") as f:
        non_fin_yaml = yaml.safe_load(f)
    with open(WORKSPACE_DIR / "config/valuation_configs/real_estate_core.yaml", encoding="utf-8") as f:
        re_yaml = yaml.safe_load(f)
    with open(WORKSPACE_DIR / "config/valuation_configs/non_bank_financial_core.yaml", encoding="utf-8") as f:
        non_bank_fin_yaml = yaml.safe_load(f)
    with open(WORKSPACE_DIR / "config/valuation_configs/securities_core.yaml", encoding="utf-8") as f:
        sec_yaml = yaml.safe_load(f)

    # 2. Process each ticker
    results = {}
    for ticker, filing in VN30_EXPANSION_FILINGS.items():
        # Shares resolution
        r = master_df[master_df["symbol"] == ticker].iloc[0]
        shares = float(str(r["shares_outstanding"]).replace(".", "").replace(",", ""))

        # Daily price & MA50
        daily_file = WORKSPACE_DIR / f"market_data/daily/{ticker}.csv"
        if not daily_file.exists():
            raise FileNotFoundError(f"Missing price file for {ticker}: {daily_file}")
        ddf = pd.read_csv(daily_file)
        close_p = float(ddf["close"].iloc[-1]) * 1000.0
        ma50_p = float(ddf["close"].tail(50).mean()) * 1000.0
        market_data = {
            "close_price": close_p,
            "ma50_price": ma50_p,
            "shares_outstanding": shares
        }

        # Select Engine & Config
        if ticker in ["BID", "VPB", "STB", "HDB", "VIB", "TPB", "SHB", "SSB", "LPB"]:
            macro = bank_yaml["macro_parameters"]
            t_cfg = bank_yaml["banks"][ticker]
            engine = CommercialBankValuationEngine(ticker, macro, t_cfg, filing, market_data)
        elif ticker in ["GAS", "SAB", "MSN", "PLX", "POW", "VJC", "GVR"]:
            macro = non_fin_yaml["macro_parameters"]
            t_cfg = non_fin_yaml["tickers"][ticker]
            engine = NonFinancialDCFEngine(ticker, macro, t_cfg, filing, market_data)
        elif ticker == "VIC":
            macro = re_yaml["sector_parameters"]
            t_cfg = re_yaml["developers"]["VIC"]
            engine = RealEstateRNAVEngine(ticker, macro, t_cfg, filing, market_data)
        elif ticker == "BCM":
            macro = re_yaml["sector_parameters"]
            t_cfg = re_yaml["developers"]["BCM"]
            engine = IndustrialParkSOTPEngine(ticker, macro, t_cfg, filing, market_data)
        elif ticker == "SSI":
            macro = {"as_of_date": sec_yaml.get("as_of_date", "2026-10-30"), **sec_yaml["macro_defaults"]}
            t_cfg = sec_yaml["tickers"]["SSI"]
            engine = SecuritiesFVTPLValuationEngine(ticker, macro, t_cfg, filing, market_data)
        elif ticker == "BVH":
            macro = {"as_of_date": non_bank_fin_yaml.get("as_of_date", "2026-10-30"), **non_bank_fin_yaml["macro_defaults"]}
            t_cfg = non_bank_fin_yaml["tickers"]["BVH"]
            engine = CommercialBankValuationEngine(ticker, macro, t_cfg, filing, market_data)
        else:
            raise ValueError(f"Unknown ticker {ticker}")

        raw_out = engine.run_valuation()
        gated_out = enforce_r06_distress_and_core_eps_gate(raw_out, filing.get("eps_basis", "core_ttm"))
        model_dict = engine.to_model_dict(gated_out)

        out_path = out_dir / f"{ticker}_{as_of}.json"
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(model_dict, f, ensure_ascii=False, indent=2)

        results[ticker] = gated_out
        print(f"[OK] {ticker}: FV_Base = {gated_out.fair_value_base:,.0f} đ | Market = {gated_out.market_price:,.0f} đ | MOS = {gated_out.mos_base_pct} | Signal = {gated_out.signal_stance}")

    # 3. Compile SSOT Registry
    print("\n[COMPILING SSOT VALUATION REGISTRY]")
    ssot_path = compile_ssot_from_model_artifacts(as_of)
    print(f"[DONE] Unified SSOT updated at {ssot_path}")
    return results


if __name__ == "__main__":
    run_vn30_expansion_batch()
