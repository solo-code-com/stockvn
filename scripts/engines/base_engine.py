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
