import pytest
from scripts.engines.re_rnav_pb_engine import RealEstateRNAVEngine


def test_fix_re_wc_01_nlg_escapes_false_positive_distress_zone():
    """
    Xác nhận với công thức Liquid WC = (Current Assets - max(0, Inventory - Customer Advances)) - Current Liabilities:
    - NLG có khoản 'Người mua trả tiền trước ngắn hạn' cao và tiền mặt dồi dào -> Z'' > 1.10 (thoát false-positive Distress).
    """
    macro = {"as_of_date": "2026-10-30", "risk_free_rate_rf": 0.028, "equity_risk_premium_erp": 0.075, "standard_corporate_tax": 0.20}
    cfg = {
        "forensic_adjustments": {"deduct_nci_from_equity": True, "bonus_welfare_fund_haircut": 0.035, "esop_annual_dilution_rate": 0.008, "stalled_inventory_haircut": 0.12, "other_receivables_provision_rate": 0.05},
        "cost_of_capital": {"beta": 1.15, "pre_tax_cost_of_debt": 0.075, "target_debt_to_capital": 0.30},
        "forensic_thresholds": {"max_net_debt_to_equity": 0.45, "min_cash_to_short_term_debt": 1.00, "min_pre_sales_to_inventory": 0.18, "min_z_double_prime": 1.20},
        "project_pipeline": [{"id": "NLG-01", "name": "Southgate", "ownership_stake": 0.50, "legal_status": "CLEAR_HANDOVER", "base_npv_bn_vnd": 6200}],
        "scenarios": {
            "base": {"rnav_discount": 0.15, "wacc_shift": 0.0, "delay_years": 0.0, "target_adj_pb": 1.55},
            "bull": {"rnav_discount": 0.05, "wacc_shift": -0.008, "delay_years": 0.0, "target_adj_pb": 1.90},
            "bear": {"rnav_discount": 0.30, "wacc_shift": 0.015, "delay_years": 1.0, "target_adj_pb": 1.15},
            "severe": {"rnav_discount": 0.45, "wacc_shift": 0.025, "delay_years": 2.0, "target_adj_pb": 0.90}
        }
    }
    filing = {
        "total_assets": 29500e9, "total_liabilities_and_equity": 29500e9, "total_equity": 13500e9,
        "non_controlling_interest": 4100e9, "current_assets": 25000e9, "current_liabilities": 11000e9,
        "retained_earnings": 3800e9, "ebit_ttm": 1250e9, "net_income_attributable_to_parent": 620e9,
        "operating_cash_flow_ttm": 850e9, "cash_and_equivalents": 4200e9, "short_term_debt": 2800e9,
        "long_term_debt": 3100e9, "inventories_real_estate": 18200e9,
        "short_term_customer_advances": 5800e9,  # Pre-sales bảo chứng 5,800 tỷ tồn kho
        "other_receivables_bcc": 950e9
    }
    market = {"close_price": 36500.0, "ma50_price": 35000.0, "shares_outstanding": 384.7e6}

    engine = RealEstateRNAVEngine("NLG", macro, cfg, filing, market)
    res = engine.run_valuation()

    assert res.z_double_prime > 1.20
    assert "LIQUIDITY_DISTRESS" not in res.gate_reasons


def test_fix_re_wc_01_nvl_remains_locked_in_distress_zone():
    """
    Xác nhận NVL (tiền mặt < 30% nợ vay ngắn hạn, người mua trả trước thấp so với tồn kho khổng lồ)
    vẫn bị khóa cứng trong Distress Zone (<= 1.10) và kích hoạt LIQUIDITY_DISTRESS.
    """
    macro = {"as_of_date": "2026-10-30", "risk_free_rate_rf": 0.028, "equity_risk_premium_erp": 0.075, "standard_corporate_tax": 0.20}
    cfg = {
        "forensic_adjustments": {"deduct_nci_from_equity": True, "bonus_welfare_fund_haircut": 0.02, "esop_annual_dilution_rate": 0.01, "stalled_inventory_haircut": 0.25, "other_receivables_provision_rate": 0.20},
        "cost_of_capital": {"beta": 1.50, "pre_tax_cost_of_debt": 0.11, "target_debt_to_capital": 0.50},
        "forensic_thresholds": {"max_net_debt_to_equity": 0.75, "min_cash_to_short_term_debt": 0.35, "min_pre_sales_to_inventory": 0.10, "min_z_double_prime": 1.80},
        "project_pipeline": [{"id": "NVL-01", "name": "Aqua City", "ownership_stake": 0.70, "legal_status": "LEGAL_BOTTLENECK", "base_npv_bn_vnd": 12000}],
        "scenarios": {
            "base": {"rnav_discount": 0.35, "wacc_shift": 0.0, "delay_years": 1.0, "target_adj_pb": 1.0},
            "bull": {"rnav_discount": 0.20, "wacc_shift": -0.01, "delay_years": 0.5, "target_adj_pb": 1.3},
            "bear": {"rnav_discount": 0.50, "wacc_shift": 0.02, "delay_years": 2.0, "target_adj_pb": 0.7},
            "severe": {"rnav_discount": 0.65, "wacc_shift": 0.03, "delay_years": 3.0, "target_adj_pb": 0.5}
        }
    }
    filing = {
        "total_assets": 240000e9, "total_liabilities_and_equity": 240000e9, "total_equity": 45000e9,
        "non_controlling_interest": 16742e9, "current_assets": 195000e9, "current_liabilities": 115000e9,
        "retained_earnings": 12000e9, "ebit_ttm": 2500e9, "net_income_attributable_to_parent": -1200e9,
        "operating_cash_flow_ttm": -3500e9, "cash_and_equivalents": 3500e9, "short_term_debt": 32000e9,
        "long_term_debt": 28000e9, "inventories_real_estate": 142000e9,
        "short_term_customer_advances": 18000e9,
        "other_receivables_bcc": 22000e9
    }
    market = {"close_price": 10400.0, "ma50_price": 11200.0, "shares_outstanding": 1950e6}

    engine = RealEstateRNAVEngine("NVL", macro, cfg, filing, market)
    res = engine.run_valuation()

    assert res.z_double_prime <= 1.10
    assert "LIQUIDITY_DISTRESS" in res.gate_reasons
    assert res.signal_stance == "CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI"
