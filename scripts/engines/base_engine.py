# ====================================================================
# BASE VALUATION ENGINE — STOCKVN INSTITUTIONAL ANALYTICS v2.2
# ====================================================================
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any


@dataclass
class ValuationOutput:
    ticker: str
    as_of: str
    archetype: str
    market_price: float
    ma50_price: float
    bvps_strict: float
    eps_core: float
    pe_core: Optional[float]
    pb_strict: Optional[float]
    fair_value_base: Optional[float]
    fair_value_bull: Optional[float]
    fair_value_bear: Optional[float]
    fair_value_severe: Optional[float]
    mos_base_pct: Optional[float]
    invalidation_price: Optional[float]
    sloan_ratio: Optional[float]
    z_double_prime: Optional[float]
    camel_score: Optional[float]
    signal_stance: str = "CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI"
    gate_reasons: List[str] = field(default_factory=list)
    flags: List[str] = field(default_factory=list)
    data_gaps: List[str] = field(default_factory=list)
    raw_metrics: Dict[str, Any] = field(default_factory=dict)
    model_dict: Dict[str, Any] = field(default_factory=dict)


class BaseValuationEngine(ABC):
    """
    Lớp cơ sở thực thi 7 Quy tắc Nghiệp vụ Bất biến (R-01 đến R-07) của StockVN v2.2.
    Mọi Engine chuyên biệt (DCF, Banking, Real Estate, Pharma) kế thừa từ lớp này.
    """
    LOCKED_STANCE = "CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI"

    def __init__(self, ticker: str, macro_cfg: Dict[str, Any], ticker_cfg: Dict[str, Any],
                 filing_data: Dict[str, Any], market_data: Dict[str, Any]):
        self.ticker = ticker
        self.macro = macro_cfg
        self.cfg = ticker_cfg
        self.filing = filing_data
        self.market = market_data
        self.flags: List[str] = []
        self.gate_reasons: List[str] = []
        self.data_gaps: List[str] = []

    def validate_data_completeness(self, required_fields: List[str]) -> bool:
        """Rule R-01: Không bịa số. Thiếu dữ liệu gắn [CHƯA XÁC MINH] và khóa tín hiệu."""
        for f in required_fields:
            if self.filing.get(f) is None:
                self.data_gaps.append(f)
        if self.data_gaps:
            self.flags.append("[CHƯA XÁC MINH]")
            self.gate_reasons.append("UNVERIFIED_FILING_DATA")
            return False
        # Kiểm toán chéo cân đối kế toán: Tổng Tài sản == Tổng Nguồn vốn
        total_assets = float(self.filing.get("total_assets", 0.0))
        total_liab_eq = float(self.filing.get("total_liabilities_and_equity", 0.0))
        if abs(total_assets - total_liab_eq) > 1e-2 and total_liab_eq > 0:
            self.flags.append("[LỖI CÂN ĐỐI KẾ TOÁN CROSS-FOOTING]")
            self.gate_reasons.append("BALANCE_SHEET_MISMATCH")
            return False
        return True

    def compute_strict_bvps(self) -> float:
        """Rule R-02: BVPS = (Tổng VCSH hợp nhất - Lợi ích CĐ không kiểm soát NCI) / CP lưu hành."""
        total_equity = float(self.filing["total_equity"])
        nci = float(self.filing.get("non_controlling_interest", 0.0))
        shares = float(self.market["shares_outstanding"])
        if shares <= 0:
            raise ValueError(f"[{self.ticker}] Số lượng cổ phiếu lưu hành không hợp lệ.")
        parent_equity = total_equity - nci
        return round(parent_equity / shares, 2)

    def extract_core_attributable_earnings(self) -> float:
        """
        Rule R-03: Lợi nhuận cốt lõi = LNST thuộc CĐ công ty mẹ - Lãi bất thường
        Sau đó khấu trừ Quỹ khen thưởng phúc lợi (KTPL) và pha loãng ESOP.
        """
        net_income_parent = float(self.filing["net_income_attributable_to_parent"])
        one_off_gains = float(self.filing.get("non_operating_one_off_gains_after_tax", 0.0))
        core_ni = net_income_parent - one_off_gains

        adj_cfg = self.cfg.get("forensic_adjustments", {})
        bw_haircut = float(adj_cfg.get("bonus_welfare_fund_haircut", 0.0))
        esop_dilution = float(adj_cfg.get("esop_annual_dilution_rate", 0.0))

        economic_core_ni = core_ni * (1.0 - bw_haircut) * (1.0 - esop_dilution)
        return economic_core_ni

    def compute_capm_ke(self, beta: float, ke_shift: float = 0.0) -> float:
        """Rule R-04: Tính Ke nhất quán theo CAPM = Rf + Beta * ERP + kịch bản dịch chuyển."""
        rf = float(self.macro["risk_free_rate_rf"])
        erp = float(self.macro["equity_risk_premium_erp"])
        return rf + (beta * erp) + ke_shift

    def finalize_gates_and_stance(self, output: ValuationOutput) -> ValuationOutput:
        """Thực thi Rule R-06 (Signal Gate) và Rule R-07 (MA50 Timing Gate)."""
        # Rule R-07: Kiểm tra đường trung bình MA50
        if output.market_price < output.ma50_price:
            output.gate_reasons.append("PRICE_BELOW_MA50")

        # Rule R-06: Bất kỳ lỗi dữ liệu, chưa tính lại FV, hoặc cờ rủi ro đòn bẩy -> Khóa cứng tín hiệu
        blocking_conditions = (
            output.fair_value_base is None
            or len(output.data_gaps) > 0
            or "HIGH_LEVERAGE_RISK" in output.gate_reasons
            or "ACCOUNTING_ACCRUAL_WARNING" in output.gate_reasons
            or "[FV CARRY-FORWARD]" in output.flags
        )

        if blocking_conditions:
            output.signal_stance = self.LOCKED_STANCE
            return output

        if "PRICE_BELOW_MA50" in output.gate_reasons:
            output.signal_stance = "CHƯA CÓ TÍN HIỆU: THỊ GIÁ DƯỚI MA50"
        elif output.mos_base_pct is not None and output.mos_base_pct >= 15.0:
            output.signal_stance = "THEO DÕI BIÊN AN TOÀN CAO"
        elif output.mos_base_pct is not None and output.mos_base_pct >= 0.0:
            output.signal_stance = "TRONG VÙNG GIÁ TRỊ HỢP LÝ"
        else:
            output.signal_stance = "THỊ GIÁ VƯỢT KỊCH BẢN CƠ SỞ"

        return output

    @abstractmethod
    def run_valuation(self) -> ValuationOutput:
        pass


def compute_canonical_mos(fv_base: Optional[float], market_price: float) -> Optional[float]:
    """
    [FIX-MOS-01] Công thức Biên an toàn (Margin of Safety) chuẩn định chế:
      MOS = (Intrinsic_Value_Base - Market_Price) / Intrinsic_Value_Base
    - Ví dụ HPG: (49,400 - 31,368) / 49,400 = +0.3650 (+36.50%)
    - Ví dụ IDC: (44,900 - 36,262) / 44,900 = +0.1924 (+19.24%)
    Tuyệt đối không chia cho market_price (vốn là công thức Upside Potential).
    """
    if fv_base is None or fv_base <= 0.0 or market_price <= 0.0:
        return None
    return round((fv_base - market_price) / fv_base, 4)


def enforce_r06_distress_and_core_eps_gate(out: ValuationOutput, eps_basis: str) -> ValuationOutput:
    """
    [FIX-R06-03] Kiểm định toàn diện cổng khóa tín hiệu Rule R-06 & Rule R-03:
    1. Nếu eps_basis không thuộc {'core_ttm', 'core_fy_forecast'} (ví dụ: 'annualized_6m' của NVL),
       bắt buộc gắn cờ [EPS KHÔNG PHẢI CORE:{eps_basis}] và thêm NON_CORE_EPS_BASIS vào gate_reasons.
    2. Nếu Z''-Score thuộc Distress Zone (<= 1.10) đối với doanh nghiệp phi tài chính,
       bắt buộc thêm DISTRESS_ZONE_Z_SCORE vào gate_reasons.
    3. Khi tồn tại bất kỳ blocking gate nào, khóa cứng signal_stance và vô hiệu hóa mos_base_pct.
    """
    valid_eps_bases = {"core_ttm", "core_fy_forecast"}
    if eps_basis not in valid_eps_bases:
        flag_str = f"[EPS KHÔNG PHẢI CORE:{eps_basis}]"
        if flag_str not in out.flags:
            out.flags.append(flag_str)
        if "NON_CORE_EPS_BASIS" not in out.gate_reasons:
            out.gate_reasons.append("NON_CORE_EPS_BASIS")

    if out.archetype != "BANK" and out.z_double_prime is not None and out.z_double_prime <= 1.10:
        if "DISTRESS_ZONE_Z_SCORE" not in out.gate_reasons:
            out.gate_reasons.append("DISTRESS_ZONE_Z_SCORE")

    blocking_gates = {
        "UNVERIFIED_FILING_DATA",
        "BALANCE_SHEET_MISMATCH",
        "HIGH_LEVERAGE_RISK",
        "ACCOUNTING_ACCRUAL_WARNING",
        "ASSET_QUALITY_DETERIORATION",
        "NON_CORE_EPS_BASIS",
        "DISTRESS_ZONE_Z_SCORE",
    }

    has_blocker = bool(blocking_gates.intersection(set(out.gate_reasons))) or len(out.data_gaps) > 0

    if has_blocker or out.fair_value_base is None:
        out.signal_stance = "CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI"
        # Không cho phép hiển thị MOS dương gây hiểu nhầm khi doanh nghiệp đang bị khóa tín hiệu rủi ro
        out.mos_base_pct = None
        return out

    # Cập nhật lại MOS theo công thức chuẩn FIX-MOS-01
    mos_decimal = compute_canonical_mos(out.fair_value_base, out.market_price)
    out.mos_base_pct = round(mos_decimal * 100.0, 2) if mos_decimal is not None else None

    if out.market_price < out.ma50_price:
        if "PRICE_BELOW_MA50" not in out.gate_reasons:
            out.gate_reasons.append("PRICE_BELOW_MA50")
        out.signal_stance = "CHƯA CÓ TÍN HIỆU: THỊ GIÁ DƯỚI MA50"
    elif out.mos_base_pct is not None and out.mos_base_pct >= 20.0:
        out.signal_stance = "ĐỊNH GIÁ RẺ: BIÊN AN TOÀN CAO"
    elif out.mos_base_pct is not None and out.mos_base_pct >= 10.0:
        out.signal_stance = "THEO DÕI: BIÊN AN TOÀN TRUNG BÌNH"
    elif out.mos_base_pct is not None and out.mos_base_pct >= 0.0:
        out.signal_stance = "TRONG VÙNG GIÁ TRỊ HỢP LÝ"
    else:
        out.signal_stance = "THỊ GIÁ VƯỢT KỊCH BẢN CƠ SỞ"

    return out

