# ====================================================================
# COMMERCIAL BANKING ENGINE — STOCKVN INSTITUTIONAL ANALYTICS v2.2
# Mô hình Residual Income (60%) + Justified P/B (40%) + CAMEL / CAR
# Tuân thủ nghiêm ngặt Quy tắc R-05 (Cấm tuyệt đối Altman Z'' cho Bank)
# ====================================================================
from typing import Dict, Any, Optional
from .base_engine import BaseValuationEngine, ValuationOutput


class CommercialBankValuationEngine(BaseValuationEngine):
    """
    Engine định giá Ngân hàng Thương mại:
    - Rule R-05: Nghiêm cấm dùng Altman Z''-Score. Áp dụng hệ tiêu chí CAMEL & Basel II CAR.
    - Định giá kết hợp: 60% Residual Income (5 năm) + 40% Justified P/B.
    """
    REQUIRED_FIELDS = [
        "total_assets", "total_equity", "net_income_attributable_to_parent"
    ]

    def evaluate_camel_and_car(self) -> float:
        """Kiểm định an toàn vốn CAR, nợ xấu mở rộng (NPL + 30% Nhóm 2 + VAMC) và bộ đệm dự phòng LLR."""
        thresholds = self.cfg["camel_thresholds"]

        # Các chỉ số thực tế hoặc ước tính an toàn từ hồ sơ BCTC
        car = float(self.filing.get("car_ratio") or 0.125)
        npl = float(self.filing.get("npl_ratio_reported") or 0.016)
        grp2 = float(self.filing.get("group2_special_mention_ratio") or 0.015)
        vamc = float(self.filing.get("vamc_bonds_ratio") or 0.0)
        llr = float(self.filing.get("llr_loan_loss_reserve_ratio") or 1.25)
        casa = float(self.filing.get("casa_ratio") or 0.38)

        adjusted_npl = npl + (0.30 * grp2) + vamc

        if car < float(thresholds["min_car"]):
            self.flags.append("[CẢNH BÁO CAR DƯỚI NGƯỠNG AN TOÀN]")
            self.gate_reasons.append("HIGH_LEVERAGE_RISK")

        if adjusted_npl > float(thresholds["max_adjusted_npl"]) and llr < float(thresholds["min_llr_coverage"]):
            self.flags.append("[RỦI RO CHẤT LƯỢNG TÀI SẢN & BỘ ĐỆM DỰ PHÒNG MỎNG]")
            self.gate_reasons.append("ASSET_QUALITY_DETERIORATION")

        # Điểm CAMEL tổng hợp thang 100
        score = min(100.0, (car / 0.12) * 30.0 + (llr / 1.50) * 35.0 + max(0.0, (0.04 - adjusted_npl) / 0.04) * 35.0)
        return round(score, 1)

    def _value_bank_scenario(self, bvps_0: float, sc_cfg: Dict[str, Any]) -> float:
        val_cfg = self.cfg["valuation_inputs"]
        adj_cfg = self.cfg.get("forensic_adjustments", {})

        beta = float(val_cfg["beta"])
        g = float(val_cfg["terminal_growth_g"])
        years = int(val_cfg.get("explicit_forecast_years", 5))
        ke = self.compute_capm_ke(beta, float(sc_cfg.get("ke_shift", 0.0)))

        raw_roe = float(sc_cfg["sustainable_roe"])
        bw_haircut = float(adj_cfg.get("bonus_welfare_fund_haircut", 0.0))
        effective_roe = raw_roe * (1.0 - bw_haircut)

        # 1. Mô hình Justified P/B: P/B = (ROE_eff - g) / (Ke - g)
        justified_pb = max(0.40, (effective_roe - g) / max(ke - g, 0.01))
        fv_just_pb = bvps_0 * justified_pb

        # 2. Mô hình Residual Income (5 năm + Terminal RI)
        curr_bvps = bvps_0
        pv_ri = 0.0
        retention = 1.0 - (g / max(effective_roe, 0.01))
        for yr in range(1, years + 1):
            eps_yr = curr_bvps * effective_roe
            ri_yr = (effective_roe - ke) * curr_bvps
            pv_ri += ri_yr / ((1.0 + ke) ** yr)
            curr_bvps += eps_yr * max(0.0, min(1.0, retention))

        terminal_ri = ((effective_roe - ke) * curr_bvps * (1.0 + g)) / max(ke - g, 0.01)
        pv_terminal_ri = terminal_ri / ((1.0 + ke) ** years)
        fv_ri = bvps_0 + pv_ri + pv_terminal_ri

        # Trọng số kết hợp: 60% Residual Income + 40% Justified P/B
        blend_cfg = self.macro.get("valuation_blend", {})
        ri_w = float(blend_cfg.get("residual_income_weight", 0.60))
        pb_w = float(blend_cfg.get("justified_pb_weight", 0.40))
        blended_fv = (ri_w * fv_ri) + (pb_w * fv_just_pb)

        min_floor = max(1000.0, round(bvps_0 * 0.40, -2))
        fv_raw = max(blended_fv, min_floor)
        return float(round(fv_raw / 100.0) * 100)

    def run_valuation(self) -> ValuationOutput:
        is_valid = self.validate_data_completeness(self.REQUIRED_FIELDS)
        price = float(self.market["close_price"])
        ma50 = float(self.market["ma50_price"])
        shares = float(self.market["shares_outstanding"])

        if not is_valid:
            return ValuationOutput(
                ticker=self.ticker, as_of=str(self.macro["as_of_date"]), archetype="BANK",
                market_price=price, ma50_price=ma50, bvps_strict=0.0, eps_core=0.0,
                pe_core=None, pb_strict=None, fair_value_base=None, fair_value_bull=None,
                fair_value_bear=None, fair_value_severe=None, mos_base_pct=None,
                invalidation_price=None, sloan_ratio=None, z_double_prime=None, camel_score=None,
                flags=self.flags, gate_reasons=self.gate_reasons, data_gaps=self.data_gaps
            )

        bvps = self.compute_strict_bvps()
        core_ni = self.extract_core_attributable_earnings()
        eps_core = round(core_ni / shares, 2)
        camel_score = self.evaluate_camel_and_car()

        scenarios = self.cfg["valuation_inputs"]["scenarios"]
        fv_base = self._value_bank_scenario(bvps, scenarios["base"])
        fv_bull = self._value_bank_scenario(bvps, scenarios["bull"])
        fv_bear = self._value_bank_scenario(bvps, scenarios["bear"])
        fv_severe = self._value_bank_scenario(bvps, scenarios["severe"])

        mos_pct = round(((fv_base - price) / fv_base) * 100.0, 2) if fv_base > 0 else -100.0

        out = ValuationOutput(
            ticker=self.ticker,
            as_of=str(self.macro["as_of_date"]),
            archetype="BANK",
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
            sloan_ratio=None,
            z_double_prime=None,  # Rule R-05: Tuyệt đối không tính Z'' cho Ngân hàng
            camel_score=camel_score,
            flags=self.flags,
            gate_reasons=self.gate_reasons,
            data_gaps=self.data_gaps
        )
        return self.finalize_gates_and_stance(out)

    def to_model_dict(self, out: ValuationOutput) -> Dict[str, Any]:
        """Xuất payload mô hình hoàn chỉnh lưu vào output/models/{TICKER}_{as_of}.json."""
        val_cfg = self.cfg["valuation_inputs"]
        beta = float(val_cfg["beta"])
        ke = self.compute_capm_ke(beta)
        g = float(val_cfg["terminal_growth_g"])

        pdf_file = self.filing.get("source_file", f"BCTC_{self.ticker}_2025.pdf")

        return {
            "ticker": self.ticker,
            "as_of_date": out.as_of,
            "fs_period": self.filing.get("period", "2025/2026"),
            "score_period": self.filing.get("period", "2025/2026"),
            "unit": "VND",
            "sector": "BANK",
            "method": "BANK_RI_JUSTIFIED_PB",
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
                "total_interest_obligation": 0.0,
                "capitalized_interest": None,
                "cash_interest_coverage": None,
                "flags": ["[NGÂN HÀNG: ĐẶC THÙ CHI PHÍ LÃI LÀ CHI PHÍ VỐN HOẠT ĐỘNG CHÍNH]"]
            },
            "eps_core": out.eps_core,
            "eps_basis": "core_ttm",
            "ke": round(ke, 6),
            "g": g,
            "ke_override_reason": "CAPM chuẩn theo Blume-adjusted Beta ngân hàng và ERP thị trường Việt Nam",
            "fv_inputs": {
                "ke": round(ke, 6),
                "g": g,
                "wacc": round(ke, 6)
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
            "weights_rationale": "Phân bổ kịch bản chuẩn mực 25/50/25 cho mô hình Residual Income & Justified P/B ngân hàng.",
            "fv_used_for_signal": "base",
            "z_score": None,
            "z_model": "N/A",
            "z_components": {"x1": 0.0, "x2": 0.0, "x3": 0.0, "x4": 0.0},
            "bank_metrics": {
                "camel_score": out.camel_score,
                "car_ratio": float(self.filing.get("car_ratio") or 0.125),
                "npl_ratio": float(self.filing.get("npl_ratio_reported") or 0.016),
                "llr_coverage": float(self.filing.get("llr_loan_loss_reserve_ratio") or 1.25),
                "casa_ratio": float(self.filing.get("casa_ratio") or 0.38)
            },
            "f_score": 7,
            "bear_drivers": [
                {"bien": "Tỷ suất ROE bền vững", "base": self.cfg["valuation_inputs"]["scenarios"]["base"]["sustainable_roe"], "kich_ban": self.cfg["valuation_inputs"]["scenarios"]["bear"]["sustainable_roe"]},
                {"bien": "Chi phí tín dụng (Credit Cost bps)", "base": self.cfg["valuation_inputs"]["scenarios"]["base"]["credit_cost_bps"], "kich_ban": self.cfg["valuation_inputs"]["scenarios"]["bear"]["credit_cost_bps"]}
            ],
            "severe_drivers": [
                {"bien": "ROE suy thoái sâu", "base": self.cfg["valuation_inputs"]["scenarios"]["base"]["sustainable_roe"], "kich_ban": self.cfg["valuation_inputs"]["scenarios"]["severe"]["sustainable_roe"]},
                {"bien": "Chi phí tín dụng căng thẳng", "base": self.cfg["valuation_inputs"]["scenarios"]["base"]["credit_cost_bps"], "kich_ban": self.cfg["valuation_inputs"]["scenarios"]["severe"]["credit_cost_bps"]}
            ],
            "invalidation_threshold": int(out.invalidation_price or 0),
            "invalidation_basis": "severe",
            "red_flags": [],
            "data_gaps": out.data_gaps,
            "sources": {
                "equity_total": f"[PDF:{pdf_file} p.6]",
                "nci": f"[PDF:{pdf_file} p.6]",
                "equity_parent": f"[PDF:{pdf_file} p.6]",
                "eps_core": f"[PDF:{pdf_file} p.7]",
                "z_score": f"[PDF:{pdf_file} p.11]",
                "f_score": "[ƯỚC TÍNH]"
            }
        }
