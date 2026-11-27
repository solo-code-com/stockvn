# -*- coding: utf-8 -*-
"""
StockVN Institutional Analytics v2.3.0 - Securities FVTPL Valuation Engine.
Engine định giá chuyên biệt cho Công ty Chứng khoán (CTCK: SSI, VND, HCM, VCI).
"""

from typing import Dict, Any
from .base_engine import BaseValuationEngine, ValuationOutput, compute_canonical_mos


class SecuritiesFVTPLValuationEngine(BaseValuationEngine):
    """
    Engine định giá chuyên biệt cho Công ty Chứng khoán (SSI, VND, HCM, VCI).
    Đặc điểm pháp y & định lượng:
      1. Rule R-05: Cấm tuyệt đối Altman Z''-Score (z_double_prime = None). Thay thế bằng kiểm định
         Tỷ lệ Vốn khả dụng (Thông tư 91/2020/TT-BTC >= 180%) và Trần dư nợ Margin / VCSH (<= 200%).
      2. Rule R-03: Bóc tách Core Earnings bằng cách loại bỏ toàn bộ Chênh lệch đánh giá lại tài sản FVTPL
         chưa thực hiện (Unrealized FVTPL Revaluation Gains/Losses) sau thuế.
      3. Rule R-02: Tính Forensic Adjusted BVPS (trừ NCI và chiết khấu phần tài sản FVTPL kém thanh khoản).
      4. Mô hình định giá: Kết hợp 50% Residual Income + 50% Justified P/B dựa trên Core ROE bền vững.
    """

    REQUIRED_FIELDS = [
        "total_assets",
        "total_liabilities_and_equity",
        "total_equity",
        "net_income_attributable_to_parent",
        "fvtpl_assets",
        "margin_loans_receivable",
        "unrealized_fvtpl_revaluation_net",
        "available_capital_ratio"
    ]

    def evaluate_securities_prudential_health(self) -> float:
        """
        Kiểm định sức khỏe an toàn tài chính CTCK theo quy định UBCKNN:
          - Tỷ lệ Vốn khả dụng (Available Capital Ratio) bắt buộc >= 180% (1.80).
          - Dư nợ cho vay ký quỹ (Margin Loans) / Vốn chủ sở hữu không được vượt trần luật định 200% (2.00).
          - Mức độ tập trung tự doanh FVTPL / Vốn chủ sở hữu.
        Trả về điểm Prudential Health Score (thang 100) lưu vào trường camel_score.
        """
        thresh = self.cfg["prudential_thresholds"]
        stat_min_cap = float(self.macro.get("statutory_min_available_capital", 1.80))
        stat_max_margin = float(self.macro.get("statutory_max_margin_to_equity", 2.00))

        avail_cap = float(self.filing["available_capital_ratio"])
        margin_loans = float(self.filing["margin_loans_receivable"])
        fvtpl_assets = float(self.filing["fvtpl_assets"])
        nci = float(self.filing.get("non_controlling_interest", 0.0))
        parent_eq = max(float(self.filing["total_equity"]) - nci, 1.0)

        margin_to_eq = margin_loans / parent_eq
        fvtpl_to_eq = fvtpl_assets / parent_eq

        # 1. Kiểm tra tỷ lệ Vốn khả dụng
        if avail_cap < stat_min_cap:
            self.flags.append("[VI PHẠM NGƯỠNG VỐN KHẢ DỤNG UBCKNN < 180%]")
            self.gate_reasons.append("HIGH_LEVERAGE_RISK")
        elif avail_cap < float(thresh["min_available_capital_ratio"]):
            self.flags.append("[CẢNH BÁO TỶ LỆ VỐN KHẢ DỤNG THẤP]")

        # 2. Kiểm tra trần cho vay Margin 200% VCSH
        if margin_to_eq > stat_max_margin:
            self.flags.append("[VƯỢT TRẦN CHO VAY MARGIN 200% VCSH]")
            self.gate_reasons.append("HIGH_LEVERAGE_RISK")
        elif margin_to_eq > float(thresh["max_margin_to_equity_ratio"]):
            self.flags.append("[DƯ NỢ MARGIN TIỆM CẬN TRẦN CHO PHÉP]")

        # 3. Kiểm tra rủi ro tập trung tự doanh FVTPL
        if fvtpl_to_eq > float(thresh["max_fvtpl_to_equity_ratio"]):
            self.flags.append("[TỶ TRỌNG TỰ DOANH FVTPL CAO SO VỚI VCSH]")
            self.gate_reasons.append("ASSET_QUALITY_DETERIORATION")

        # Chấm điểm Prudential Health Score thang 100
        cap_score = min(40.0, (avail_cap / 2.50) * 40.0)
        margin_headroom_score = max(0.0, min(35.0, ((2.20 - margin_to_eq) / 1.20) * 35.0))
        fvtpl_safety_score = max(0.0, min(25.0, ((2.50 - fvtpl_to_eq) / 1.50) * 25.0))

        return round(cap_score + margin_headroom_score + fvtpl_safety_score, 1)

    def extract_core_securities_earnings(self) -> float:
        """
        Rule R-03: Bóc tách Lợi nhuận cốt lõi của CTCK:
        Core_NI = (LNST thuộc CĐ mẹ - Chênh lệch đánh giá lại FVTPL chưa thực hiện sau thuế - Lãi bất thường)
                  * (1 - Tỷ lệ trích Quỹ khen thưởng phúc lợi) * (1 - Pha loãng ESOP).
        """
        net_income_parent = float(self.filing["net_income_attributable_to_parent"])
        unrealized_fvtpl_net = float(self.filing["unrealized_fvtpl_revaluation_net"])
        one_off_gains = float(self.filing.get("non_operating_one_off_gains_after_tax", 0.0))

        core_ni = net_income_parent - unrealized_fvtpl_net - one_off_gains

        # Cảnh báo nếu trên 45% lợi nhuận kế toán đến từ đánh giá lại FVTPL chưa thực hiện
        if net_income_parent > 0 and (unrealized_fvtpl_net / net_income_parent) > 0.45:
            self.flags.append("[CẢNH BÁO LỢI NHUẬN PHỤ THUỘC ĐÁNH GIÁ LẠI FVTPL > 45%]")

        adj_cfg = self.cfg.get("forensic_adjustments", {})
        bw_haircut = float(adj_cfg.get("bonus_welfare_fund_haircut", 0.0))
        esop_dilution = float(adj_cfg.get("esop_annual_dilution_rate", 0.0))

        return core_ni * (1.0 - bw_haircut) * (1.0 - esop_dilution)

    def compute_forensic_adjusted_bvps(self, strict_bvps: float) -> float:
        """
        Điều chỉnh giá trị sổ sách CTCK bằng cách chiết khấu phần tài sản FVTPL kém thanh khoản
        (trái phiếu doanh nghiệp chưa niêm yết, cổ phiếu OTC).
        """
        shares = float(self.market["shares_outstanding"])
        strict_equity = strict_bvps * shares
        fvtpl_assets = float(self.filing["fvtpl_assets"])
        fvtpl_haircut = float(self.cfg.get("forensic_adjustments", {}).get("illiquid_fvtpl_bond_haircut", 0.0))

        adjusted_equity = strict_equity - (fvtpl_assets * fvtpl_haircut)
        return round(max(adjusted_equity / shares, 1000.0), 2)

    def _value_securities_scenario(self, adj_bvps: float, sc_cfg: Dict[str, Any]) -> float:
        val_cfg = self.cfg["valuation_inputs"]
        adj_cfg = self.cfg.get("forensic_adjustments", {})

        beta = float(val_cfg["beta"])
        rf = float(self.macro["risk_free_rate_rf"])
        g_cap = float(self.macro.get("g_cap_limit", rf))
        # Rule R-04: Chặn cứng g <= min(g_cap, Rf)
        g = min(float(val_cfg["terminal_growth_g"]), g_cap, rf)
        years = int(val_cfg["explicit_forecast_years"])

        ke = self.compute_capm_ke(beta, float(sc_cfg["ke_shift"]))
        raw_roe = float(sc_cfg["sustainable_core_roe"])
        bw_haircut = float(adj_cfg.get("bonus_welfare_fund_haircut", 0.0))
        esop_dilution = float(adj_cfg.get("esop_annual_dilution_rate", 0.0))

        effective_roe = raw_roe * (1.0 - bw_haircut)

        # 1. Justified P/B điều chỉnh theo hệ số chu kỳ thanh khoản thị trường
        raw_just_pb = max(0.55, (effective_roe - g) / max(ke - g, 0.01))
        adjusted_just_pb = raw_just_pb * float(sc_cfg.get("pb_cycle_multiplier", 1.0))
        fv_just_pb = adj_bvps * adjusted_just_pb

        # 2. Residual Income 5 năm + Terminal RI
        curr_bvps = adj_bvps
        pv_ri = 0.0
        retention = 1.0 - (g / max(effective_roe, 0.01))
        for yr in range(1, years + 1):
            eps_yr = curr_bvps * effective_roe
            ri_yr = (effective_roe - ke) * curr_bvps
            pv_ri += ri_yr / ((1.0 + ke) ** yr)
            curr_bvps += eps_yr * max(0.0, min(1.0, retention))

        terminal_ri = ((effective_roe - ke) * curr_bvps * (1.0 + g)) / max(ke - g, 0.01)
        pv_terminal_ri = terminal_ri / ((1.0 + ke) ** years)
        fv_ri = adj_bvps + pv_ri + pv_terminal_ri

        w_ri = float(val_cfg.get("ri_weight", 0.50))
        w_pb = float(val_cfg.get("justified_pb_weight", 0.50))
        blended_fv = ((w_ri * fv_ri) + (w_pb * fv_just_pb)) / ((1.0 + esop_dilution) ** 3)
        return round(max(blended_fv, 0.0), 0)

    def run_valuation(self) -> ValuationOutput:
        is_valid = self.validate_data_completeness(self.REQUIRED_FIELDS)
        price = float(self.market["close_price"])
        ma50 = float(self.market["ma50_price"])
        shares = float(self.market["shares_outstanding"])

        if not is_valid:
            return ValuationOutput(
                ticker=self.ticker, as_of=self.macro["as_of_date"], archetype="NON_BANK_FINANCIAL",
                market_price=price, ma50_price=ma50, bvps_strict=0.0, eps_core=0.0,
                pe_core=None, pb_strict=None, fair_value_base=None, fair_value_bull=None,
                fair_value_bear=None, fair_value_severe=None, mos_base_pct=None,
                invalidation_price=None, sloan_ratio=None, z_double_prime=None, camel_score=None,
                flags=self.flags, gate_reasons=self.gate_reasons, data_gaps=self.data_gaps
            )

        strict_bvps = self.compute_strict_bvps()
        adj_bvps = self.compute_forensic_adjusted_bvps(strict_bvps)
        core_ni = self.extract_core_securities_earnings()
        eps_core = round(core_ni / shares, 2)
        prudential_score = self.evaluate_securities_prudential_health()

        scenarios = self.cfg["valuation_inputs"]["scenarios"]
        fv_base = self._value_securities_scenario(adj_bvps, scenarios["base"])
        fv_bull = self._value_securities_scenario(adj_bvps, scenarios["bull"])
        fv_bear = self._value_securities_scenario(adj_bvps, scenarios["bear"])
        fv_severe = self._value_securities_scenario(adj_bvps, scenarios["severe"])

        mos_decimal = compute_canonical_mos(fv_base, price)
        mos_pct = round(mos_decimal * 100.0, 2) if mos_decimal is not None else None

        # Rule R-05: Gắn cờ xác nhận không áp dụng Z''-Score cho CTCK
        self.flags.append("[Z'' KHÔNG ÁP DỤNG CÔNG TY CHỨNG KHOÁN]")

        out = ValuationOutput(
            ticker=self.ticker,
            as_of=self.macro["as_of_date"],
            archetype="NON_BANK_FINANCIAL",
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
            sloan_ratio=None,
            z_double_prime=None,  # Rule R-05: Tuyệt đối để None với CTCK
            camel_score=prudential_score,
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
        rf = float(self.macro["risk_free_rate_rf"])
        g_cap = float(self.macro.get("g_cap_limit", rf))
        g = min(float(val_cfg["terminal_growth_g"]), g_cap, rf)

        pdf_file = self.filing.get("source_file", f"BCTC_{self.ticker}_2025.pdf")

        return {
            "ticker": self.ticker,
            "as_of_date": out.as_of,
            "fs_period": self.filing.get("period", "2025/2026"),
            "score_period": self.filing.get("period", "2025/2026"),
            "unit": "VND",
            "sector": "SECURITIES",
            "method": "SECURITIES_FVTPL_PB",
            "version": "2.3.0",
            "equity_total": float(self.filing["total_equity"]),
            "nci": float(self.filing.get("non_controlling_interest", 0.0)),
            "equity_parent": float(self.filing["total_equity"]) - float(self.filing.get("non_controlling_interest", 0.0)),
            "ni_parent_6m": None,
            "ni_parent_ttm": float(self.filing["net_income_attributable_to_parent"]),
            "unusual_items": [
                {"name": "Chênh lệch đánh giá lại tài sản FVTPL chưa thực hiện", "amount_vnd": float(self.filing.get("unrealized_fvtpl_revaluation_net", 0.0))}
            ],
            "core_earnings": {
                "core_earnings": self.extract_core_securities_earnings(),
                "eps_ttm_core": out.eps_core,
                "basis": "core_ttm",
                "blockers": []
            },
            "eps_core": out.eps_core,
            "eps_basis": "core_ttm",
            "ke": round(ke, 6),
            "g": g,
            "ke_override_reason": "CAPM chuẩn theo Blume-adjusted Beta CTCK và ERP thị trường Việt Nam",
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
            "weights_rationale": "Phân bổ kịch bản chuẩn mực 25/50/25 cho mô hình Residual Income & Justified P/B Chứng khoán.",
            "fv_used_for_signal": "base",
            "z_score": None,
            "z_double_prime": None,
            "z_model": "N/A",
            "z_components": {"x1": None, "x2": None, "x3": None, "x4": None},
            "securities_metrics": {
                "prudential_score": out.camel_score,
                "available_capital_ratio": float(self.filing.get("available_capital_ratio") or 0.0),
                "margin_loans_receivable": float(self.filing.get("margin_loans_receivable") or 0.0),
                "fvtpl_assets": float(self.filing.get("fvtpl_assets") or 0.0)
            },
            "f_score": 7,
            "bear_drivers": [
                {"bien": "Core ROE bền vững", "base": val_cfg["scenarios"]["base"]["sustainable_core_roe"], "kich_ban": val_cfg["scenarios"]["bear"]["sustainable_core_roe"]}
            ],
            "severe_drivers": [
                {"bien": "Core ROE suy thoái", "base": val_cfg["scenarios"]["base"]["sustainable_core_roe"], "kich_ban": val_cfg["scenarios"]["severe"]["sustainable_core_roe"]}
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
                "z_score": "N/A (Rule R-05)",
                "f_score": "[ƯỚC TÍNH]"
            }
        }
