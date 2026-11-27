"""SPEC-GUIDE v2.2 — Universal Financial Evaluator.

Triển khai 3 tầng kiểm duyệt tín hiệu (data integrity → forensics/solvency →
valuation/timing), ánh xạ mã BCTC TT200/TT43/BCTC ngân hàng, bộ 6 cờ đỏ và
Altman Z''-EM.

Nguyên tắc: không bịa số. Trường thiếu → None + degraded flag; gate fail-safe
tuyệt đối không PASS khi thiếu dữ liệu trọng yếu.

CLI:
    python scripts/core_evaluator.py
    python scripts/core_evaluator.py --only HPG,IDC --write-registry-labels

Đầu ra mặc định:
    output/signal_gate_results.csv
    output/signal_gate_details.json
"""
from __future__ import annotations

import argparse
import csv
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]

REGISTRY_PATH = ROOT / "output" / "valuation_registry.csv"
MAPPING_PATH = ROOT / "config" / "account_mapping_v2.json"
GATES_PATH = ROOT / "config" / "signal_gates_v2.json"
EXTRACTED_DIR = ROOT / "data_extracted"
DAILY_DIR = ROOT / "market_data" / "daily"
OUT_CSV = ROOT / "output" / "signal_gate_results.csv"
OUT_JSON = ROOT / "output" / "signal_gate_details.json"

# Khóa thực tế trong data_extracted (đã bóc tách theo trang PDF) → canonical key.
# Giữ tách khỏi config để config vẫn đúng đặc tả gốc.
LOCAL_ALIASES: Dict[str, List[str]] = {
    "TOTAL_ASSETS": ["270_280", "270", "tong_tai_san"],
    "CURRENT_ASSETS": ["100"],
    "CASH_AND_EQUIVALENTS": ["110", "tien_mat"],
    "SHORT_TERM_INVESTMENTS": ["120"],
    "SHORT_TERM_RECEIVABLES": ["130"],
    "INVENTORIES": ["140"],
    "CONSTRUCTION_IN_PROGRESS": ["242"],
    "CURRENT_LIABILITIES": ["310"],
    "CUSTOMER_ADVANCES": ["312"],
    "SHORT_TERM_ACCRUED_EXPENSES": ["315", "316"],
    "UNEARNED_REVENUE": ["318", "336"],
    "SHORT_TERM_DEBT": ["320", "321"],
    "LONG_TERM_DEBT": ["338", "339"],
    "TOTAL_EQUITY": ["400", "von_chu_so_huu"],
    "PAID_IN_CAPITAL": ["411", "von_dieu_le"],
    "RETAINED_EARNINGS": ["421", "420"],
    "NON_CONTROLLING_INTEREST": ["429", "loi_ich_co_dong_thieu_so"],
    "NET_REVENUE": ["10"],
    "OPERATING_PROFIT_EBIT": ["30"],
    "NET_PROFIT_PARENT": ["61"],
    "CFO_OPERATING_CASH_FLOW": ["20_ocf"],
    "CAPEX_PURCHASE_ASSETS": ["21_capex"],
    "BANK_NET_INTEREST_INCOME": ["thu_nhap_lai_thuan"],
    "BANK_TOTAL_OPERATING_INCOME": ["tong_thu_nhap_hoat_dong"],
    "BANK_GROSS_LOANS": ["cho_vay_khach_hang_gross"],
    "BANK_CUSTOMER_DEPOSITS": ["tien_gui_khach_hang"],
    "BANK_CASA_DEPOSITS": ["casa"],
    "BANK_LOAN_LOSS_RESERVES": ["du_phong_cho_vay"],
}
BANK_NPL_KEYS = ["no_nhom_3", "no_nhom_4", "no_nhom_5"]

# Registry flags (tiếng Việt) → gate flag (SPEC-GUIDE v2.2)
REGISTRY_FLAG_MAP = {
    "CARRY-FORWARD": "CARRY_FORWARD",
    "KHÔNG PHẢI CORE": "EPS_NON_CORE_ANNUALIZED",
    "KHÔNG DÙNG KE/G": "FV_KE_G_MISMATCH",
    "THIẾU SỐ CP": "CIRCULAR_VALUATION_FLAG",
}

AUDIT_ADVERSE = {
    "QUALIFIED",
    "EXCEPTION",
    "DISCLAIMER",
    "ADVERSE",
    "EMPHASIS_GOING_CONCERN",
    "GOING_CONCERN",
}


@dataclass
class RedFlagResult:
    id: str
    name: str
    status: str  # TRIGGERED | NOT_TRIGGERED | UNVERIFIED
    evidence: str

    @property
    def triggered(self) -> bool:
        return self.status == "TRIGGERED"


@dataclass
class EvaluationResult:
    ticker: str
    sector: str
    price_close: float
    fv_base: float
    mos_pct: float
    gate_status: str  # "PASS" or "FAIL"
    gate_reasons: List[str] = field(default_factory=list)
    red_flag_count: int = 0
    degraded_flags: List[str] = field(default_factory=list)
    tier_status: Dict[str, str] = field(default_factory=dict)
    tier_reasons: Dict[str, List[str]] = field(default_factory=dict)
    red_flags: List[RedFlagResult] = field(default_factory=list)
    z_score: Optional[float] = None
    z_components: Dict[str, float] = field(default_factory=dict)
    ma50: Optional[float] = None
    adtv20_billion: Optional[float] = None
    quick_liquidity_ratio: Optional[float] = None
    total_debt_to_assets: Optional[float] = None
    report_status: str = ""
    blocking_flags: List[str] = field(default_factory=list)


class UniversalFinancialEvaluator:
    def __init__(self, mapping_path: str | Path = MAPPING_PATH, gates_path: str | Path = GATES_PATH):
        with open(mapping_path, "r", encoding="utf-8") as f:
            self.mapping = json.load(f)["canonical_keys"]
        with open(gates_path, "r", encoding="utf-8") as f:
            self.gates_cfg = json.load(f)

    # ------------------------------------------------------------------ extract
    def extract_canonical_value(
        self, ticker: str, raw_financials: Dict[str, Any], canonical_key: str
    ) -> Optional[float]:
        key_meta = self.mapping.get(canonical_key)
        if not key_meta:
            return None

        # 0. EBIT = PBT + chi phí lãi vay (khớp guide.md và z_components SSOT).
        #    Mã 30 chỉ là lợi nhuận thuần HĐKD, không phải EBIT.
        if canonical_key == "OPERATING_PROFIT_EBIT":
            pbt = raw_financials.get("50")
            interest = raw_financials.get("23")
            if pbt is not None and interest is not None:
                return float(pbt) + float(interest)

        # 0b. Tổng hợp đặc thù ngân hàng
        if canonical_key == "BANK_NPL_GROUPS_3_TO_5":
            vals = [raw_financials.get(k) for k in BANK_NPL_KEYS]
            if any(v is None for v in vals):
                return None
            return float(sum(vals))

        # 1. Override Match Rules riêng cho từng mã (HPG, NVL, VHM...)
        for rule in key_meta.get("match_rules", []):
            if rule["ticker"] == ticker:
                target_code = rule["target_code"]
                if raw_financials.get(target_code) is not None:
                    return float(raw_financials[target_code])

        # 2. Mã thực tế đã bóc tách trong repo
        for code in LOCAL_ALIASES.get(canonical_key, []):
            if raw_financials.get(code) is not None:
                return float(raw_financials[code])

        # 3. Bộ mã TT43 / TT200 / BCTC Ngân hàng
        candidate_codes = (
            key_meta.get("tt43_codes", [])
            + key_meta.get("tt200_codes", [])
            + key_meta.get("bank_codes", [])
        )
        for code in candidate_codes:
            if raw_financials.get(code) is not None:
                return float(raw_financials[code])

        return None

    # ---------------------------------------------------------------------- Z''
    def calculate_altman_z_score_em(
        self, ticker: str, raw: Dict[str, Any]
    ) -> Optional[float]:
        z, _ = self.calculate_altman_z_score_em_components(ticker, raw)
        return z

    def calculate_altman_z_score_em_components(
        self, ticker: str, raw: Dict[str, Any]
    ) -> Tuple[Optional[float], Dict[str, float]]:
        """Z'' = 6.56*X1 + 3.26*X2 + 6.72*X3 + 1.05*X4 (thị trường mới nổi)."""
        vals = {
            "total_assets": self.extract_canonical_value(ticker, raw, "TOTAL_ASSETS"),
            "current_assets": self.extract_canonical_value(ticker, raw, "CURRENT_ASSETS"),
            "current_liabilities": self.extract_canonical_value(ticker, raw, "CURRENT_LIABILITIES"),
            "retained_earnings": self.extract_canonical_value(ticker, raw, "RETAINED_EARNINGS"),
            "ebit": self.extract_canonical_value(ticker, raw, "OPERATING_PROFIT_EBIT"),
            "equity": self.extract_canonical_value(ticker, raw, "TOTAL_EQUITY"),
        }
        if any(v is None for v in vals.values()) or not vals["total_assets"]:
            return None, {}
        if vals["total_assets"] <= 0:
            return None, {}

        # Loại tồn kho kẹt pháp lý nếu đã bóc tách (NVL/DIG); không tự ước lượng.
        locked_inv = float(raw.get("LOCKED_INVENTORIES", 0.0) or 0.0)
        adj_working_capital = (
            vals["current_assets"] - locked_inv - vals["current_liabilities"]
        )

        total_liabilities = vals["total_assets"] - vals["equity"]
        if total_liabilities <= 0:
            return None, {}

        x1 = adj_working_capital / vals["total_assets"]
        x2 = vals["retained_earnings"] / vals["total_assets"]
        x3 = vals["ebit"] / vals["total_assets"]
        x4 = vals["equity"] / total_liabilities

        components = {"x1": x1, "x2": x2, "x3": x3, "x4": x4}
        z = 6.56 * x1 + 3.26 * x2 + 6.72 * x3 + 1.05 * x4
        return z, components

    # ---------------------------------------------------------------- red flags
    def evaluate_red_flags(
        self, ticker: str, raw: Dict[str, Any], sector: str
    ) -> List[RedFlagResult]:
        if sector == "BANK":
            return []

        ta = self.extract_canonical_value(ticker, raw, "TOTAL_ASSETS") or 0.0
        inv = self.extract_canonical_value(ticker, raw, "INVENTORIES")
        rec = self.extract_canonical_value(ticker, raw, "SHORT_TERM_RECEIVABLES")
        accrued = self.extract_canonical_value(ticker, raw, "SHORT_TERM_ACCRUED_EXPENSES")
        cfo = self.extract_canonical_value(ticker, raw, "CFO_OPERATING_CASH_FLOW")
        cfo_prior = raw.get("CFO_PRIOR_YEAR")
        opinion = str(raw.get("AUDIT_OPINION", "UNKNOWN")).upper()

        results: List[RedFlagResult] = []

        # RF1 — ý kiến kiểm toán
        if opinion in AUDIT_ADVERSE:
            results.append(RedFlagResult("RF1", "Ý kiến kiểm toán", "TRIGGERED", opinion))
        elif opinion == "UNKNOWN":
            results.append(
                RedFlagResult(
                    "RF1",
                    "Ý kiến kiểm toán",
                    "UNVERIFIED",
                    "Data extract không lưu audit_opinion (chỉ có audit_status)",
                )
            )
        else:
            results.append(RedFlagResult("RF1", "Ý kiến kiểm toán", "NOT_TRIGGERED", opinion))

        # RF2 — CFO âm 2 năm
        if cfo is None:
            results.append(
                RedFlagResult("RF2", "CFO âm 2 năm", "UNVERIFIED", "Thiếu CFO kỳ hiện tại")
            )
        elif cfo_prior is None:
            results.append(
                RedFlagResult(
                    "RF2",
                    "CFO âm 2 năm",
                    "UNVERIFIED",
                    f"CFO kỳ này {cfo:.1f} tỷ; thiếu CFO năm trước",
                )
            )
        elif float(cfo) < 0 and float(cfo_prior) < 0:
            results.append(
                RedFlagResult("RF2", "CFO âm 2 năm", "TRIGGERED", f"{cfo:.1f} / {cfo_prior:.1f} tỷ")
            )
        else:
            results.append(
                RedFlagResult("RF2", "CFO âm 2 năm", "NOT_TRIGGERED", f"{cfo:.1f} / {cfo_prior:.1f} tỷ")
            )

        # RF3 — tồn kho + phải thu > 70% tổng tài sản
        if ta <= 0 or inv is None or rec is None:
            results.append(RedFlagResult("RF3", "Tồn kho + phải thu >70% TS", "UNVERIFIED", "Thiếu 140/130"))
        else:
            ratio = (inv + rec) / ta
            status = "TRIGGERED" if ratio > 0.70 else "NOT_TRIGGERED"
            results.append(
                RedFlagResult("RF3", "Tồn kho + phải thu >70% TS", status, f"{ratio:.2%}")
            )

        # RF4 — lãi vay dồn tích > 10% tổng tài sản
        if ta <= 0 or accrued is None:
            results.append(
                RedFlagResult("RF4", "Lãi vay dồn tích >10% TS", "UNVERIFIED", "Thiếu mã 315/316")
            )
        else:
            ratio = accrued / ta
            status = "TRIGGERED" if ratio > 0.10 else "NOT_TRIGGERED"
            results.append(
                RedFlagResult("RF4", "Lãi vay dồn tích >10% TS", status, f"{ratio:.2%}")
            )

        # RF5 — pha loãng bù nợ / hoán đổi nợ
        if "DEBT_SWAP_DILUTION" not in raw:
            results.append(
                RedFlagResult("RF5", "Pha loãng bù nợ", "UNVERIFIED", "Không có dữ liệu nghị quyết/phát hành")
            )
        elif raw["DEBT_SWAP_DILUTION"]:
            results.append(RedFlagResult("RF5", "Pha loãng bù nợ", "TRIGGERED", "Cờ dữ liệu = True"))
        else:
            results.append(RedFlagResult("RF5", "Pha loãng bù nợ", "NOT_TRIGGERED", "Cờ dữ liệu = False"))

        # RF6 — giao dịch bên liên quan mờ ám (BCC/ủy thác)
        if "RELATED_PARTY_COMPLEXITY" not in raw:
            results.append(
                RedFlagResult("RF6", "Giao dịch bên liên quan", "UNVERIFIED", "Chưa bóc tách thuyết minh BCC/ủy thác")
            )
        elif raw["RELATED_PARTY_COMPLEXITY"]:
            results.append(RedFlagResult("RF6", "Giao dịch bên liên quan", "TRIGGERED", "Cờ dữ liệu = True"))
        else:
            results.append(RedFlagResult("RF6", "Giao dịch bên liên quan", "NOT_TRIGGERED", "Cờ dữ liệu = False"))

        return results

    def count_red_flags(self, ticker: str, raw: Dict[str, Any], sector: str = "") -> int:
        return sum(1 for rf in self.evaluate_red_flags(ticker, raw, sector) if rf.triggered)

    # -------------------------------------------------------------------- gates
    def _registry_blocking_flags(self, row: Dict[str, Any], raw: Dict[str, Any]) -> List[str]:
        flags: List[str] = []
        raw_flags = row.get("flags", "") or ""
        report_status = row.get("report_status", "") or ""

        if "SƠ BỘ" in report_status or "PRELIMINARY" in report_status.upper():
            flags.append("REPORT_NOT_VERIFIED")
        for needle, gate_flag in REGISTRY_FLAG_MAP.items():
            if needle in raw_flags and gate_flag not in flags:
                flags.append(gate_flag)

        if (row.get("sector") or "").upper() == "BANK" and self._bank_car(raw) is None:
            flags.append("BANK_CAR_MISSING")

        # Chỉ giữ các flag nằm trong cấu hình (fail-safe: flag lạ vẫn chặn)
        configured = set(self.gates_cfg["gates"]["tier_1_data_integrity"]["blocking_flags"])
        if any(flag not in configured for flag in flags):
            flags.append("BLOCKING_FLAG")
        return sorted(set(flags))

    @staticmethod
    def _bank_car(raw: Dict[str, Any]) -> Optional[float]:
        for key, value in raw.items():
            low = key.lower()
            if low in {"car", "car_pct", "rwa", "car_ratio"} or low.startswith("car_"):
                try:
                    return float(value)
                except (TypeError, ValueError):
                    return None
        return None

    def _check_nci_deduction(self, row: Dict[str, Any]) -> bool:
        try:
            equity_total = float(row["equity_total"])
            nci = float(row["nci"])
            equity_parent = float(row["equity_parent"])
        except (KeyError, TypeError, ValueError):
            return False
        return abs((equity_total - nci) - equity_parent) <= max(
            1.0, abs(equity_total) * 1e-9
        )

    def evaluate(
        self,
        ticker: str,
        sector: str,
        market_data: Dict[str, Any],
        raw_financials: Dict[str, Any],
        registry_row: Optional[Dict[str, Any]] = None,
    ) -> EvaluationResult:
        sector = (sector or "").upper()
        price = float(market_data.get("price_close") or 0.0)
        fv_base = float(market_data.get("fv_base") or 0.0)
        mos = ((fv_base - price) / fv_base * 100.0) if fv_base > 0 else -100.0

        gates = self.gates_cfg["gates"]
        tier_reasons: Dict[str, List[str]] = {
            "tier_1": [],
            "tier_2": [],
            "tier_3": [],
        }
        degraded: List[str] = []
        registry_row = registry_row or {}

        # ---------------- TẦNG 1: TOÀN VẸN DỮ LIỆU ----------------
        cross_delta = market_data.get("cross_foot_delta")
        if cross_delta is None:
            tier_reasons["tier_1"].append("CROSS_FOOT_NOT_EVALUATED")
            degraded.append("[CROSS-FOOT CHƯA ĐÁNH GIÁ]")
        elif abs(float(cross_delta)) > gates["tier_1_data_integrity"]["max_cross_foot_delta"]:
            tier_reasons["tier_1"].append("CROSS_FOOT_FAIL")

        if gates["tier_1_data_integrity"].get("require_nci_deduction"):
            if registry_row and not self._check_nci_deduction(registry_row):
                tier_reasons["tier_1"].append("NCI_NOT_DEDUCTED")

        blocking = self._registry_blocking_flags(registry_row, raw_financials)
        for flag in blocking:
            if flag not in tier_reasons["tier_1"]:
                tier_reasons["tier_1"].append(flag)

        # ---------------- TẦNG 2: FORENSICS & SOLVENCY ----------------
        red_flags = self.evaluate_red_flags(ticker, raw_financials, sector)
        rf_count = sum(1 for rf in red_flags if rf.triggered)
        unverified = sum(1 for rf in red_flags if rf.status == "UNVERIFIED")
        if sector == "BANK":
            degraded.append("[RED FLAGS KHÔNG ÁP DỤNG NGÂN HÀNG]")
        else:
            if unverified:
                degraded.append(f"[{unverified}/6 CỜ ĐỎ CHƯA XÁC MINH]")
            if rf_count > gates["tier_2_forensic_solvency"]["red_flags_checklist"]["max_tolerated_flags"]:
                tier_reasons["tier_2"].append(f"RED_FLAGS_EXCEEDED_{rf_count}")
            if rf_count >= 2:
                degraded.append("[TỰ ĐỘNG LOẠI: ≥2/6 CỜ ĐỎ]")

        z_score: Optional[float] = None
        components: Dict[str, float] = {}
        if sector != "BANK":
            z_score, components = self.calculate_altman_z_score_em_components(ticker, raw_financials)
            if z_score is None:
                tier_reasons["tier_2"].append("Z_NOT_COMPUTABLE")
                degraded.append("[Z'' CHƯA TÍNH ĐƯỢC]")
            else:
                thresholds = gates["tier_2_forensic_solvency"]["altman_z_score_thresholds"]
                cfo = self.extract_canonical_value(ticker, raw_financials, "CFO_OPERATING_CASH_FLOW")
                if z_score < thresholds["grey_zone_min"]:
                    tier_reasons["tier_2"].append("Z_DISTRESS_ZONE")
                elif z_score < thresholds["safe_zone"]:
                    if cfo is None:
                        tier_reasons["tier_2"].append("Z_GREY_ZONE_OCF_UNVERIFIED")
                    elif cfo <= 0:
                        tier_reasons["tier_2"].append("Z_GREY_ZONE_OCF_NEGATIVE")
                    else:
                        degraded.append("[Z'' VÙNG XÁM — OCF DƯƠNG 1 KỲ]")
                    if raw_financials.get("CFO_PRIOR_YEAR") is None:
                        degraded.append("[OCF 2 NĂM CHƯA ĐỦ — CHỈ KIỂM TRA KỲ HIỆN TẠI]")

        if sector != "BANK" and components.get("x1") is not None and components["x1"] < 0:
            degraded.append("[X1 ÂM — VỐN LƯU ĐỘNG ÂM SAU ĐIỀU CHỈNH TỒN KHO KẸT]")

        # Fallback 3.1 — ngân hàng thiếu CAR/RWA
        if sector == "BANK" and self._bank_car(raw_financials) is None:
            tier_reasons["tier_1"].append("BANK_CAR_MISSING")
            degraded.append("[CHƯA XÁC MINH — THIẾU RWA/CAR]")

        # Fallback 3.3 — BĐS thiếu lịch trái phiếu: stress thanh khoản ngắn hạn
        quick_ratio: Optional[float] = None
        short_debt = self.extract_canonical_value(ticker, raw_financials, "SHORT_TERM_DEBT")
        cash = self.extract_canonical_value(ticker, raw_financials, "CASH_AND_EQUIVALENTS")
        sti = self.extract_canonical_value(ticker, raw_financials, "SHORT_TERM_INVESTMENTS")
        if sector == "BDS":
            if short_debt and cash is not None and sti is not None:
                quick_ratio = (cash + sti) / short_debt
                threshold = self.gates_cfg["fallback_matrix"]["missing_bond_tenor_schedule"][
                    "liquidity_stress_threshold"
                ]
                if quick_ratio < threshold:
                    degraded.append("[DISTRESS WATCHLIST: QUICK LIQUIDITY < 0.20x]")
                else:
                    degraded.append(f"[BĐS: THIẾU LỊCH TRÁI PHIẾU — QUICK LIQUIDITY {quick_ratio:.2f}x]")
            else:
                degraded.append("[BĐS: KHÔNG ĐỦ TIỀN/VAY NGẮN HẠN ĐỂ STRESS THANH KHOẢN]")

        total_assets = self.extract_canonical_value(ticker, raw_financials, "TOTAL_ASSETS")
        long_debt = self.extract_canonical_value(ticker, raw_financials, "LONG_TERM_DEBT")
        total_debt_ratio = None
        if total_assets and total_assets > 0 and short_debt is not None:
            total_debt_ratio = (short_debt + (long_debt or 0.0)) / total_assets

        # ---------------- TẦNG 3: ĐỊNH GIÁ & KỸ THUẬT ----------------
        if mos < gates["tier_3_valuation_execution"]["min_margin_of_safety_pct"]:
            tier_reasons["tier_3"].append("MOS_LOW")

        adtv20 = market_data.get("adtv20_billion")
        if adtv20 is None:
            tier_reasons["tier_3"].append("ADTV20_NOT_AVAILABLE")
        elif float(adtv20) < gates["tier_3_valuation_execution"]["min_adtv20_billion_vnd"]:
            tier_reasons["tier_3"].append("ADTV_LOW")

        ma50 = market_data.get("ma50")
        if gates["tier_3_valuation_execution"]["technical_timing_filters"].get("require_price_ge_ma50"):
            if ma50 is None:
                tier_reasons["tier_3"].append("MA50_NOT_COMPUTABLE")
            elif price < float(ma50):
                tier_reasons["tier_3"].append("PRICE_BELOW_MA50")

        tier_status = {
            "tier_1": "FAIL" if tier_reasons["tier_1"] else "PASS",
            "tier_2": "FAIL" if tier_reasons["tier_2"] else "PASS",
            "tier_3": "FAIL" if tier_reasons["tier_3"] else "PASS",
        }
        all_reasons = (
            tier_reasons["tier_1"] + tier_reasons["tier_2"] + tier_reasons["tier_3"]
        )
        gate_status = "FAIL" if all_reasons else "PASS"

        return EvaluationResult(
            ticker=ticker,
            sector=sector,
            price_close=price,
            fv_base=fv_base,
            mos_pct=round(mos, 2),
            gate_status=gate_status,
            gate_reasons=sorted(set(all_reasons)),
            red_flag_count=rf_count,
            degraded_flags=degraded,
            tier_status=tier_status,
            tier_reasons=tier_reasons,
            red_flags=red_flags,
            z_score=round(z_score, 6) if z_score is not None else None,
            z_components={k: round(v, 6) for k, v in components.items()},
            ma50=ma50,
            adtv20_billion=adtv20,
            quick_liquidity_ratio=round(quick_ratio, 4) if quick_ratio is not None else None,
            total_debt_to_assets=round(total_debt_ratio, 4) if total_debt_ratio is not None else None,
            report_status=registry_row.get("report_status", ""),
            blocking_flags=blocking,
        )


# ---------------------------------------------------------------------- loaders
def load_extracted_raw(ticker: str, fs_period: str) -> Optional[Dict[str, Any]]:
    slug = f"{ticker}_{fs_period.replace('/', '')}.json"
    path = EXTRACTED_DIR / slug
    if not path.exists():
        return None
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    raw: Dict[str, Any] = {}
    for key, meta in (data.get("metrics") or {}).items():
        value = meta.get("value")
        if value is not None:
            raw[key] = float(value)

    cross = data.get("cross_foot") or {}
    balance = cross.get("balance_sheet") or {}
    raw["_cross_foot_delta"] = balance.get("diff")
    raw["_cross_foot_status"] = balance.get("status")
    raw["_period"] = data.get("period")
    raw["_unit"] = data.get("unit")
    raw["_source_file"] = (data.get("source") or {}).get("file")
    if data.get("audit_opinion"):
        raw["AUDIT_OPINION"] = data["audit_opinion"]
    return raw


def load_market_stats(ticker: str, as_of: Optional[str] = "2026-10-30") -> Dict[str, Optional[float]]:
    path = DAILY_DIR / f"{ticker}.csv"
    if not path.exists():
        return {"ma50": None, "adtv20_billion": None, "last_date": None, "last_close": None}
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return {"ma50": None, "adtv20_billion": None, "last_date": None, "last_close": None}

    if as_of:
        rows = [r for r in rows if r.get("date") and str(r.get("date")) <= str(as_of)]
    if not rows:
        return {"ma50": None, "adtv20_billion": None, "last_date": None, "last_close": None}

    tail50 = rows[-50:]
    closes = [float(r["close"]) for r in tail50]
    ma50 = sum(closes) / len(closes) if closes else None

    tail20 = rows[-20:]
    turnover = sum(float(r["close"]) * float(r["volume"]) for r in tail20) / len(tail20)
    adtv20 = turnover * 1000 / 1e9  # giá nghìn VNĐ → VNĐ → tỷ VNĐ
    return {
        "ma50": round(ma50 * 1000, 2) if ma50 is not None else None,  # nghìn VNĐ → VNĐ
        "ma50_thousand": round(ma50, 4) if ma50 is not None else None,
        "adtv20_billion": round(adtv20, 4),
        "last_date": rows[-1].get("date"),
        "last_close": float(rows[-1]["close"]),
    }


def load_registry(path: Path = REGISTRY_PATH) -> List[Dict[str, Any]]:
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def run_universe(
    evaluator: UniversalFinancialEvaluator,
    registry_rows: List[Dict[str, Any]],
    only: Optional[List[str]] = None,
) -> List[EvaluationResult]:
    results: List[EvaluationResult] = []
    for row in registry_rows:
        ticker = row["ticker"].strip().upper()
        if only and ticker not in only:
            continue
        raw = load_extracted_raw(ticker, row["fs_period"])
        if raw is None:
            continue

        stats = load_market_stats(ticker)
        price = float(row["price_close"])
        market_data = {
            "price_close": price,
            "fv_base": float(row.get("fv_signal") or row.get("fv_base") or 0.0),
            "cross_foot_delta": raw.get("_cross_foot_delta"),
            "adtv20_billion": stats["adtv20_billion"],
            "ma50": stats["ma50"],
        }
        results.append(
            evaluator.evaluate(ticker, row.get("sector", ""), market_data, raw, row)
        )
    return results


def write_outputs(results: List[EvaluationResult], csv_path: Path = OUT_CSV, json_path: Path = OUT_JSON) -> None:
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "ticker",
        "sector",
        "price_close",
        "ma50",
        "adtv20_billion",
        "fv_base",
        "mos_pct",
        "z_score",
        "red_flag_count",
        "red_flags_triggered",
        "tier_1",
        "tier_2",
        "tier_3",
        "gate_status",
        "gate_reasons",
        "degraded_flags",
        "report_status",
    ]
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for r in results:
            writer.writerow(
                {
                    "ticker": r.ticker,
                    "sector": r.sector,
                    "price_close": r.price_close,
                    "ma50": r.ma50,
                    "adtv20_billion": r.adtv20_billion,
                    "fv_base": r.fv_base,
                    "mos_pct": r.mos_pct,
                    "z_score": r.z_score,
                    "red_flag_count": r.red_flag_count,
                    "red_flags_triggered": ";".join(rf.id for rf in r.red_flags if rf.triggered),
                    "tier_1": r.tier_status.get("tier_1", ""),
                    "tier_2": r.tier_status.get("tier_2", ""),
                    "tier_3": r.tier_status.get("tier_3", ""),
                    "gate_status": r.gate_status,
                    "gate_reasons": ";".join(r.gate_reasons),
                    "degraded_flags": ";".join(r.degraded_flags),
                    "report_status": r.report_status,
                }
            )

    payload = []
    for r in results:
        payload.append(
            {
                "ticker": r.ticker,
                "sector": r.sector,
                "price_close": r.price_close,
                "fv_base": r.fv_base,
                "mos_pct": r.mos_pct,
                "gate_status": r.gate_status,
                "gate_reasons": r.gate_reasons,
                "tier_status": r.tier_status,
                "tier_reasons": r.tier_reasons,
                "blocking_flags": r.blocking_flags,
                "red_flag_count": r.red_flag_count,
                "red_flags": [
                    {
                        "id": rf.id,
                        "name": rf.name,
                        "status": rf.status,
                        "evidence": rf.evidence,
                    }
                    for rf in r.red_flags
                ],
                "z_score": r.z_score,
                "z_components": r.z_components,
                "ma50": r.ma50,
                "adtv20_billion": r.adtv20_billion,
                "quick_liquidity_ratio": r.quick_liquidity_ratio,
                "total_debt_to_assets": r.total_debt_to_assets,
                "degraded_flags": r.degraded_flags,
                "report_status": r.report_status,
            }
        )
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({"version": "2.2.0", "results": payload}, f, ensure_ascii=False, indent=2)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="SPEC-GUIDE v2.2 signal gate evaluator")
    parser.add_argument("--only", default=None, help="Danh sách ticker, ví dụ HPG,IDC")
    parser.add_argument("--registry", default=str(REGISTRY_PATH))
    parser.add_argument("--mapping", default=str(MAPPING_PATH))
    parser.add_argument("--gates", default=str(GATES_PATH))
    parser.add_argument("--out-csv", default=str(OUT_CSV))
    parser.add_argument("--out-json", default=str(OUT_JSON))
    args = parser.parse_args(argv)

    evaluator = UniversalFinancialEvaluator(args.mapping, args.gates)
    only = [t.strip().upper() for t in args.only.split(",")] if args.only else None
    results = run_universe(evaluator, load_registry(Path(args.registry)), only)
    write_outputs(results, Path(args.out_csv), Path(args.out_json))

    for r in results:
        print(
            f"{r.ticker:5s} {r.gate_status:4s} | Z''={r.z_score} | RF={r.red_flag_count} | "
            f"MoS={r.mos_pct}% | P={r.price_close} vs MA50={r.ma50} | {';'.join(r.gate_reasons)}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
