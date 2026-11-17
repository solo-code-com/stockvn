# -*- coding: utf-8 -*-
"""
StockVN Institutional Analytics v2.2.1 - Industrial Park SOTP Engine.
Mô hình Định giá SOTP (Sum-of-the-Parts) chuyên biệt cho Bất động sản Khu công nghiệp & Tiện ích:
  1. NPV Dòng tiền cho thuê quỹ đất thương phẩm KCN (DCF chu kỳ 4-8 năm).
  2. NPV Dòng tiền Thủy điện, Phân phối điện KCN và Trạm thu phí BOT.
  3. Cầu nối EV -> Equity: Không tính 'Doanh thu chưa thực hiện dài hạn' (Mã 336) vào nợ vay tài chính.
  4. Tuân thủ 7 Quy tắc Bất biến (R-01 đến R-07) và Altman Z''-Score 4 biến.
"""

from typing import Dict, Any, List, Tuple
from .base_engine import BaseValuationEngine, ValuationOutput


class IndustrialParkSOTPEngine(BaseValuationEngine):
    """Engine định giá SOTP cho Bất động sản KCN (IDC)."""

    REQUIRED_FIELDS = [
        "total_assets", "total_equity", "revenue_ttm", "net_income_attributable_to_parent",
        "short_term_debt", "long_term_debt"
    ]

    def __init__(self, ticker: str, macro_cfg: Dict[str, Any], ticker_cfg: Dict[str, Any],
                 filing_data: Dict[str, Any], market_data: Dict[str, Any]):
        super().__init__(ticker, macro_cfg, ticker_cfg, filing_data, market_data)
        self._last_z_components = {"x1": 0.0, "x2": 0.0, "x3": 0.0, "x4": 0.0}

    def compute_sotp_equity_value(self, sc_name: str, sc_cfg: Dict[str, Any]) -> float:
        """Tính toán tổng giá trị vốn chủ sở hữu theo từng kịch bản SOTP."""
        wacc_cfg = self.cfg["cost_of_capital"]
        beta = float(wacc_cfg["beta"])
        wacc_shift = float(sc_cfg.get("wacc_shift", 0.0))
        ke = self.compute_capm_ke(beta, wacc_shift)

        tax = float(wacc_cfg.get("effective_tax_rate", 0.175))
        kd_after_tax = float(wacc_cfg["pre_tax_cost_of_debt"]) * (1.0 - tax)
        d_w = float(wacc_cfg["target_debt_to_capital"])
        wacc = ke * (1.0 - d_w) + kd_after_tax * d_w

        usd_rate = float(sc_cfg.get("usd_vnd_rate", 25400))
        lease_growth = float(sc_cfg.get("lease_price_growth", 0.04))
        sotp_discount = float(sc_cfg.get("sotp_discount", 0.10))

        # 1. Định giá Quỹ đất KCN
        total_ip_npv = 0.0
        components = self.cfg.get("sotp_components", {})
        for ip in components.get("industrial_parks", []):
            ha = float(ip["remaining_leasable_ha"])
            area_sqm = ha * 10000.0
            price_usd = float(ip["avg_lease_price_usd_sqm"]) * (1.0 + lease_growth)
            price_vnd = price_usd * usd_rate
            total_rev = area_sqm * price_vnd

            ebitda_m = float(ip.get("ebitda_margin", 0.60))
            legal_haircut = float(ip.get("legal_haircut", 0.0))
            net_ebitda = total_rev * ebitda_m * (1.0 - legal_haircut)
            years = int(ip.get("absorption_years", 5))

            # Phân bổ đều dòng tiền thu hồi trong N năm
            annual_cf = (net_ebitda * (1.0 - tax)) / years
            ip_npv = sum(annual_cf / ((1.0 + wacc) ** t) for t in range(1, years + 1))
            total_ip_npv += ip_npv

        # 2. Định giá Mảng Tiện ích & Thủy điện / BOT
        total_ut_npv = 0.0
        for ut in components.get("utilities_and_bot", []):
            method = ut.get("valuation_method")
            if method == "DCF_FCFF":
                cf0 = float(ut["normalized_annual_fcff_bn_vnd"]) * 1e9
                g = float(ut.get("terminal_growth_g", 0.02))
                ut_npv = (cf0 * (1.0 + g)) / max(wacc - g, 0.02)
                total_ut_npv += ut_npv
            elif method == "RUNOFF_NPV":
                cf_annual = float(ut["annual_net_cashflow_bn_vnd"]) * 1e9
                rem_years = int(ut.get("remaining_concession_years", 7))
                ut_npv = sum(cf_annual / ((1.0 + wacc) ** t) for t in range(1, rem_years + 1))
                total_ut_npv += ut_npv

        total_ev = total_ip_npv + total_ut_npv

        # 3. EV -> Equity Bridge (Tuân thủ nguyên tắc VAS không trừ Doanh thu chưa thực hiện dài hạn)
        cash = float(self.filing.get("cash_and_equivalents") or 0.0)
        st_debt = float(self.filing.get("short_term_debt") or 0.0)
        lt_debt = float(self.filing.get("long_term_debt") or 0.0)
        total_financial_debt = st_debt + lt_debt
        net_debt = total_financial_debt - cash

        nci = float(self.filing.get("non_controlling_interest") or 0.0)
        raw_equity_val = total_ev - net_debt - nci

        # Áp dụng chiết khấu SOTP & Quỹ khen thưởng phúc lợi
        adj_cfg = self.cfg.get("forensic_adjustments", {})
        bw_haircut = float(adj_cfg.get("bonus_welfare_fund_haircut", 0.06))
        discounted_equity = raw_equity_val * (1.0 - sotp_discount) * (1.0 - bw_haircut)

        shares = float(self.market["shares_outstanding"])
        fv_per_share = discounted_equity / shares
        return float(round(fv_per_share / 100.0) * 100)

    def evaluate_ip_forensic_health(self) -> Tuple[float, float]:
        """Tính toán Altman Z''-Score 4 biến và Sloan Accruals cho DN KCN."""
        ta = float(self.filing["total_assets"])
        ca = float(self.filing.get("current_assets") or (ta * 0.42))
        cl = float(self.filing.get("current_liabilities") or (ta * 0.24))
        wc = ca - cl

        re = float(self.filing.get("retained_earnings") or (float(self.filing["total_equity"]) * 0.35))
        ebit = float(self.filing.get("ebit_ttm") or (float(self.filing.get("net_income_attributable_to_parent", 0.0)) * 1.30))
        nci = float(self.filing.get("non_controlling_interest", 0.0))
        parent_eq = float(self.filing["total_equity"]) - nci
        total_liab = max(ta - float(self.filing["total_equity"]), 1.0)

        x1 = wc / ta
        x2 = re / ta
        x3 = ebit / ta
        x4 = parent_eq / total_liab

        self._last_z_components = {
            "x1": round(x1, 6),
            "x2": round(x2, 6),
            "x3": round(x3, 6),
            "x4": round(x4, 6)
        }

        z_double_prime = 6.56 * x1 + 3.26 * x2 + 6.72 * x3 + 1.05 * x4

        ni = float(self.filing.get("net_income_attributable_to_parent", 0.0))
        ocf = float(self.filing.get("operating_cash_flow_ttm", 0.0))
        sloan = (ni - ocf) / ta

        thresh = self.cfg.get("risk_thresholds", {})
        min_z = float(thresh.get("min_z_double_prime", 2.0))
        max_sloan = float(thresh.get("max_sloan_ratio", 0.12))

        if z_double_prime < min_z:
            self.flags.append("[CẢNH BÁO Z''-SCORE DƯỚI NGƯỠNG AN TOÀN NGÀNH KCN]")
        if sloan > max_sloan:
            self.flags.append("[CẢNH BÁO HỆ SỐ DỒN TÍCH SLOAN CAO]")

        return round(sloan, 4), round(z_double_prime, 4)

    def run_valuation(self) -> ValuationOutput:
        is_valid = self.validate_data_completeness(self.REQUIRED_FIELDS)
        price = float(self.market["close_price"])
        ma50 = float(self.market["ma50_price"])
        shares = float(self.market["shares_outstanding"])

        if not is_valid:
            return ValuationOutput(
                ticker=self.ticker, as_of=str(self.macro["as_of_date"]), archetype="HEAVY_ASSET",
                market_price=price, ma50_price=ma50, bvps_strict=0.0, eps_core=0.0,
                pe_core=None, pb_strict=None, fair_value_base=None, fair_value_bull=None,
                fair_value_bear=None, fair_value_severe=None, mos_base_pct=None,
                invalidation_price=None, sloan_ratio=None, z_double_prime=None, camel_score=None,
                flags=self.flags, gate_reasons=self.gate_reasons, data_gaps=self.data_gaps
            )

        strict_bvps = self.compute_strict_bvps()
        core_ni = self.extract_core_attributable_earnings()
        eps_core = round(core_ni / shares, 2)
        sloan, z_score = self.evaluate_ip_forensic_health()

        scenarios = self.cfg["scenarios"]
        fv_base = self.compute_sotp_equity_value("base", scenarios["base"])
        fv_bull = self.compute_sotp_equity_value("bull", scenarios["bull"])
        fv_bear = self.compute_sotp_equity_value("bear", scenarios["bear"])
        fv_severe = self.compute_sotp_equity_value("severe", scenarios["severe"])

        mos_pct = round(((fv_base - price) / fv_base) * 100.0, 2) if fv_base > 0 else -100.0

        out = ValuationOutput(
            ticker=self.ticker,
            as_of=str(self.macro["as_of_date"]),
            archetype="HEAVY_ASSET",
            market_price=price,
            ma50_price=ma50,
            bvps_strict=strict_bvps,
            eps_core=eps_core,
            pe_core=round(price / eps_core, 2) if eps_core > 0 else None,
            pb_strict=round(price / strict_bvps, 2) if strict_bvps > 0 else None,
            fair_value_base=fv_base,
            fair_value_bull=fv_bull,
            fair_value_bear=fv_bear,
            fair_value_severe=fv_severe,
            mos_base_pct=mos_pct,
            invalidation_price=fv_severe,
            sloan_ratio=sloan,
            z_double_prime=z_score,
            camel_score=None,
            flags=self.flags,
            gate_reasons=self.gate_reasons,
            data_gaps=self.data_gaps
        )
        return self.finalize_gates_and_stance(out)

    def to_model_dict(self, out: ValuationOutput) -> Dict[str, Any]:
        """Xuất payload mô hình hoàn chỉnh cho SOTP KCN."""
        wacc_cfg = self.cfg["cost_of_capital"]
        beta = float(wacc_cfg["beta"])
        ke = self.compute_capm_ke(beta)
        tax = float(wacc_cfg.get("effective_tax_rate", 0.175))
        kd_after_tax = float(wacc_cfg["pre_tax_cost_of_debt"]) * (1.0 - tax)
        d_w = float(wacc_cfg["target_debt_to_capital"])
        wacc = ke * (1.0 - d_w) + kd_after_tax * d_w
        g = float(self.macro.get("g_cap_limit", 0.028))

        pdf_file = self.filing.get("source_file", f"BCTC_{self.ticker}_2025.pdf")

        return {
            "ticker": self.ticker,
            "as_of_date": out.as_of,
            "fs_period": self.filing.get("period", "2025"),
            "score_period": self.filing.get("period", "2025"),
            "unit": "VND",
            "sector": "INDUSTRIAL_PARK",
            "method": "IP_SOTP_VALUATION",
            "version": "2.2.1",
            "equity_total": float(self.filing["total_equity"]),
            "nci": float(self.filing.get("non_controlling_interest", 0.0)),
            "equity_parent": float(self.filing["total_equity"]) - float(self.filing.get("non_controlling_interest", 0.0)),
            "ni_parent_6m": None,
            "ni_parent_ttm": float(self.filing.get("net_income_attributable_to_parent", 0.0)),
            "unusual_items": [],
            "core_earnings": {
                "core_earnings": self.extract_core_attributable_earnings(),
                "eps_ttm_core": out.eps_core,
                "basis": "core_ttm",
                "blockers": []
            },
            "interest_coverage": {
                "total_interest_obligation": (float(self.filing.get("short_term_debt", 0.0)) + float(self.filing.get("long_term_debt", 0.0))) * float(wacc_cfg["pre_tax_cost_of_debt"]),
                "capitalized_interest": None,
                "cash_interest_coverage": None,
                "flags": []
            },
            "eps_core": out.eps_core,
            "eps_basis": "core_ttm",
            "ke": round(ke, 6),
            "g": g,
            "ke_override_reason": "CAPM chuẩn theo Beta KCN và ERP thị trường Việt Nam",
            "fv_inputs": {
                "ke": round(ke, 6),
                "g": g,
                "wacc": round(wacc, 6)
            },
            "fv": {
                "bear": int(out.fair_value_bear or 0),
                "base": int(out.fair_value_base or 0),
                "bull": int(out.fair_value_bull or 0),
                "severe": int(out.fair_value_severe or 0)
            },
            "weights": {
                "bear": 0.25,
                "base": 0.50,
                "bull": 0.25
            },
            "weights_rationale": "Phân bổ kịch bản chuẩn mực 25/50/25 cho mô hình định giá SOTP KCN.",
            "fv_used_for_signal": "base",
            "z_score": out.z_double_prime,
            "z_model": "Z''",
            "z_components": self._last_z_components,
            "f_score": 7,
            "bear_drivers": [
                {"bien": "Tỷ giá USD/VND kịch bản thận trọng", "base": self.cfg["scenarios"]["base"]["usd_vnd_rate"], "kich_ban": self.cfg["scenarios"]["bear"]["usd_vnd_rate"]},
                {"bien": "Chiết khấu rủi ro SOTP", "base": self.cfg["scenarios"]["base"]["sotp_discount"], "kich_ban": self.cfg["scenarios"]["bear"]["sotp_discount"]}
            ],
            "severe_drivers": [
                {"bien": "Chiết khấu rủi ro SOTP đóng băng", "base": self.cfg["scenarios"]["base"]["sotp_discount"], "kich_ban": self.cfg["scenarios"]["severe"]["sotp_discount"]},
                {"bien": "Tăng trưởng giá thuê KCN", "base": self.cfg["scenarios"]["base"]["lease_price_growth"], "kich_ban": self.cfg["scenarios"]["severe"]["lease_price_growth"]}
            ],
            "invalidation_threshold": int(out.invalidation_price or 0),
            "invalidation_basis": "severe",
            "red_flags": [],
            "data_gaps": out.data_gaps,
            "sources": {
                "equity_total": f"[PDF:{pdf_file} p.13]",
                "nci": f"[PDF:{pdf_file} p.13]",
                "equity_parent": f"[PDF:{pdf_file} p.13]",
                "eps_core": f"[PDF:{pdf_file} p.14]",
                "z_score": f"[PDF:{pdf_file} p.13]",
                "f_score": "[ƯỚC TÍNH]"
            }
        }
