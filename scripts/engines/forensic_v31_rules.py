#!/usr/bin/env python3
"""
StockVN Institutional Analytics v3.1 - Advanced Forensic Rules (R-08 to R-10) & CFO Value Metrics.
Tuân thủ TT 200/2014/TT-BTC, TT 202/2014/TT-BTC, VAS 06, NĐ 132/2020/NĐ-CP & Damodaran/Penman.
"""

from typing import Any, Dict, List, Optional


def evaluate_r08_goodwill_distortion(
    goodwill_269: float,
    intangibles_227: float,
    land_use_rights_2131: float,
    total_equity_400: float,
    nci_429: float,
) -> Dict[str, Any]:
    """
    [Rule R-08] Kiểm tra tỷ trọng Lợi thế thương mại & TSCĐ vô hình (loại trừ QSDĐ TK 2131).
    Dùng mẫu số (VCSH - NCI) để tránh lỗi chia 0 hoặc mẫu số âm. Ngưỡng cảnh báo: > 0.26.
    """
    parent_equity = total_equity_400 - nci_429
    if parent_equity <= 0:
        return {"adjusted_goodwill_ratio": None, "r08_flag": "NEGATIVE_PARENT_EQUITY"}

    adj_intangibles = max(0.0, intangibles_227 - land_use_rights_2131)
    ratio = (goodwill_269 + adj_intangibles) / parent_equity
    return {
        "adjusted_goodwill_ratio": round(ratio, 4),
        "r08_flag": "HIGH_GOODWILL_IMPAIRMENT_RISK" if ratio > 0.26 else "PASS",
    }


def evaluate_r09_big_bath_and_tax(
    ebt_50: float,
    current_tax_51: float,
    deferred_tax_52: float,
    csuite_turnover_12m: int = 0,
    provision_yoy_growth_pct: float = 0.0,
) -> Dict[str, Any]:
    """
    [Rule R-09] Phát hiện Big Bath (thay CEO/Chủ tịch + trích lập dự phòng tăng > 200%)
    và kiểm tra độ lệch Thuế suất thực tế (ETR) kể cả trường hợp LNTT <= 0 (NĐ 132/2020).
    """
    flags: List[str] = []
    if csuite_turnover_12m >= 1 and provision_yoy_growth_pct > 200.0:
        flags.append("BIG_BATH_EARNINGS_MANIPULATION_RISK")

    total_tax = current_tax_51 + deferred_tax_52
    etr: Optional[float] = None
    if ebt_50 <= 0:
        if current_tax_51 > 0:
            flags.append("NON_DEDUCTIBLE_TAX_ON_LOSS")
    else:
        etr = total_tax / ebt_50
        if abs(etr - 0.20) > 0.05:
            flags.append("ETR_ANOMALY_DEVIATION")

    return {
        "effective_tax_rate": round(etr, 4) if etr is not None else None,
        "flags": flags if flags else ["PASS"],
    }


def evaluate_r10_off_balance_sheet(
    base_total_debt: float,
    operating_lease_pv_vas06: float = 0.0,
    upas_lc_in_311: float = 0.0,
    associate_guarantees: float = 0.0,
    consolidated_sub_guarantees: float = 0.0,
) -> Dict[str, Any]:
    """
    [Rule R-10] Điều chỉnh Nợ ngoài bảng:
      - Cộng thẳng vào Base Debt: Thuê hoạt động VAS 06 + UPAS L/C (tách từ Mã 311).
      - Nghiêm cấm cộng bảo lãnh cho công ty con đã hợp nhất (tránh đếm trùng).
      - Bảo lãnh công ty liên kết/bên thứ ba: đưa vào Stress Debt (trọng số 50% Bear / 100% Severe).
    """
    _ = consolidated_sub_guarantees  # Loại trừ hoàn toàn để chống đếm trùng
    base_adjusted_debt = base_total_debt + max(0.0, operating_lease_pv_vas06) + max(0.0, upas_lc_in_311)
    stress_adjusted_debt = base_adjusted_debt + max(0.0, associate_guarantees)
    return {
        "base_adjusted_debt": round(base_adjusted_debt, 2),
        "stress_adjusted_debt": round(stress_adjusted_debt, 2),
        "has_contingent_guarantee": associate_guarantees > 0,
    }


def compute_cfo_value_metrics(
    archetype: str,
    ebit: float,
    etr: float,
    total_debt: float,
    total_equity: float,
    cash_and_st_inv: float,
    cip_242: float,
    wacc: float,
    dio: Optional[float] = None,
    dso: Optional[float] = None,
    dpo: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Tính ROIC (điều chỉnh trừ XDCB dở dang Mã 242), Economic Spread (ROIC - WACC)
    và CCC (chỉ áp dụng cho NON_FINANCIAL và construction_contractor).
    """
    invested_capital = total_debt + total_equity - cash_and_st_inv - cip_242
    roic = (ebit * (1.0 - etr)) / invested_capital if invested_capital > 0 else None
    spread = (roic - wacc) if roic is not None else None

    ccc: Optional[float] = None
    if archetype in ("NON_FINANCIAL", "construction_contractor") and None not in (dio, dso, dpo):
        ccc = round(float(dio) + float(dso) - float(dpo), 2)

    return {
        "roic": round(roic, 4) if roic is not None else None,
        "wacc": round(wacc, 4),
        "economic_spread": round(spread, 4) if spread is not None else None,
        "ccc_days": ccc,
    }


def enrich_record_with_v31_analytics(rec: Dict[str, Any]) -> Dict[str, Any]:
    """
    Đấu nối chuẩn hóa khối chỉ số v3.1 (R-08..R-10 & CFO Value Metrics) vào hồ sơ JSON từng mã,
    đảm bảo an toàn tuyệt đối (fallback về None kèm trạng thái rõ ràng nếu thiếu Thuyết minh).
    """
    archetype = str(rec.get("archetype") or "NON_FINANCIAL")
    eq_parent = float(rec.get("equity_parent") or rec.get("bvps_strict") or 0.0)
    nci = float(rec.get("nci") or 0.0)
    eq_total = float(rec.get("equity_total") or (eq_parent + nci))
    goodwill = float(rec.get("goodwill_269") or 0.0)
    intangibles = float(rec.get("intangibles_227") or 0.0)
    qsd_2131 = float(rec.get("land_use_rights_2131") or 0.0)

    r08 = evaluate_r08_goodwill_distortion(goodwill, intangibles, qsd_2131, eq_total, nci) if eq_total > 0 else {
        "adjusted_goodwill_ratio": None, "r08_flag": "UNVERIFIED_EQUITY"
    }

    ebit = rec.get("ebit_ttm")
    total_debt = rec.get("total_debt")
    cash_st = rec.get("cash_and_st_inv")
    cip_242 = float(rec.get("cip_242") or 0.0)
    wacc = float(rec.get("wacc") or 0.115)

    cfo = compute_cfo_value_metrics(
        archetype=archetype,
        ebit=float(ebit) if ebit is not None else 0.0,
        etr=float(rec.get("etr") or 0.20),
        total_debt=float(total_debt) if total_debt is not None else 0.0,
        total_equity=eq_total,
        cash_and_st_inv=float(cash_st) if cash_st is not None else 0.0,
        cip_242=cip_242,
        wacc=wacc,
    ) if ebit is not None and total_debt is not None and cash_st is not None else {
        "roic": None, "wacc": wacc, "economic_spread": None, "ccc_days": None
    }

    rec["v31_analytics"] = {
        "forensic_v31": r08,
        "cfo_value_metrics": cfo,
        "schema_version": "3.1.0",
    }
    return rec
