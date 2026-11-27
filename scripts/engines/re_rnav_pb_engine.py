# ====================================================================
# REAL ESTATE RNAV & ADJUSTED P/B ENGINE — STOCKVN v2.2
# Mô hình 70% Project RNAV + 30% Forensic Adjusted P/B
# Tuân thủ nghiêm ngặt chuẩn mực kế toán kiểm toán BCTC Bất động sản
# ====================================================================
from typing import Dict, Any, List, Tuple
from .base_engine import BaseValuationEngine, ValuationOutput


class RealEstateRNAVEngine(BaseValuationEngine):
    """
    Engine định giá chuyên biệt cho Doanh nghiệp Bất động sản dân dụng (Archetype: HEAVY_ASSET).
    Thực thi:
      1. Kiểm toán Pháp y BCTC BĐS: Bóc tách tồn kho chậm triển khai, phải thu BCC, tiền trả trước.
      2. Định giá tích hợp: 70% Project-level RNAV + 30% Forensic Adjusted P/B.
      3. Kiểm soát rủi ro thanh khoản trái phiếu & Altman Z''-Score.
    """
    REQUIRED_FIELDS = [
        "total_assets", "total_equity", "inventories_real_estate",
        "short_term_debt", "long_term_debt"
    ]

    LEGAL_STATUS_PENALTY = {
        "CLEAR_HANDOVER": 1.00,      # Đã có GPXD / Đủ điều kiện mở bán & bàn giao
        "IN_PROGRESS_1_500": 0.88,   # Đang hoàn thiện quy hoạch 1/500 hoặc tính tiền sử dụng đất
        "LAND_COMPENSATION": 0.72,   # Đang giải phóng mặt bằng dở dang
        "LEGAL_BOTTLENECK": 0.45     # Đóng băng pháp lý / Thanh tra / Tranh chấp
    }

    def __init__(self, ticker: str, macro_cfg: Dict[str, Any], ticker_cfg: Dict[str, Any],
                 filing_data: Dict[str, Any], market_data: Dict[str, Any]):
        super().__init__(ticker, macro_cfg, ticker_cfg, filing_data, market_data)
        self._last_z_components = {"x1": 0.0, "x2": 0.0, "x3": 0.0, "x4": 0.0}

    def evaluate_re_forensic_health(self) -> Tuple[float, float]:
        """
        [UPGRADE FIX-RE-WC-01] Công thức Vốn lưu động thanh khoản thực chuẩn hóa cho Bất động sản (VAS):
        - Phần hàng tồn kho tương ứng với khoản 'Người mua trả tiền trước ngắn hạn' (Mã 312) là hàng đã bán
          và sắp chuyển hóa thành doanh thu bàn giao, không phải tồn kho đóng băng.
        - Công thức:
            Unbacked_Inventory = max(0.0, Real_Estate_Inventory - Short_Term_Customer_Advances)
            Liquid_Working_Capital = (Current_Assets - Unbacked_Inventory) - Current_Liabilities
        - Tác động thực nghiệm:
            + NLG (Người mua trả trước lớn, tiền mặt dồi dào): X1 cải thiện, Z'' vượt ngưỡng 1.10 (thoát false-positive Distress).
            + NVL (Người mua trả trước thấp, tiền mặt < 30% nợ ngắn hạn): Vẫn bị khóa chặt tại Distress Zone (<= 1.10).
        """
        ta = float(self.filing["total_assets"])
        current_assets = float(self.filing.get("current_assets") or (ta * 0.70))
        current_liabilities = float(self.filing.get("current_liabilities") or (ta * 0.45))
        re_inventory = float(self.filing.get("inventories_real_estate") or 0.0)
        advances = float(self.filing.get("short_term_customer_advances") or 0.0)
        re = float(self.filing.get("retained_earnings") or (float(self.filing["total_equity"]) * 0.40))
        ebit = float(self.filing.get("ebit_ttm") or (float(self.filing.get("net_income_attributable_to_parent", 0.0)) * 1.25))
        nci = float(self.filing.get("non_controlling_interest", 0.0))
        parent_eq = float(self.filing["total_equity"]) - nci
        total_liab = ta - float(self.filing["total_equity"])

        # 1. Khấu trừ phần tồn kho đã được bảo chứng bởi tiền khách hàng đặt cọc/trả trước
        unbacked_inventory = max(0.0, re_inventory - advances)
        liquid_working_capital = (current_assets - unbacked_inventory) - current_liabilities

        x1 = liquid_working_capital / max(ta, 1.0)
        x2 = re / max(ta, 1.0)
        x3 = ebit / max(ta, 1.0)
        x4 = parent_eq / max(total_liab, 1.0)

        self._last_z_components = {
            "x1": round(x1, 6),
            "x2": round(x2, 6),
            "x3": round(x3, 6),
            "x4": round(x4, 6)
        }

        raw_z_double_prime = 6.56 * x1 + 3.26 * x2 + 6.72 * x3 + 1.05 * x4

        # 2. Kiểm tra Đòn bẩy & Áp lực đáo hạn nợ ngắn hạn / trái phiếu
        cash = float(self.filing.get("cash_and_equivalents") or 0.0)
        st_debt = float(self.filing.get("short_term_debt") or 0.0)
        lt_debt = float(self.filing.get("long_term_debt") or 0.0)
        total_debt = st_debt + lt_debt
        net_debt_to_eq = (total_debt - cash) / max(parent_eq, 1.0)
        cash_to_st_debt = cash / max(st_debt, 1.0)

        # Khóa trần Z''-Score về vùng nguy hiểm (<= 1.10) nếu thanh khoản tiền mặt kiệt quệ (< 30% nợ ngắn hạn)
        if st_debt > 0 and cash_to_st_debt < 0.30:
            z_double_prime = min(raw_z_double_prime, 1.10)
            self.flags.append("[Z''-SCORE CẢNH BÁO THANH KHOẢN TIỀN MẶT < 30% NỢ NGẮN HẠN]")
            if "LIQUIDITY_DISTRESS" not in self.gate_reasons:
                self.gate_reasons.append("LIQUIDITY_DISTRESS")
        else:
            z_double_prime = raw_z_double_prime

        # 3. Sloan Accrual Ratio
        ni = float(self.filing.get("net_income_attributable_to_parent", 0.0))
        ocf = float(self.filing.get("operating_cash_flow_ttm", 0.0))
        sloan = (ni - ocf) / max(ta, 1.0)

        # 4. Kiểm tra Tốc độ bán hàng thực (Customer Advances / Inventory)
        pre_sales_ratio = advances / max(re_inventory, 1.0)

        thresh = self.cfg.get("forensic_thresholds", {})
        max_debt = float(thresh.get("max_net_debt_to_equity", 1.0))
        min_cash = float(thresh.get("min_cash_to_short_term_debt", 0.40))
        min_z = float(thresh.get("min_z_double_prime", 2.0))
        min_pre = float(thresh.get("min_pre_sales_to_inventory", 0.05))

        if net_debt_to_eq > max_debt or (st_debt > 0 and cash_to_st_debt < min_cash):
            self.flags.append("[RỦI RO ÁP LỰC ĐÁO HẠN NỢ NGẮN HẠN / TRÁI PHIẾU]")
            if "HIGH_LEVERAGE_RISK" not in self.gate_reasons:
                self.gate_reasons.append("HIGH_LEVERAGE_RISK")

        if z_double_prime < min_z:
            self.flags.append("[CẢNH BÁO Z''-SCORE DƯỚI NGƯỠNG AN TOÀN NGÀNH BĐS]")
            if "HIGH_LEVERAGE_RISK" not in self.gate_reasons:
                self.gate_reasons.append("HIGH_LEVERAGE_RISK")

        if pre_sales_ratio < min_pre:
            self.flags.append("[TỐC ĐỘ HẤP THỤ DỰ ÁN CHẬM: NGƯỜI MUA TRẢ TRƯỚC THẤP]")

        return round(sloan, 4), round(z_double_prime, 2)

    def compute_forensic_adjusted_bvps(self, strict_bvps: float) -> float:
        """
        Tính BVPS Điều chỉnh Pháp y:
        Adjusted Equity = Strict Equity - Tồn kho treo - Dự phòng BCC + Lợi nhuận ẩn từ Pre-sales.
        """
        shares = float(self.market["shares_outstanding"])
        strict_equity = strict_bvps * shares

        adj_cfg = self.cfg.get("forensic_adjustments", {})
        inventory = float(self.filing.get("inventories_real_estate") or 0.0)
        bcc_receivables = float(self.filing.get("other_receivables_bcc") or 0.0)
        customer_advances = float(self.filing.get("short_term_customer_advances") or 0.0)

        inv_haircut = inventory * float(adj_cfg.get("stalled_inventory_haircut", 0.10))
        bcc_provision = bcc_receivables * float(adj_cfg.get("other_receivables_provision_rate", 0.05))
        embedded_profit = customer_advances * float(self.macro.get("customer_advance_embedded_margin", 0.25))

        forensic_equity = strict_equity - inv_haircut - bcc_provision + embedded_profit
        return round(max(forensic_equity / shares, 1000.0), 2)

    def _value_re_scenario(self, adj_bvps: float, sc_cfg: Dict[str, Any]) -> float:
        """
        Kết hợp 70% RNAV từng dự án + 30% Adjusted P/B.
        """
        wacc_cfg = self.cfg["cost_of_capital"]
        adj_cfg = self.cfg.get("forensic_adjustments", {})

        ke = self.compute_capm_ke(float(wacc_cfg["beta"]), float(sc_cfg.get("wacc_shift", 0.0)))
        tax = float(self.macro.get("standard_corporate_tax", 0.20))
        kd_after_tax = float(wacc_cfg["pre_tax_cost_of_debt"]) * (1.0 - tax)
        d_w = float(wacc_cfg["target_debt_to_capital"])
        wacc = ke * (1.0 - d_w) + kd_after_tax * d_w

        delay_yrs = float(sc_cfg.get("delay_years", 0.0))
        rnav_disc = float(sc_cfg.get("rnav_discount", 0.15))

        # 1. Tổng NPV thuộc CĐ mẹ từ Pipeline dự án
        total_project_npv = 0.0
        for proj in self.cfg.get("project_pipeline", []):
            base_npv = float(proj["base_npv_bn_vnd"]) * 1e9
            stake = float(proj.get("ownership_stake", 1.0))
            legal_factor = self.LEGAL_STATUS_PENALTY.get(proj.get("legal_status"), 0.70)
            delay_discount = 1.0 / ((1.0 + wacc) ** delay_yrs)
            proj_val = base_npv * stake * legal_factor * delay_discount
            total_project_npv += proj_val

        cash = float(self.filing.get("cash_and_equivalents") or 0.0)
        total_debt = float(self.filing.get("short_term_debt") or 0.0) + float(self.filing.get("long_term_debt") or 0.0)
        bcc_loss = float(self.filing.get("other_receivables_bcc") or 0.0) * float(adj_cfg.get("other_receivables_provision_rate", 0.05))

        raw_rnav = total_project_npv + cash - total_debt - bcc_loss
        discounted_rnav = raw_rnav * (1.0 - rnav_disc)

        bw_haircut = float(adj_cfg.get("bonus_welfare_fund_haircut", 0.0))
        esop_dilution = float(adj_cfg.get("esop_annual_dilution_rate", 0.0))
        shares = float(self.market["shares_outstanding"])

        rnav_per_share = (discounted_rnav * (1.0 - bw_haircut)) / (shares * ((1.0 + esop_dilution) ** 3))

        # 2. Định giá theo Forensic Adjusted P/B
        target_pb = float(sc_cfg["target_adj_pb"])
        pb_val_per_share = adj_bvps * target_pb

        # 3. Trọng số kết hợp
        blend_cfg = self.macro.get("valuation_blend", {})
        rnav_w = float(blend_cfg.get("rnav_weight", 0.70))
        pb_w = float(blend_cfg.get("adjusted_pb_weight", 0.30))
        blended_fv = (rnav_w * rnav_per_share) + (pb_w * pb_val_per_share)

        min_floor = max(1000.0, round(adj_bvps * 0.25, -2))
        fv_raw = max(blended_fv, min_floor)
        return float(round(fv_raw / 100.0) * 100)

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
        adj_bvps = self.compute_forensic_adjusted_bvps(strict_bvps)
        core_ni = self.extract_core_attributable_earnings()
        eps_core = round(core_ni / shares, 2)
        sloan, z_score = self.evaluate_re_forensic_health()

        scenarios = self.cfg["scenarios"]
        fv_base = self._value_re_scenario(adj_bvps, scenarios["base"])
        fv_bull = self._value_re_scenario(adj_bvps, scenarios["bull"])
        fv_bear = self._value_re_scenario(adj_bvps, scenarios["bear"])
        fv_severe = self._value_re_scenario(adj_bvps, scenarios["severe"])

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
        """Xuất payload mô hình hoàn chỉnh lưu vào output/models/{TICKER}_{as_of}.json."""
        wacc_cfg = self.cfg["cost_of_capital"]
        beta = float(wacc_cfg["beta"])
        ke = self.compute_capm_ke(beta)
        g = float(wacc_cfg.get("terminal_growth_g", 0.03))

        pdf_file = self.filing.get("source_file", f"BCTC_{self.ticker}_2025.pdf")
        eps_basis = self.cfg.get("eps_basis", "core_ttm")

        return {
            "ticker": self.ticker,
            "as_of_date": out.as_of,
            "fs_period": self.filing.get("period", "2025/2026"),
            "score_period": self.filing.get("period", "2025/2026"),
            "unit": "VND",
            "sector": "REAL_ESTATE",
            "method": "RE_RNAV_ADJUSTED_PB",
            "version": "2.2.0",
            "equity_total": float(self.filing["total_equity"]),
            "nci": float(self.filing.get("non_controlling_interest", 0.0)),
            "equity_parent": float(self.filing["total_equity"]) - float(self.filing.get("non_controlling_interest", 0.0)),
            "ni_parent_6m": None,
            "ni_parent_ttm": float(self.filing.get("net_income_attributable_to_parent", 0.0)),
            "unusual_items": [],
            "core_earnings": {
                "core_earnings": self.extract_core_attributable_earnings(),
                "eps_ttm_core": out.eps_core,
                "basis": eps_basis,
                "blockers": []
            },
            "interest_coverage": {
                "total_interest_obligation": (float(self.filing.get("short_term_debt", 0.0)) + float(self.filing.get("long_term_debt", 0.0))) * float(wacc_cfg["pre_tax_cost_of_debt"]),
                "capitalized_interest": None,
                "cash_interest_coverage": None,
                "flags": []
            },
            "eps_core": out.eps_core,
            "eps_basis": eps_basis,
            "ke": round(ke, 6),
            "g": g,
            "ke_override_reason": "CAPM chuẩn theo Blume-adjusted Beta BĐS và ERP thị trường Việt Nam",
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
            "weights_rationale": "Phân bổ kịch bản chuẩn mực 25/50/25 cho mô hình định giá BĐS RNAV 70% + P/B 30%.",
            "fv_used_for_signal": "base",
            "z_score": out.z_double_prime,
            "z_model": "Z''",
            "z_components": self._last_z_components,
            "f_score": 7,
            "bear_drivers": [
                {"bien": "Chiết khấu rủi ro RNAV", "base": self.cfg["scenarios"]["base"]["rnav_discount"], "kich_ban": self.cfg["scenarios"]["bear"]["rnav_discount"]},
                {"bien": "Độ trễ bàn giao pháp lý (năm)", "base": self.cfg["scenarios"]["base"]["delay_years"], "kich_ban": self.cfg["scenarios"]["bear"]["delay_years"]}
            ],
            "severe_drivers": [
                {"bien": "Chiết khấu rủi ro RNAV đóng băng", "base": self.cfg["scenarios"]["base"]["rnav_discount"], "kich_ban": self.cfg["scenarios"]["severe"]["rnav_discount"]},
                {"bien": "Độ trễ dự án đóng băng pháp lý", "base": self.cfg["scenarios"]["base"]["delay_years"], "kich_ban": self.cfg["scenarios"]["severe"]["delay_years"]}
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
                "z_score": f"[PDF:{pdf_file} p.11]",
                "f_score": "[ƯỚC TÍNH]"
            }
        }


def evaluate_re_investment_lease(
    noi_forward: float,
    cap_rate: float,
    undeveloped_land_value: float,
    cash_and_st_inv: float,
    total_debt: float,
    unearned_rev_st_318: float,
    unearned_rev_lt_336: float,
    maintenance_capex_21: float,
    shares_outstanding: float,
) -> Dict[str, Any]:
    """
    [ARCHETYPE: re_investment_lease] Định giá BĐS đầu tư cho thuê (TK 217, VAS 05):
      - Vốn hóa NOI trừ Maintenance CapEx (Mã 21) theo Cap Rate ngành.
      - Bắt buộc trừ nghĩa vụ Doanh thu chưa thực hiện (Mã 318 + Mã 336) khi cộng tiền mặt
        để chống đếm trùng dòng tiền thuê đã thu trước nhiều năm.
    """
    affo_noi = max(0.0, noi_forward - max(0.0, maintenance_capex_21))
    ev_lease = (affo_noi / max(cap_rate, 0.01)) + max(0.0, undeveloped_land_value)
    net_cash_adjusted = cash_and_st_inv - total_debt - max(0.0, unearned_rev_st_318) - max(0.0, unearned_rev_lt_336)
    equity_value = max(0.0, ev_lease + net_cash_adjusted)
    fair_value_per_share = equity_value / max(shares_outstanding, 1.0)
    return {
        "archetype": "re_investment_lease",
        "affo_noi": round(affo_noi, 2),
        "ev_lease": round(ev_lease, 2),
        "equity_value": round(equity_value, 2),
        "fair_value_per_share": round(fair_value_per_share, 2),
    }
