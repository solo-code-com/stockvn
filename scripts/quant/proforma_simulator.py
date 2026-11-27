#!/usr/bin/env python3
"""
StockVN Institutional Analytics v3.1 - Pro-Forma Corporate Event Simulator.
Mô phỏng tác động tức thời lên BVPS Strict và Đòn bẩy nợ (Net Debt / Equity)
khi doanh nghiệp công bố nghị quyết phát hành tăng vốn, mua cổ phiếu quỹ hoặc M&A trước kỳ BCTC.
"""

from typing import Any, Dict


def simulate_proforma_capital_event(
    parent_equity_vnd: float,
    nci_vnd: float,
    shares_outstanding: float,
    total_debt_vnd: float,
    cash_and_st_inv_vnd: float,
    net_capital_raised_vnd: float = 0.0,
    new_shares_issued: float = 0.0,
    debt_added_or_repaid_vnd: float = 0.0,
    cash_used_for_buyback_or_ma_vnd: float = 0.0,
) -> Dict[str, Any]:
    """
    Tính toán BVPS Pro-Forma (Rule R-02) và Net Debt / Equity Pro-Forma.
    """
    if shares_outstanding <= 0:
        raise ValueError("shares_outstanding phải > 0")

    pre_bvps = parent_equity_vnd / shares_outstanding
    proforma_shares = shares_outstanding + new_shares_issued
    if proforma_shares <= 0:
        raise ValueError("Số cổ phiếu Pro-Forma phải > 0")

    # Mua cổ phiếu quỹ làm giảm trực tiếp VCSH công ty mẹ; phát hành thêm làm tăng VCSH mẹ
    proforma_parent_eq = parent_equity_vnd + net_capital_raised_vnd - cash_used_for_buyback_or_ma_vnd
    proforma_total_eq = proforma_parent_eq + nci_vnd
    proforma_bvps = proforma_parent_eq / proforma_shares

    proforma_cash = max(0.0, cash_and_st_inv_vnd + net_capital_raised_vnd - cash_used_for_buyback_or_ma_vnd)
    proforma_debt = max(0.0, total_debt_vnd + debt_added_or_repaid_vnd)
    proforma_net_debt = proforma_debt - proforma_cash
    proforma_nd_to_eq = (proforma_net_debt / proforma_total_eq) if proforma_total_eq > 0 else None

    dilution_pct = ((proforma_shares / shares_outstanding) - 1.0) * 100.0
    bvps_change_pct = ((proforma_bvps / pre_bvps) - 1.0) * 100.0 if pre_bvps > 0 else 0.0

    return {
        "has_pending_corporate_action": True,
        "pre_bvps": round(pre_bvps, 2),
        "proforma_bvps": round(proforma_bvps, 2),
        "bvps_change_pct": round(bvps_change_pct, 2),
        "dilution_pct": round(dilution_pct, 2),
        "proforma_net_debt_to_equity": round(proforma_nd_to_eq, 4) if proforma_nd_to_eq is not None else None,
    }
