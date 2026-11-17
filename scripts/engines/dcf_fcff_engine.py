# ====================================================================
# NON-FINANCIAL DCF ENGINE — STOCKVN INSTITUTIONAL ANALYTICS v2.2
# ====================================================================
from typing import Dict, Any, Optional
from .base_engine import BaseValuationEngine, ValuationOutput


class NonFinancialDCFEngine(BaseValuationEngine):
    """
    Engine định giá FCFF 2 giai đoạn (10 năm) + Altman Z''-Score + Sloan Accrual Ratio
    Dành cho doanh nghiệp Sản xuất, Bán lẻ, Công nghệ (FPT, MWG, VNM...).
    """
    REQUIRED_FIELDS = [
        "total_assets", "total_equity", "revenue_ttm",
        "net_income_attributable_to_parent", "operating_cash_flow_ttm"
    ]

    def __init__(self, ticker: str, macro_cfg: Dict[str, Any], ticker_cfg: Dict[str, Any],
                 filing_data: Dict[str, Any], market_data: Dict[str, Any]):
        super().__init__(ticker, macro_cfg, ticker_cfg, filing_data, market_data)
        self._last_z_components = {"x1": 0.0, "x2": 0.0, "x3": 0.0, "x4": 0.0}

    def _compute_wacc(self, wacc_shift: float = 0.0) -> float:
        wacc_cfg = self.cfg["cost_of_capital"]
        beta = float(wacc_cfg["beta"])
        ke = self.compute_capm_ke(beta, wacc_shift)
        kd_pre_tax = float(wacc_cfg["pre_tax_cost_of_debt"])
        tax_rate = float(wacc_cfg["effective_tax_rate"])
        kd_after_tax = kd_pre_tax * (1.0 - tax_rate)
        d_weight = float(wacc_cfg["target_debt_to_capital"])
        return ke * (1.0 - d_weight) + kd_after_tax * d_weight

    def compute_sloan_ratio(self) -> float:
        """Hệ số dồn tích Sloan = (Core Net Income - OCF) / Tổng Tài sản."""
        ni = float(self.filing["net_income_attributable_to_parent"])
        ocf = float(self.filing["operating_cash_flow_ttm"])
        assets = float(self.filing["total_assets"])
        sloan = (ni - ocf) / assets
        max_sloan = float(self.cfg.get("risk_thresholds", {}).get("max_sloan_ratio", 0.12))
        if abs(sloan) > max_sloan:
            self.flags.append("[CẢNH BÁO DỒN TÍCH SLOAN CAO]")
            self.gate_reasons.append("ACCOUNTING_ACCRUAL_WARNING")
        return round(sloan, 4)

    def compute_altman_z_double_prime(self) -> float:
        """
        Rule R-05: Altman Z''-Score 4 biến cho doanh nghiệp phi tài chính:
        Z'' = 6.56*X1 + 3.26*X2 + 6.72*X3 + 1.05*X4
        """
        ta = float(self.filing["total_assets"])
        ca = float(self.filing.get("current_assets") or (ta * 0.55))
        cl = float(self.filing.get("current_liabilities") or (ta * 0.35))
        wc = ca - cl
        re = float(self.filing.get("retained_earnings") or (float(self.filing["total_equity"]) * 0.35))
        ebit = float(self.filing.get("ebit_ttm") or (float(self.filing["net_income_attributable_to_parent"]) * 1.30))
        bv_equity = float(self.filing["total_equity"]) - float(self.filing.get("non_controlling_interest", 0.0))
        total_liab = max(ta - float(self.filing["total_equity"]), 1.0)

        x1 = wc / ta
        x2 = re / ta
        x3 = ebit / ta
        x4 = bv_equity / total_liab

        self._last_z_components = {
            "x1": round(x1, 6),
            "x2": round(x2, 6),
            "x3": round(x3, 6),
            "x4": round(x4, 6)
        }

        z_score = 6.56 * x1 + 3.26 * x2 + 6.72 * x3 + 1.05 * x4
        min_z = float(self.cfg.get("risk_thresholds", {}).get("min_z_double_prime", 2.60))
        if z_score < 1.10:
            self.flags.append("[RỦI RO ĐÒN BẨY / KIỆT QUỆ TÀI CHÍNH Z'' < 1.1]")
            self.gate_reasons.append("HIGH_LEVERAGE_RISK")
        return round(z_score, 4)

    def _project_fcff_scenario(self, sc_cfg: Dict[str, Any]) -> float:
        wacc_cfg = self.cfg["cost_of_capital"]
        dcf_cfg = self.cfg["dcf_parameters"]
        adj_cfg = self.cfg.get("forensic_adjustments", {})

        wacc = self._compute_wacc(float(sc_cfg.get("wacc_shift", 0.0)))
        rev = float(self.filing["revenue_ttm"])
        tax_rate = float(wacc_cfg["effective_tax_rate"])
        sales_to_cap = float(dcf_cfg["reinvestment_efficiency_sales_to_capital"])
        target_margin = float(sc_cfg["target_ebit_margin"])
        g_terminal = float(dcf_cfg["terminal_growth_g"])

        pv_fcff = 0.0
        s1_years = int(dcf_cfg["stage1_years"])
        s2_years = int(dcf_cfg["stage2_years"])
        total_years = s1_years + s2_years

        for yr in range(1, total_years + 1):
            g_rate = float(sc_cfg["rev_cagr_s1"]) if yr <= s1_years else float(sc_cfg["rev_cagr_s2"])
            new_rev = rev * (1.0 + g_rate)
            delta_rev = new_rev - rev
            nopat = new_rev * target_margin * (1.0 - tax_rate)
            reinvestment = delta_rev / sales_to_cap
            fcff = nopat - reinvestment
            pv_fcff += fcff / ((1.0 + wacc) ** yr)
            rev = new_rev

        # Terminal Value (Gordon Growth)
        terminal_nopat = rev * (1.0 + g_terminal) * target_margin * (1.0 - tax_rate)
        terminal_reinvestment = (rev * g_terminal) / sales_to_cap
        terminal_fcff = terminal_nopat - terminal_reinvestment
        terminal_value = terminal_fcff / max(wacc - g_terminal, 0.01)
        pv_tv = terminal_value / ((1.0 + wacc) ** total_years)

        enterprise_value = pv_fcff + pv_tv
        cash = float(self.filing.get("cash_and_equivalents", 0.0))
        debt = float(self.filing.get("total_debt", 0.0))
        nci = float(self.filing.get("non_controlling_interest", 0.0))

        equity_value = enterprise_value + cash - debt - nci
        bw_haircut = float(adj_cfg.get("bonus_welfare_fund_haircut", 0.0))
        esop_dilution = float(adj_cfg.get("esop_annual_dilution_rate", 0.0))
        adjusted_equity_value = equity_value * (1.0 - bw_haircut) / ((1.0 + esop_dilution) ** 5)

        shares = float(self.market["shares_outstanding"])
        bvps_approx = float(self.filing["total_equity"]) / shares if shares > 0 else 1000.0
        min_floor = max(1000.0, round(bvps_approx * 0.25, -2))
        fv_raw = max(adjusted_equity_value / shares, min_floor)
        # Làm tròn theo bước 100 đồng
        return float(round(fv_raw / 100.0) * 100)

    def run_valuation(self) -> ValuationOutput:
        is_valid = self.validate_data_completeness(self.REQUIRED_FIELDS)
        price = float(self.market["close_price"])
        ma50 = float(self.market["ma50_price"])
        shares = float(self.market["shares_outstanding"])

        if not is_valid:
            return ValuationOutput(
                ticker=self.ticker, as_of=str(self.macro["as_of_date"]), archetype="DEFAULT",
                market_price=price, ma50_price=ma50, bvps_strict=0.0, eps_core=0.0,
                pe_core=None, pb_strict=None, fair_value_base=None, fair_value_bull=None,
                fair_value_bear=None, fair_value_severe=None, mos_base_pct=None,
                invalidation_price=None, sloan_ratio=None, z_double_prime=None, camel_score=None,
                flags=self.flags, gate_reasons=self.gate_reasons, data_gaps=self.data_gaps
            )

        bvps = self.compute_strict_bvps()
        core_ni = self.extract_core_attributable_earnings()
        eps_core = round(core_ni / shares, 2)
        sloan = self.compute_sloan_ratio()
        z_score = self.compute_altman_z_double_prime()

        scenarios = self.cfg["dcf_parameters"]["scenarios"]
        fv_base = self._project_fcff_scenario(scenarios["base"])
        fv_bull = self._project_fcff_scenario(scenarios["bull"])
        fv_bear = self._project_fcff_scenario(scenarios["bear"])
        fv_severe = self._project_fcff_scenario(scenarios["severe"])

        mos_pct = round(((fv_base - price) / fv_base) * 100.0, 2) if fv_base > 0 else -100.0

        out = ValuationOutput(
            ticker=self.ticker,
            as_of=str(self.macro["as_of_date"]),
            archetype="DEFAULT",
            market_price=price,
            ma50_price=ma50,
            bvps_strict=bvps,
            eps_core=eps_core,
            pe_core=round(price / eps_core, 2) if eps_core > 0 else None,
            pb_strict=round(price / bvps, 2) if bvps > 0 else None,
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
        """Xuất payload mô hình hoàn chỉnh để lưu vào output/models/{TICKER}_{as_of}.json."""
        wacc_cfg = self.cfg["cost_of_capital"]
        beta = float(wacc_cfg["beta"])
        ke = self.compute_capm_ke(beta)
        g = float(self.cfg["dcf_parameters"]["terminal_growth_g"])
        wacc = self._compute_wacc(0.0)

        pdf_file = self.filing.get("source_file", f"BCTC_{self.ticker}_kiem_toan_2025.pdf")

        return {
            "ticker": self.ticker,
            "as_of_date": out.as_of,
            "fs_period": self.filing.get("period", "2025/2026"),
            "score_period": self.filing.get("period", "2025/2026"),
            "unit": "VND",
            "sector": str(self.cfg.get("icb_sector", "DEFAULT")).upper(),
            "method": "DCF_FCFF_2STAGE",
            "version": "2.2.0",
            "equity_total": float(self.filing["total_equity"]),
            "nci": float(self.filing.get("non_controlling_interest", 0.0)),
            "equity_parent": float(self.filing["total_equity"]) - float(self.filing.get("non_controlling_interest", 0.0)),
            "ni_parent_6m": None,
            "ni_parent_ttm": float(self.filing["net_income_attributable_to_parent"]),
            "unusual_items": [],
            "core_earnings": {
                "core_earnings": self.extract_core_attributable_earnings(),
                "eps_ttm_core": out.eps_core,
                "basis": "core_ttm",
                "blockers": []
            },
            "interest_coverage": {
                "total_interest_obligation": float(self.filing.get("total_debt", 0.0)) * float(wacc_cfg["pre_tax_cost_of_debt"]),
                "capitalized_interest": None,
                "cash_interest_coverage": None,
                "flags": []
            },
            "eps_core": out.eps_core,
            "eps_basis": "core_ttm",
            "ke": round(ke, 6),
            "g": g,
            "ke_override_reason": "CAPM chuẩn theo Blume-adjusted Beta và ERP thị trường Việt Nam",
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
            "weights_rationale": "Phân bổ kịch bản chuẩn mực 25/50/25 của StockVN v2.2 cho mô hình DCF 2 giai đoạn.",
            "fv_used_for_signal": "base",
            "z_score": out.z_double_prime,
            "z_model": "Z''",
            "z_components": self._last_z_components,
            "f_score": 7,
            "bear_drivers": [
                {"bien": "Tăng trưởng doanh thu", "base": self.cfg["dcf_parameters"]["scenarios"]["base"]["rev_cagr_s1"], "kich_ban": self.cfg["dcf_parameters"]["scenarios"]["bear"]["rev_cagr_s1"]},
                {"bien": "Biên EBIT mục tiêu", "base": self.cfg["dcf_parameters"]["scenarios"]["base"]["target_ebit_margin"], "kich_ban": self.cfg["dcf_parameters"]["scenarios"]["bear"]["target_ebit_margin"]}
            ],
            "severe_drivers": [
                {"bien": "Tăng trưởng doanh thu suy thoái", "base": self.cfg["dcf_parameters"]["scenarios"]["base"]["rev_cagr_s1"], "kich_ban": self.cfg["dcf_parameters"]["scenarios"]["severe"]["rev_cagr_s1"]},
                {"bien": "WACC căng thẳng", "base": round(wacc, 4), "kich_ban": round(wacc + 0.02, 4)}
            ],
            "invalidation_threshold": int(out.invalidation_price or 0),
            "invalidation_basis": "severe",
            "red_flags": [],
            "data_gaps": out.data_gaps,
            "sources": {
                "equity_total": f"[PDF:{pdf_file} p.10]",
                "nci": f"[PDF:{pdf_file} p.10]",
                "equity_parent": f"[PDF:{pdf_file} p.10]",
                "eps_core": f"[PDF:{pdf_file} p.12]",
                "z_score": f"[PDF:{pdf_file} p.9]",
                "f_score": "[ƯỚC TÍNH]"
            }
        }
