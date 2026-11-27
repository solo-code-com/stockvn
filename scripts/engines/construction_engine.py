#!/usr/bin/env python3
"""
StockVN Institutional Analytics v3.1 - Construction Contractor Valuation Engine (VAS 15 & TT 200).
Động cơ định giá chuyên biệt cho Nhà thầu Xây lắp:
  - Giám sát chênh lệch thanh toán theo tiến độ kế hoạch (Mã 134 / Doanh thu thuần).
  - Trừ tiền giữ lại bảo hành công trình (3%-5%) khỏi FCF ngắn hạn và hoàn nhập có kiểm soát
    (chỉ tính trên phần chênh lệch tăng trưởng doanh thu để tránh phình Terminal Value).
  - Cảnh báo treo quyết toán (TK 241 / TK 1388 > 10% VCSH) và kiểm tra dự phòng TT 48/2019/TT-BTC.
"""

from typing import Any, Dict, List


def evaluate_construction_forensics(filing: Dict[str, Any]) -> Dict[str, Any]:
    """Đánh giá sức khỏe kế toán pháp y cho nhà thầu xây lắp theo VAS 15 & TT 48."""
    revenue = float(filing.get("revenue_ttm") or 0.0)
    code_134 = float(filing.get("construction_progress_receivable_134") or 0.0)
    code_131 = float(filing.get("trade_receivables_st_131") or 0.0)
    code_136 = float(filing.get("other_receivables_st_136") or 0.0)
    code_137 = float(filing.get("bad_debt_provision_st_137") or 0.0)
    overdue_6m = float(filing.get("overdue_receivables_6m_plus") or 0.0)
    unapproved_cip_241 = float(filing.get("unapproved_completed_cip_241") or 0.0)
    equity_parent = max(float(filing.get("total_equity") or 1.0) - float(filing.get("non_controlling_interest") or 0.0), 1.0)

    unbilled_ratio = (code_134 / revenue) if revenue > 0 else 0.0
    unapproved_ratio = unapproved_cip_241 / equity_parent

    # Kiểm tra thiếu hụt dự phòng theo TT 48/2019/TT-BTC (mức tối thiểu 30% cho nợ quá hạn >= 6 tháng)
    required_min_prov = overdue_6m * 0.30
    provision_shortfall = max(0.0, required_min_prov - abs(code_137))

    flags: List[str] = []
    if unbilled_ratio > 0.25:
        flags.append("VAS15_HIGH_UNBILLED_PROGRESS_134")
    if unapproved_ratio > 0.10:
        flags.append("UNAPPROVED_SETTLEMENT_RISK_241")
    if provision_shortfall > 0 and (code_131 + code_134 + code_136) > 0:
        flags.append("TT48_PROVISION_SHORTFALL")

    return {
        "archetype": "construction_contractor",
        "unbilled_to_revenue_ratio": round(unbilled_ratio, 4),
        "unapproved_241_to_equity": round(unapproved_ratio, 4),
        "tt48_provision_shortfall": round(provision_shortfall, 2),
        "adjusted_parent_equity": round(max(0.0, equity_parent - provision_shortfall), 2),
        "flags": flags,
    }


def project_construction_fcf_with_retention(
    base_fcfs: List[float],
    revenues: List[float],
    retention_rate: float = 0.04,
) -> List[float]:
    """
    Điều chỉnh FCF dự phóng cho khoản tiền giữ lại bảo hành (3%-5%):
      - Năm t: trừ retention_rate * (rev_t - rev_{t-1}) phần giữ lại ròng tăng thêm,
        đảm bảo năm cuối (Terminal Year) đạt trạng thái steady-state không bị phình Terminal Value.
    """
    if not base_fcfs or len(base_fcfs) != len(revenues):
        return base_fcfs
    adjusted: List[float] = []
    prev_rev = revenues[0]
    for i, (fcf, rev) in enumerate(zip(base_fcfs, revenues)):
        delta_rev = max(0.0, rev - prev_rev) if i > 0 else 0.0
        net_retention_drag = retention_rate * delta_rev
        adjusted.append(round(fcf - net_retention_drag, 2))
        prev_rev = rev
    return adjusted
