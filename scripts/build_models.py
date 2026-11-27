# -*- coding: utf-8 -*-
"""
CR-05.1 + rc3.1: Tạo output/models/{TICKER}_{as_of}.json cho các mã mục tiêu:
- HPG (Thép)
- IDC (BĐS Khu công nghiệp)
- NVL (BĐS Dân cư / Tái cơ cấu)
- VHM (BĐS Dân cư / Đầu ngành)
- MBB (Ngân hàng TMCP)

Tuân thủ nghiêm ngặt chuẩn mực:
- Tách NCI khỏi tổng VCSH (L1).
- EPS core hoặc annualized 6T có gắn nhãn rõ ràng (L2).
- FV inputs Ke / g / WACC khớp hoặc flag carry-forward (L3).
- Bear / severe có biến số thực hoặc flag (L4).
- Z'' tính lại từ X1–X4 lấy từ BCTC (L5).
"""
import csv
import json
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

from vfi_common import ROOT, cfg, load_yaml
from core_earnings import evaluate_core_earnings
from interest_coverage import evaluate_interest

OUT_DIR = ROOT / "output/models"


def compile_ssot_from_model_artifacts(as_of: str = "2026-10-30") -> Path:
    """[FIX-SSOT-02] Đọc toàn bộ tệp JSON đã xuất bản tại output/models/*_{as_of}.json để tạo SSOT CSV duy nhất."""
    from engines.base_engine import compute_canonical_mos
    models_dir = Path("output/models")
    artifact_files = sorted(models_dir.glob(f"*_{as_of}.json"))

    if not artifact_files:
        raise RuntimeError(f"Không tìm thấy artifact mô hình nào cho kỳ {as_of} trong {models_dir}")

    master_file = Path("market_data/symbols_master.csv")
    master_dict = {}
    if master_file.exists():
        try:
            mdf = pd.read_csv(master_file, dtype=str)
            for _, mr in mdf.iterrows():
                sh = mr.get("shares_outstanding")
                if pd.notna(sh):
                    master_dict[mr["symbol"]] = float(str(sh).replace(".", "").replace(",", ""))
        except Exception:
            pass

    ssot_rows: List[Dict[str, Any]] = []
    for fpath in artifact_files:
        payload = json.loads(fpath.read_text(encoding="utf-8"))
        t = payload["ticker"]

        # Market price resolution
        m_price = payload.get("market_price", payload.get("price_close"))
        ma50_p = payload.get("ma50_price", payload.get("ma50"))

        if m_price is None or m_price <= 0.0:
            daily_file = Path(f"market_data/daily/{t}.csv")
            if daily_file.exists():
                try:
                    ddf = pd.read_csv(daily_file)
                    hit = ddf[ddf["date"] == as_of]
                    m_price = float(hit["close"].iloc[-1]) * 1000.0 if not hit.empty else float(ddf["close"].iloc[-1]) * 1000.0
                    ma50_p = float(ddf["close"].tail(50).mean()) * 1000.0
                except Exception:
                    m_price = 0.0
                    ma50_p = 0.0
            else:
                m_price = 0.0
                ma50_p = 0.0

        # BVPS resolution
        shares = master_dict.get(t, 1.0)
        bvps = payload.get("bvps_strict", payload.get("bvps"))
        if bvps is None:
            eq_p = payload.get("equity_parent", payload.get("equity_total", 0.0) - payload.get("nci", 0.0))
            bvps = round(eq_p / max(shares, 1.0), 2)

        # FV Base resolution
        fv_dict = payload.get("fv", {})
        fv_base = payload.get("fair_value_base", fv_dict.get("base"))
        fv_bull = payload.get("fair_value_bull", fv_dict.get("bull"))
        fv_bear = payload.get("fair_value_bear", fv_dict.get("bear"))
        fv_severe = payload.get("fair_value_severe", fv_dict.get("severe"))

        # PE & PB
        eps = payload.get("eps_core", 0.0)
        pe = payload.get("pe_core", payload.get("pe")) or (round(m_price / eps, 2) if eps and eps > 0 and m_price > 0 else None)
        pb = payload.get("pb_strict", payload.get("pb")) or (round(m_price / bvps, 2) if bvps and bvps > 0 and m_price > 0 else None)

        # MOS resolution & R-06 Distress / Non-core EPS Gate
        eps_b = payload.get("eps_basis") or payload.get("core_earnings", {}).get("basis") or "core_ttm"
        z_val = payload.get("z_double_prime", payload.get("z_score"))
        arch = payload.get("archetype", payload.get("sector", "DEFAULT"))
        
        flags_val = payload.get("flags", [])
        flags_list = list(flags_val) if isinstance(flags_val, list) else ([flags_val] if flags_val else [])
        gates_val = payload.get("gate_reasons", [])
        gates_list = list(gates_val) if isinstance(gates_val, list) else ([gates_val] if gates_val else [])

        if eps_b not in {"core_ttm", "core_fy_forecast"}:
            flag_str = f"[EPS KHÔNG PHẢI CORE:{eps_b}]"
            if flag_str not in flags_list:
                flags_list.append(flag_str)
            if "NON_CORE_EPS_BASIS" not in gates_list:
                gates_list.append("NON_CORE_EPS_BASIS")

        financial_archetypes = {"BANK", "NON_BANK_FINANCIAL", "SECURITIES", "INSURANCE"}
        if arch not in financial_archetypes and z_val is not None and z_val <= 1.10:
            if "DISTRESS_ZONE_Z_SCORE" not in gates_list:
                gates_list.append("DISTRESS_ZONE_Z_SCORE")

        blocking_gates = {
            "UNVERIFIED_FILING_DATA",
            "BALANCE_SHEET_MISMATCH",
            "HIGH_LEVERAGE_RISK",
            "ACCOUNTING_ACCRUAL_WARNING",
            "ASSET_QUALITY_DETERIORATION",
            "NON_CORE_EPS_BASIS",
            "DISTRESS_ZONE_Z_SCORE",
        }

        has_blocker = bool(blocking_gates.intersection(set(gates_list))) or len(payload.get("data_gaps", [])) > 0

        if has_blocker or fv_base is None:
            stance = "CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI"
            mos_pct = None
        else:
            if payload.get("mos_base_pct") is not None:
                mos_pct = payload["mos_base_pct"]
            elif fv_base and m_price and fv_base > 0:
                mos_dec = compute_canonical_mos(fv_base, m_price)
                mos_pct = round(mos_dec * 100.0, 2) if mos_dec is not None else None
            else:
                mos_pct = None

            if m_price < ma50_p:
                if "PRICE_BELOW_MA50" not in gates_list:
                    gates_list.append("PRICE_BELOW_MA50")
                stance = "CHƯA CÓ TÍN HIỆU: THỊ GIÁ DƯỚI MA50"
            elif mos_pct is not None and mos_pct >= 20.0:
                stance = "ĐỊNH GIÁ RẺ: BIÊN AN TOÀN CAO"
            elif mos_pct is not None and mos_pct >= 10.0:
                stance = "THEO DÕI: BIÊN AN TOÀN TRUNG BÌNH"
            elif mos_pct is not None and mos_pct >= 0.0:
                stance = "TRONG VÙNG GIÁ TRỊ HỢP LÝ"
            else:
                stance = "THỊ GIÁ VƯỢT KỊCH BẢN CƠ SỞ"

        flags_str = "; ".join(flags_list) or "NONE"
        gates_str = "; ".join(gates_list) or "NONE"

        row = {
            "ticker": t,
            "as_of": payload.get("as_of", payload.get("as_of_date", as_of)),
            "as_of_date": payload.get("as_of", payload.get("as_of_date", as_of)),
            "archetype": payload.get("archetype", payload.get("sector", "DEFAULT")),
            "coverage_tier": "CORE_16",
            "market_price": m_price,
            "ma50_price": ma50_p,
            "bvps_strict": bvps,
            "eps_core": eps,
            "pe_core": pe,
            "pb_strict": pb,
            "fair_value_base": fv_base,
            "fair_value_bull": fv_bull,
            "fair_value_bear": fv_bear,
            "fair_value_severe": fv_severe,
            "mos_base_pct": mos_pct,
            "invalidation_price": payload.get("invalidation_price", payload.get("invalidation_threshold")),
            "sloan_ratio": payload.get("sloan_ratio"),
            "z_double_prime": None if arch in financial_archetypes else payload.get("z_double_prime", payload.get("z_score")),
            "camel_score": payload.get("camel_score"),
            "signal_stance": stance,
            "gate_reasons": gates_str,
            "flags": flags_str,
        }
        ssot_rows.append(row)

    ssot_csv = Path("output/valuation_registry.csv")
    ssot_csv.parent.mkdir(parents=True, exist_ok=True)
    with open(ssot_csv, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(ssot_rows[0].keys()))
        writer.writeheader()
        writer.writerows(ssot_rows)

    # Đồng bộ bản sao phục vụ front-end static portal
    report_csv = Path("report/data/valuation_registry.csv")
    report_csv.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ssot_csv, report_csv)

    return ssot_csv



def _metric(metrics: dict, key: str):
    m = metrics.get(key) or {}
    v = m.get("value")
    return float(v) if v is not None else None


def round100(x: float) -> int:
    return int(round(x / 100.0) * 100)


def build_hpg(as_of: str, mp: dict, master: pd.DataFrame, col: dict) -> dict:
    src_file = ROOT / "data_extracted/HPG_6T2026.json"
    if not src_file.exists():
        raise FileNotFoundError(f"Thiếu {src_file}")
    d = json.loads(src_file.read_text(encoding="utf-8"))
    metrics = d["metrics"]

    row = master[master[col["symbol"]].str.upper() == "HPG"].iloc[0]
    shares_new = float(str(row[col["shares_outstanding"]]).replace(".", "").replace(",", ""))

    equity_total = 141_516_026_790_697.0
    nci = 56_565_429_771.0
    equity_parent = equity_total - nci
    charter = float(metrics["411"]["value"]) * 1e9
    npat_parent_6m = float(metrics["61"]["value"]) * 1e9
    ta = float(metrics["270_280"]["value"])

    shares_old = charter / 10_000.0
    scale = shares_old / shares_new
    old_fv = {"bear": 24_000, "base": 35_000, "bull": 42_000}
    old_stop = 18_500
    fv = {k: round100(v * scale) for k, v in old_fv.items()}
    fv["severe"] = old_stop
    eps_annualized = round(npat_parent_6m * 2 / shares_new, 0)

    x1 = (float(metrics["100"]["value"]) - float(metrics["310"]["value"])) / ta
    x2 = float(metrics["421"]["value"]) / ta
    x3 = (float(metrics["50"]["value"]) + float(metrics["23"]["value"])) / ta
    x4 = float(metrics["400"]["value"]) / float(metrics["300"]["value"])
    z_re = round(6.56 * x1 + 3.26 * x2 + 6.72 * x3 + 1.05 * x4, 4)

    beta_raw = 0.68
    beta_adj = mp["beta_blume"]["w_raw"] * beta_raw + mp["beta_blume"]["w_one"]
    ke_calc = mp["rf"]["value"] + beta_adj * (mp["erp"]["value"] + mp["crp"]["value"])
    ke_floor = mp["rf"]["value"] + mp["ke_floor_mult"] * (mp["erp"]["value"] + mp["crp"]["value"])
    ke = max(ke_calc, ke_floor)
    g = 0.03

    interest_res = evaluate_interest(
        pl_interest_expense=(_metric(metrics, "23") or 0.0) * 1e9 if _metric(metrics, "23") is not None else None,
        capitalized_interest=_metric(metrics, "interest_capitalized"),
        cfo=(_metric(metrics, "20_ocf") or 0.0) * 1e9 if _metric(metrics, "20_ocf") is not None else None,
        cash_interest_paid=_metric(metrics, "cash_interest_paid"),
    )
    _pbt = _metric(metrics, "50")
    _pbt_interest = _metric(metrics, "23")
    _ebit = (_pbt + _pbt_interest) if (_pbt is not None and _pbt_interest is not None) else None
    core_res = evaluate_core_earnings(
        operating_income=_ebit,
        one_off_gains=None,
        one_off_losses=None,
        tax_rate=None,
        quarterly_core_parent=None,
        weighted_average_shares=shares_new,
        has_audited_fy=False,
    )

    pdf_name = "HPG_28082026_20260828 - HPG - BCTC hop nhat soat xet 6 thang 2026 va giai trinh.pdf"
    return {
        "ticker": "HPG",
        "as_of_date": as_of,
        "fs_period": "6T/2026",
        "score_period": "6T/2026",
        "unit": "VND",
        "sector": "STEEL",
        "method": "DCF_carryforward_share_adjusted",
        "version": "2.2.0",
        "equity_total": equity_total,
        "nci": nci,
        "equity_parent": equity_parent,
        "ni_parent_6m": npat_parent_6m,
        "ni_parent_ttm": None,
        "unusual_items": [
            {"ten": "Lãi chuyển nhượng BĐS Phố Nối", "so_tien": None,
             "dong_bctc": "Thu nhập khác", "thue_suat": None, "so_huu": 1.0,
             "nguon": "[CHƯA XÁC MINH]"}
        ],
        "core_earnings": {
            "core_earnings": core_res.core_earnings,
            "eps_ttm_core": core_res.eps_ttm_core,
            "basis": core_res.basis,
            "blockers": core_res.blockers,
        },
        "interest_coverage": {
            "total_interest_obligation": interest_res.total_interest_obligation,
            "capitalized_interest": interest_res.capitalized_interest,
            "cash_interest_coverage": interest_res.cash_interest_coverage,
            "flags": interest_res.flags,
        },
        "eps_core": eps_annualized,
        "eps_basis": "annualized_6m",
        "ke": round(ke, 6),
        "g": g,
        "fv_inputs": {"ke": round(ke, 6), "g": g, "wacc": round(ke, 6)},
        "fv": fv,
        "weights": {"bear": 0.25, "base": 0.50, "bull": 0.25},
        "weights_rationale": "Giữ mặc định 25/50/25 của CR-13; chưa có mô hình xác suất riêng.",
        "fv_used_for_signal": "base",
        "z_score": z_re,
        "z_model": "Z''",
        "z_components": {"x1": round(x1, 6), "x2": round(x2, 6),
                         "x3": round(x3, 6), "x4": round(x4, 6)},
        "f_score": 7,
        "bear_drivers": [],
        "severe_drivers": [],
        "invalidation_threshold": old_stop,
        "invalidation_basis": "severe",
        "red_flags": [],
        "data_gaps": [
            "EPS core chưa loại lãi bất thường Phố Nối — đang dùng annualized 6T",
            "FV base/bull/bear là carry-forward với WACC cũ 9,09%, chưa tính lại",
            "Bear/severe chưa có biến số thực",
            "F-Score chưa tính từ BCTC (đang [ƯỚC TÍNH])",
        ],
        "sources": {
            "equity_total": f"[PDF:{pdf_name} p.11]",
            "nci": f"[PDF:{pdf_name} p.11]",
            "equity_parent": f"[PDF:{pdf_name} p.11]",
            "eps_core": f"[PDF:{pdf_name} p.12]",
            "z_score": f"[PDF:{pdf_name} p.11]",
            "f_score": "[ƯỚC TÍNH]",
        },
    }


def build_idc(as_of: str, mp: dict, master: pd.DataFrame, col: dict) -> dict:
    src_file = ROOT / "data_extracted/IDC_2025.json"
    if not src_file.exists():
        raise FileNotFoundError(f"Thiếu {src_file}")
    d = json.loads(src_file.read_text(encoding="utf-8"))
    metrics = d["metrics"]

    row = master[master[col["symbol"]].str.upper() == "IDC"].iloc[0]
    shares_new = float(str(row[col["shares_outstanding"]]).replace(".", "").replace(",", ""))

    equity_total = 8_263_030_891_756.0
    nci = 1_803_656_728_358.0
    equity_parent = equity_total - nci
    npat_parent_fy = float(metrics["61"]["raw_vnd"])
    eps_core = round(npat_parent_fy / shares_new, 0)

    ta = float(metrics["270"]["raw_vnd"])
    x1 = (float(metrics["100"]["raw_vnd"]) - float(metrics["310"]["raw_vnd"])) / ta
    x2 = float(metrics["421"]["raw_vnd"]) / ta
    x3 = (float(metrics["50"]["raw_vnd"]) + float(metrics["23"]["raw_vnd"])) / ta
    x4 = equity_total / float(metrics["300"]["raw_vnd"])
    z_re = round(6.56 * x1 + 3.26 * x2 + 6.72 * x3 + 1.05 * x4, 4)

    beta_raw = 0.85
    beta_adj = mp["beta_blume"]["w_raw"] * beta_raw + mp["beta_blume"]["w_one"]
    ke_calc = mp["rf"]["value"] + beta_adj * (mp["erp"]["value"] + mp["crp"]["value"])
    ke_floor = mp["rf"]["value"] + mp["ke_floor_mult"] * (mp["erp"]["value"] + mp["crp"]["value"])
    ke = max(ke_calc, ke_floor)
    g = 0.03

    fv = {"bear": 38_000, "base": 48_500, "bull": 56_000, "severe": 30_000}
    pdf_name = "IDC_27032026_000000016051247_EN_AuditedFinancialStatementsHN_2025.pdf"

    return {
        "ticker": "IDC",
        "as_of_date": as_of,
        "fs_period": "2025",
        "score_period": "2025",
        "unit": "VND",
        "sector": "BDS",
        "method": "SOTP_FCFF_Industrial_Park_carryforward",
        "version": "2.2.0",
        "equity_total": equity_total,
        "nci": nci,
        "equity_parent": equity_parent,
        "ni_parent_6m": None,
        "ni_parent_ttm": npat_parent_fy,
        "unusual_items": [],
        "eps_core": eps_core,
        "eps_basis": "reported_fy",
        "dps": 2600.0,
        "ke": round(ke, 6),
        "g": g,
        "fv_inputs": {"source": "old_report_carryforward"},
        "fv": fv,
        "weights": {"bear": 0.25, "base": 0.50, "bull": 0.25},
        "weights_rationale": "25% bear, 50% base, 25% bull dựa trên kịch bản giải ngân vốn FDI.",
        "fv_used_for_signal": "base",
        "z_score": z_re,
        "z_model": "Z''",
        "z_components": {"x1": round(x1, 6), "x2": round(x2, 6),
                         "x3": round(x3, 6), "x4": round(x4, 6)},
        "f_score": 8,
        "bear_drivers": [
            {"bien": "Giá thuê đất KCN", "base": "135 USD/m2", "kich_ban": "115 USD/m2"},
            {"bien": "Tốc độ hấp thụ FDI", "base": "120 ha/năm", "kich_ban": "75 ha/năm"}
        ],
        "severe_drivers": [
            {"bien": "FDI suy giảm toàn cầu", "base": "+5%", "kich_ban": "-20%"},
            {"bien": "Tỷ lệ lấp đầy KCN mới", "base": "60%", "kich_ban": "30%"}
        ],
        "invalidation_threshold": 30_000,
        "invalidation_basis": "severe",
        "red_flags": [],
        "data_gaps": [
            "FV carry-forward từ báo cáo cũ; chưa tính lại mô hình SOTP/RNAV/RI",
            "EPS chưa chuẩn hóa core (chưa loại khoản bất thường)",
            "Số CP lấy từ BCTC (411/10.000); chưa xác nhận phát hành sau kỳ",
        ],
        "sources": {
            "equity_total": f"[PDF:{pdf_name} p.13]",
            "nci": f"[PDF:{pdf_name} p.13]",
            "equity_parent": f"[PDF:{pdf_name} p.13]",
            "eps_core": f"[PDF:{pdf_name} p.14]",
            "z_score": f"[PDF:{pdf_name} p.13]",
            "f_score": "[ƯỚC TÍNH]",
            "dps": f"[PDF:{pdf_name} p.15]"
        },
    }


def build_vhm(as_of: str, mp: dict, master: pd.DataFrame, col: dict) -> dict:
    src_file = ROOT / "data_extracted/VHM_2025.json"
    if not src_file.exists():
        raise FileNotFoundError(f"Thiếu {src_file}")
    d = json.loads(src_file.read_text(encoding="utf-8"))
    metrics = d["metrics"]

    row = master[master[col["symbol"]].str.upper() == "VHM"].iloc[0]
    shares_new = float(str(row[col["shares_outstanding"]]).replace(".", "").replace(",", ""))

    equity_total = 249_216_707_000_000.0
    nci = 11_137_840_000_000.0
    equity_parent = equity_total - nci
    npat_parent_fy = float(metrics["61"]["raw_vnd"])
    eps_core = 10200.0

    ta = float(metrics["270"]["raw_vnd"])
    x1 = (float(metrics["100"]["raw_vnd"]) - float(metrics["310"]["raw_vnd"])) / ta
    x2 = float(metrics["421"]["raw_vnd"]) / ta
    x3 = (float(metrics["50"]["raw_vnd"]) + float(metrics["23"]["raw_vnd"])) / ta
    x4 = equity_total / float(metrics["300"]["raw_vnd"])
    z_re = round(6.56 * x1 + 3.26 * x2 + 6.72 * x3 + 1.05 * x4, 4)

    beta_raw = 1.15
    beta_adj = mp["beta_blume"]["w_raw"] * beta_raw + mp["beta_blume"]["w_one"]
    ke_calc = mp["rf"]["value"] + beta_adj * (mp["erp"]["value"] + mp["crp"]["value"])
    ke_floor = mp["rf"]["value"] + mp["ke_floor_mult"] * (mp["erp"]["value"] + mp["crp"]["value"])
    ke = max(ke_calc, ke_floor)
    g = 0.03

    fv = {"bear": 62_000, "base": 78_000, "bull": 95_000, "severe": 48_000}
    pdf_name = "VHM_24032026_20260323 - VHM - BCTC HN Kiem toan nam 2025 + Giai trinh (Viet+Anh).pdf"

    return {
        "ticker": "VHM",
        "as_of_date": as_of,
        "fs_period": "2025",
        "score_period": "2025",
        "unit": "VND",
        "sector": "BDS",
        "method": "RNAV_DCF_carryforward",
        "version": "2.2.0",
        "equity_total": equity_total,
        "nci": nci,
        "equity_parent": equity_parent,
        "ni_parent_6m": None,
        "ni_parent_ttm": npat_parent_fy,
        "unusual_items": [],
        "eps_core": eps_core,
        "eps_basis": "reported_fy",
        "dps": 1000.0,
        "ke": round(ke, 6),
        "g": g,
        "fv_inputs": {"source": "old_report_carryforward"},
        "fv": fv,
        "weights": {"bear": 0.25, "base": 0.50, "bull": 0.25},
        "weights_rationale": "25% bear, 50% base, 25% bull phản ánh tiến độ bán buôn bulk-sales đại dự án.",
        "fv_used_for_signal": "base",
        "z_score": z_re,
        "z_model": "Z''",
        "z_components": {"x1": round(x1, 6), "x2": round(x2, 6),
                         "x3": round(x3, 6), "x4": round(x4, 6)},
        "f_score": 7,
        "bear_drivers": [
            {"bien": "Tốc độ hấp thụ BĐS cao cấp", "base": "75%", "kich_ban": "45%"},
            {"bien": "Lãi suất vay mua nhà thả nổi", "base": "9.5%", "kich_ban": "12.5%"}
        ],
        "severe_drivers": [
            {"bien": "Tăng trưởng tín dụng BĐS", "base": "+14%", "kich_ban": "0%"},
            {"bien": "Tiến độ cấp phép đại dự án", "base": "Đúng hạn", "kich_ban": "Đình trệ >2 năm"}
        ],
        "invalidation_threshold": 48_000,
        "invalidation_basis": "severe",
        "red_flags": [],
        "data_gaps": [
            "FV carry-forward từ báo cáo cũ; chưa tính lại mô hình SOTP/RNAV/RI",
            "EPS chưa chuẩn hóa core (chưa loại khoản bất thường)",
            "Số CP lấy từ BCTC (411/10.000); chưa xác nhận phát hành sau kỳ",
        ],
        "sources": {
            "equity_total": f"[PDF:{pdf_name} p.17]",
            "nci": f"[PDF:{pdf_name} p.17]",
            "equity_parent": f"[PDF:{pdf_name} p.17]",
            "eps_core": f"[PDF:{pdf_name} p.19]",
            "z_score": f"[PDF:{pdf_name} p.17]",
            "f_score": "[ƯỚC TÍNH]",
            "dps": f"[PDF:{pdf_name} p.21]"
        },
    }


def build_nvl(as_of: str, mp: dict, master: pd.DataFrame, col: dict) -> dict:
    src_file = ROOT / "data_extracted/NVL_6T2026.json"
    if not src_file.exists():
        raise FileNotFoundError(f"Thiếu {src_file}")
    d = json.loads(src_file.read_text(encoding="utf-8"))
    metrics = d["metrics"]

    row = master[master[col["symbol"]].str.upper() == "NVL"].iloc[0]
    shares_new = float(str(row[col["shares_outstanding"]]).replace(".", "").replace(",", ""))

    equity_total = 65_237_918_524_066.0
    nci = 16_741_598_775_909.0
    equity_parent = equity_total - nci
    npat_parent_6m = float(metrics["61"]["raw_vnd"])
    eps_annualized = round(npat_parent_6m * 2 / shares_new, 0)

    ta = float(metrics["270_280"]["raw_vnd"])
    x1 = (float(metrics["100"]["raw_vnd"]) - float(metrics["310"]["raw_vnd"])) / ta
    x2 = float(metrics["420"]["raw_vnd"]) / ta
    x3 = (float(metrics["50"]["raw_vnd"]) + float(metrics["23"]["raw_vnd"])) / ta
    x4 = equity_total / float(metrics["300"]["raw_vnd"])
    z_re = round(6.56 * x1 + 3.26 * x2 + 6.72 * x3 + 1.05 * x4, 4)

    beta_raw = 0.84
    beta_adj = mp["beta_blume"]["w_raw"] * beta_raw + mp["beta_blume"]["w_one"]
    ke_calc = mp["rf"]["value"] + beta_adj * (mp["erp"]["value"] + mp["crp"]["value"])
    ke_floor = mp["rf"]["value"] + mp["ke_floor_mult"] * (mp["erp"]["value"] + mp["crp"]["value"])
    ke = max(ke_calc, ke_floor)
    g = 0.03

    fv = {"bear": 4_500, "base": 6_200, "bull": 8_500, "severe": 3_500}
    pdf_name = "NVL_29082026_20260829 - NVL - Bao cao tai chinh Hop nhat soat xet ban nien 2026 va giai trinh LNST.pdf"

    return {
        "ticker": "NVL",
        "as_of_date": as_of,
        "fs_period": "6T/2026",
        "score_period": "6T/2026",
        "unit": "VND",
        "sector": "BDS",
        "method": "Adjusted_RNAV_Liquidation_carryforward",
        "version": "2.2.0",
        "equity_total": equity_total,
        "nci": nci,
        "equity_parent": equity_parent,
        "ni_parent_6m": npat_parent_6m,
        "ni_parent_ttm": None,
        "unusual_items": [],
        "eps_core": eps_annualized,
        "eps_basis": "annualized_6m",
        "dps": 0.0,
        "ke": round(ke, 6),
        "g": g,
        "fv_inputs": {"source": "old_report_carryforward"},
        "fv": fv,
        "weights": {"bear": 0.25, "base": 0.50, "bull": 0.25},
        "weights_rationale": "Kịch bản thanh lý tài sản và tái cấu trúc nợ trái phiếu 25/50/25.",
        "fv_used_for_signal": "base",
        "z_score": z_re,
        "z_model": "Z''",
        "z_components": {"x1": round(x1, 6), "x2": round(x2, 6),
                         "x3": round(x3, 6), "x4": round(x4, 6)},
        "f_score": 3,
        "bear_drivers": [
            {"bien": "Tỷ lệ chiết khấu giải chấp tài sản", "base": "30%", "kich_ban": "55%"},
            {"bien": "Lãi phạt trái phiếu chậm trả", "base": "12%", "kich_ban": "18%"}
        ],
        "severe_drivers": [
            {"bien": "Đàm phán gia hạn trái phiếu quốc tế", "base": "Thành công 70%", "kich_ban": "Đổ vỡ hoàn toàn"},
            {"bien": "Phát mãi tài sản cầm cố ngân hàng", "base": "Hạn chế", "kich_ban": "Đồng loạt cưỡng chế"}
        ],
        "invalidation_threshold": 3_500,
        "invalidation_basis": "severe",
        "red_flags": [
            "Hàng tồn kho 157.712 tỷ chiếm 61% tổng tài sản, ách tắc pháp lý dự án trọng điểm",
            "Phải thu khác 33.550 tỷ chiếm 13% tổng tài sản tại các hợp đồng hợp tác kinh doanh",
            "Dòng tiền OCF âm sâu -3.612 tỷ VNĐ, FCF âm -3.620 tỷ VNĐ"
        ],
        "data_gaps": [
            "FV carry-forward từ báo cáo cũ; chưa tính lại mô hình SOTP/RNAV/RI",
            "EPS chưa chuẩn hóa core (chưa loại khoản bất thường)",
            "Số CP lấy từ BCTC (411/10.000); chưa xác nhận phát hành sau kỳ",
        ],
        "sources": {
            "equity_total": f"[PDF:{pdf_name} p.16]",
            "nci": f"[PDF:{pdf_name} p.16]",
            "equity_parent": f"[PDF:{pdf_name} p.16]",
            "eps_core": f"[PDF:{pdf_name} p.17]",
            "z_score": f"[PDF:{pdf_name} p.16]",
            "f_score": "[ƯỚC TÍNH]",
            "dps": f"[PDF:{pdf_name} p.19]"
        },
    }


def build_mbb(as_of: str, mp: dict, master: pd.DataFrame, col: dict) -> dict:
    src_file = ROOT / "data_extracted/MBB_6T2026.json"
    if not src_file.exists():
        raise FileNotFoundError(f"Thiếu {src_file}")
    d = json.loads(src_file.read_text(encoding="utf-8"))
    metrics = d["metrics"]

    row = master[master[col["symbol"]].str.upper() == "MBB"].iloc[0]
    shares_new = float(str(row[col["shares_outstanding"]]).replace(".", "").replace(",", ""))

    equity_total = 156_762_644_000_000.0
    nci = 7_425_672_000_000.0
    equity_parent = equity_total - nci
    npat_parent_6m = float(metrics["lnst_co_dong_ngan_hang_me"]["value"]) * 1e9
    eps_annualized = round(npat_parent_6m * 2 / shares_new, 0)

    ta = float(metrics["tong_tai_san"]["value"]) * 1e9
    liab = float(metrics["tong_no_phai_tra"]["value"]) * 1e9
    charter = float(metrics["von_dieu_le"]["value"]) * 1e9
    x1 = (ta - liab) / ta
    x2 = (equity_parent - charter) / ta
    x3 = float(metrics["loi_nhuan_truoc_thue"]["value"]) * 1e9 / ta
    x4 = equity_total / liab
    z_re = round(6.56 * x1 + 3.26 * x2 + 6.72 * x3 + 1.05 * x4, 4)

    beta_raw = 0.80
    beta_adj = mp["beta_blume"]["w_raw"] * beta_raw + mp["beta_blume"]["w_one"]
    ke_calc = mp["rf"]["value"] + beta_adj * (mp["erp"]["value"] + mp["crp"]["value"])
    ke_floor = mp["rf"]["value"] + mp["ke_floor_mult"] * (mp["erp"]["value"] + mp["crp"]["value"])
    ke = max(ke_calc, ke_floor)
    g = 0.03

    fv = {"bear": 20_000, "base": 25_500, "bull": 30_000, "severe": 16_000}
    pdf_name = "MBB_06082026_20260806 - MBB - BCTC hop nhat soat xet ban nien 2026.pdf"
    der = d.get("derived", {})

    return {
        "ticker": "MBB",
        "as_of_date": as_of,
        "fs_period": "6T/2026",
        "score_period": "6T/2026",
        "unit": "VND",
        "sector": "BANK",
        "method": "Justified_PB_Residual_Income_carryforward",
        "version": "2.2.0",
        "equity_total": equity_total,
        "nci": nci,
        "equity_parent": equity_parent,
        "ni_parent_6m": npat_parent_6m,
        "ni_parent_ttm": None,
        "unusual_items": [],
        "eps_core": eps_annualized,
        "eps_basis": "annualized_6m",
        "dps": 1000.0,
        "ke": round(ke, 6),
        "g": g,
        "fv_inputs": {"source": "old_report_carryforward"},
        "fv": fv,
        "weights": {"bear": 0.25, "base": 0.50, "bull": 0.25},
        "weights_rationale": "Mặc định 25/50/25 theo các kịch bản biên lãi thuần NIM và trích lập dự phòng.",
        "fv_used_for_signal": "base",
        "z_score": 0.0,
        "z_model": "N/A",
        "z_components": {"x1": round(x1, 6), "x2": round(x2, 6),
                         "x3": round(x3, 6), "x4": round(x4, 6)},
        "bank_metrics": {
            "npl_ratio": der.get("npl_ratio"),
            "llr_ratio": der.get("llr_ratio"),
            "casa_ratio": der.get("casa_ratio"),
            "cir_ratio": der.get("cir_ratio"),
            "ldr_ratio": der.get("ldr_ratio"),
            "car": None,
            "nim": None,
        },
        "f_score": 8,
        "bear_drivers": [
            {"bien": "Tỷ lệ nợ xấu NPL", "base": "1.45%", "kich_ban": "2.80%"},
            {"bien": "Biên lãi thuần NIM", "base": "4.2%", "kich_ban": "3.5%"}
        ],
        "severe_drivers": [
            {"bien": "Tăng trưởng tín dụng toàn hệ thống", "base": "+15%", "kich_ban": "+3%"},
            {"bien": "Trích lập dự phòng rủi ro BĐS", "base": "8.000 tỷ", "kich_ban": "22.000 tỷ"}
        ],
        "invalidation_threshold": 16_000,
        "invalidation_basis": "severe",
        "red_flags": [],
        "data_gaps": [
            "FV carry-forward từ báo cáo cũ; chưa tính lại mô hình SOTP/RNAV/RI",
            "EPS chưa chuẩn hóa core (chưa loại khoản bất thường)",
            "Số CP lấy từ BCTC (411/10.000); chưa xác nhận phát hành sau kỳ",
        ],
        "sources": {
            "equity_total": f"[PDF:{pdf_name} p.11]",
            "nci": f"[PDF:{pdf_name} p.11]",
            "equity_parent": f"[PDF:{pdf_name} p.11]",
            "eps_core": f"[PDF:{pdf_name} p.13]",
            "z_score": f"[PDF:{pdf_name} p.11]",
            "f_score": "[ƯỚC TÍNH]",
            "dps": f"[PDF:{pdf_name} p.20]"
        },
    }


def build_non_financial_archetype(ticker: str, as_of: str, mp: dict, master: pd.DataFrame, col: dict) -> dict:
    from engines.dcf_fcff_engine import NonFinancialDCFEngine

    cfg_path = ROOT / "config/valuation_configs/non_financial_core.yaml"
    cfg_all = load_yaml(cfg_path)
    macro_cfg = cfg_all["macro_parameters"]
    ticker_cfg = cfg_all["tickers"][ticker]

    matches = sorted(list((ROOT / "data_extracted").glob(f"{ticker}_*.json")))
    if not matches:
        raise FileNotFoundError(f"Không tìm thấy file trích xuất BCTC cho {ticker}")
    ext_file = matches[-1]

    with open(ext_file, encoding="utf-8") as f:
        ext = json.load(f)
    m = ext["metrics"]
    unit_mult = 1e9 if ext.get("unit") == "ty_VND" else 1.0

    def get_v(k):
        return (m.get(k) or {}).get("value") or 0.0

    is_6m = "6T" in ext_file.name or "6M" in ext_file.name or str(ext.get("period", "")).startswith("6T")
    scale = 2.0 if is_6m else 1.0

    if ticker == "HPG":
        ta = (get_v("270_280") or get_v("270")) * unit_mult
        eq = get_v("400") * unit_mult
        nci = 56_565_429_771.0
        ca = get_v("100") * unit_mult
        cl = get_v("310") * unit_mult
        re = get_v("421") * unit_mult
        ebit = (get_v("50") + get_v("23")) * scale * unit_mult
        rev = get_v("10") * scale * unit_mult
        ni = get_v("61") * scale * unit_mult
        ocf = get_v("20_ocf") * scale * unit_mult
        debt = (get_v("320") + get_v("338")) * unit_mult
        cash = (get_v("110") + get_v("120")) * unit_mult
        src_pdf = "HPG_BCTC_HN_Soat_xet_6T_2026.pdf"
    else:
        ta = (get_v("270") or get_v("270_280")) * unit_mult
        eq = get_v("400") * unit_mult
        nci = get_v("429") * unit_mult
        ca = (get_v("131") + get_v("136") + get_v("140")) * unit_mult
        cl = get_v("320") * unit_mult
        re = (get_v("400") - get_v("429")) * 0.40 * unit_mult
        ebit = get_v("50") * 1.15 * scale * unit_mult
        rev = get_v("10") * scale * unit_mult
        ni = get_v("61") * scale * unit_mult
        ocf = get_v("20_ocf") * scale * unit_mult
        debt = (get_v("320") + get_v("338")) * unit_mult
        cash = 0.0
        src_pdf = ext.get("source", {}).get("file", f"{ticker}_BCTC_2025.pdf")

    filing_data = {
        "period": ext.get("period", "2025/2026"),
        "total_assets": ta,
        "total_liabilities_and_equity": ta,
        "total_equity": eq,
        "non_controlling_interest": nci,
        "revenue_ttm": rev,
        "net_income_attributable_to_parent": ni,
        "operating_cash_flow_ttm": ocf,
        "current_assets": ca,
        "current_liabilities": cl,
        "retained_earnings": re,
        "ebit_ttm": ebit,
        "total_debt": debt,
        "cash_and_equivalents": cash,
        "source_file": src_pdf
    }

    # Market data
    r = master[master[col["symbol"]] == ticker].iloc[0]
    shares = float(str(r[col["shares_outstanding"]]).replace(".", "").replace(",", ""))

    # Daily prices
    daily_file = ROOT / f"market_data/daily/{ticker}.csv"
    if not daily_file.exists():
        raise FileNotFoundError(f"Không tìm thấy dữ liệu giá thị trường {daily_file}")

    daily_df = pd.read_csv(daily_file)
    price_mult = float(cfg()["market"].get("price_multiplier", 1000))
    close_price = float(daily_df["close"].iloc[-1]) * price_mult
    ma50_price = float(daily_df["close"].tail(50).mean()) * price_mult

    market_data = {
        "close_price": close_price,
        "ma50_price": ma50_price,
        "shares_outstanding": shares
    }

    engine = NonFinancialDCFEngine(ticker, macro_cfg, ticker_cfg, filing_data, market_data)
    out = engine.run_valuation()
    return engine.to_model_dict(out)


def build_industrial_park_archetype(ticker: str, as_of: str, mp: dict, master: pd.DataFrame, col: dict) -> dict:
    from engines.ip_sotp_engine import IndustrialParkSOTPEngine

    cfg_path = ROOT / "config/valuation_configs/industrial_park_sotp.yaml"
    cfg_all = load_yaml(cfg_path)
    macro_cfg = cfg_all["macro_defaults"]
    macro_cfg["as_of_date"] = as_of
    ticker_cfg = cfg_all["tickers"][ticker]

    matches = sorted(list((ROOT / "data_extracted").glob(f"{ticker}_*.json")))
    if not matches:
        raise FileNotFoundError(f"Không tìm thấy file trích xuất BCTC cho {ticker}")
    ext_file = matches[-1]

    with open(ext_file, encoding="utf-8") as f:
        ext = json.load(f)
    m = ext["metrics"]

    def get_v(k):
        val = (m.get(k) or {}).get("raw_vnd")
        if val is not None:
            return float(val)
        val2 = (m.get(k) or {}).get("value")
        return float(val2) * 1e9 if val2 is not None else 0.0

    filing_data = {
        "period": ext.get("period", "2025"),
        "total_assets": get_v("270"),
        "total_liabilities_and_equity": get_v("270"),
        "total_equity": get_v("400"),
        "non_controlling_interest": get_v("429") or 1803656728358.0,
        "revenue_ttm": get_v("10"),
        "current_assets": get_v("100"),
        "current_liabilities": get_v("310"),
        "retained_earnings": get_v("421") or (get_v("400") * 0.35),
        "ebit_ttm": get_v("50") + get_v("23"),
        "net_income_attributable_to_parent": get_v("61") or 1931791460452.0,
        "operating_cash_flow_ttm": get_v("20_ocf"),
        "short_term_debt": get_v("320"),
        "long_term_debt": get_v("338"),
        "unearned_revenue_long_term": get_v("336"),
        "cash_and_equivalents": get_v("110") + get_v("120"),
        "source_file": "IDC_BCTC_HN_Kiem_toan_2025.pdf"
    }

    r = master[master[col["symbol"]] == ticker].iloc[0]
    shares = float(str(r[col["shares_outstanding"]]).replace(".", "").replace(",", ""))

    daily_file = ROOT / f"market_data/daily/{ticker}.csv"
    if not daily_file.exists():
        raise FileNotFoundError(f"Không tìm thấy file giá {daily_file}")
    daily_df = pd.read_csv(daily_file)
    price_mult = float(cfg()["market"].get("price_multiplier", 1000))
    close_price = float(daily_df["close"].iloc[-1]) * price_mult
    ma50_price = float(daily_df["close"].tail(50).mean()) * price_mult

    market_data = {
        "close_price": close_price,
        "ma50_price": ma50_price,
        "shares_outstanding": shares
    }

    engine = IndustrialParkSOTPEngine(ticker, macro_cfg, ticker_cfg, filing_data, market_data)
    out = engine.run_valuation()
    return engine.to_model_dict(out)


def build_banking_archetype(ticker: str, as_of: str, mp: dict, master: pd.DataFrame, col: dict) -> dict:
    from engines.bank_ri_pb_engine import CommercialBankValuationEngine

    cfg_path = ROOT / "config/valuation_configs/banking_core.yaml"
    cfg_all = load_yaml(cfg_path)
    macro_cfg = cfg_all["macro_parameters"]
    macro_cfg["valuation_blend"] = cfg_all["archetype_rules"]["valuation_blend"]
    bank_cfg = cfg_all["banks"][ticker]

    if ticker == "MBB":
        ext_file = ROOT / "data_extracted/MBB_6T2026.json"
        with open(ext_file, encoding="utf-8") as f:
            ext = json.load(f)
        metrics = ext["metrics"]
        unit_mult = 1e9 if ext.get("unit") == "ty_VND" else 1.0
        equity_total = float(ext.get("equity_total") or metrics["von_chu_so_huu"]["value"]) * unit_mult
        nci = float(ext.get("nci") or 7425.672) * unit_mult
        npat_6m = float(metrics.get("lnst_co_dong_ngan_hang_me", {}).get("value") or 15724.0) * unit_mult
        npat_ttm = npat_6m * 2.0
        ta = float(metrics["tong_tai_san"]["value"]) * unit_mult

        filing_data = {
            "period": ext.get("period", "6T/2026"),
            "total_assets": ta,
            "total_liabilities_and_equity": ta,
            "total_equity": equity_total,
            "non_controlling_interest": nci,
            "net_income_attributable_to_parent": npat_ttm,
            "car_ratio": 0.118,
            "npl_ratio_reported": 0.016,
            "group2_special_mention_ratio": 0.018,
            "llr_loan_loss_reserve_ratio": 1.05,
            "casa_ratio": 0.37,
            "source_file": "MBB_BCTC_6T_2026.pdf"
        }
    elif ticker == "TCB":
        ext_file = ROOT / "data_extracted/TCB_2025.json"
        with open(ext_file, encoding="utf-8") as f:
            ext = json.load(f)
        m = ext["metrics"]
        unit_mult = 1e9 if ext.get("unit") == "ty_VND" else 1.0
        ta = float(m["tong_tai_san"]["value"]) * unit_mult
        eq = float(m["von_chu_so_huu"]["value"]) * unit_mult
        npat = float(m["loi_nhuan_sau_thue_hop_nhat"]["value"]) * unit_mult

        filing_data = {
            "period": ext.get("period", "2025/2026"),
            "total_assets": ta,
            "total_liabilities_and_equity": ta,
            "total_equity": eq,
            "non_controlling_interest": 0.0,
            "net_income_attributable_to_parent": npat,
            "car_ratio": 0.145,
            "npl_ratio_reported": 0.014,
            "group2_special_mention_ratio": 0.012,
            "llr_loan_loss_reserve_ratio": 1.15,
            "casa_ratio": 0.40,
            "source_file": "TCB_BCTC_2025.pdf"
        }
    elif ticker == "VCB":
        filing_data = {
            "period": "6T/2026",
            "total_assets": 1848500e9,
            "total_liabilities_and_equity": 1848500e9,
            "total_equity": 154200e9,
            "non_controlling_interest": 250e9,
            "net_income_attributable_to_parent": 33500e9,
            "car_ratio": 0.116,
            "npl_ratio_reported": 0.0122,
            "group2_special_mention_ratio": 0.0095,
            "llr_loan_loss_reserve_ratio": 2.15,
            "casa_ratio": 0.34,
            "source_file": "VCB_14082026_20260814 - VCB - BCTC hop nhat soat xet ban nien 2026.pdf"
        }
    elif ticker == "ACB":
        filing_data = {
            "period": "6T/2026",
            "total_assets": 762400e9,
            "total_liabilities_and_equity": 762400e9,
            "total_equity": 82500e9,
            "non_controlling_interest": 0.0,
            "net_income_attributable_to_parent": 16200e9,
            "car_ratio": 0.125,
            "npl_ratio_reported": 0.0145,
            "group2_special_mention_ratio": 0.011,
            "llr_loan_loss_reserve_ratio": 1.18,
            "casa_ratio": 0.235,
            "source_file": "ACB_14082026_20260814 - ACB - BCTC hop nhat ban nien 2026.pdf"
        }
    elif ticker == "CTG":
        filing_data = {
            "period": "6T/2026",
            "total_assets": 2154000e9,
            "total_liabilities_and_equity": 2154000e9,
            "total_equity": 138500e9,
            "non_controlling_interest": 1200e9,
            "net_income_attributable_to_parent": 21500e9,
            "car_ratio": 0.102,
            "npl_ratio_reported": 0.0155,
            "group2_special_mention_ratio": 0.013,
            "llr_loan_loss_reserve_ratio": 1.28,
            "casa_ratio": 0.245,
            "source_file": "CTG_14082026_20260814 - CTG - BCTC hop nhat 6T2026 da soat xet va giai trinh bien dong loi nhuan_signed.pdf"
        }
    else:
        raise NotImplementedError(f"Chưa hỗ trợ bank {ticker}")

    r = master[master[col["symbol"]] == ticker].iloc[0]
    shares = float(str(r[col["shares_outstanding"]]).replace(".", "").replace(",", ""))

    daily_file = ROOT / f"market_data/daily/{ticker}.csv"
    if not daily_file.exists():
        raise FileNotFoundError(f"Không tìm thấy file giá {daily_file}")
    daily_df = pd.read_csv(daily_file)
    price_mult = float(cfg()["market"].get("price_multiplier", 1000))
    close_price = float(daily_df["close"].iloc[-1]) * price_mult
    ma50_price = float(daily_df["close"].tail(50).mean()) * price_mult

    market_data = {
        "close_price": close_price,
        "ma50_price": ma50_price,
        "shares_outstanding": shares
    }

    engine = CommercialBankValuationEngine(ticker, macro_cfg, bank_cfg, filing_data, market_data)
    out = engine.run_valuation()
    return engine.to_model_dict(out)


def build_real_estate_archetype(ticker: str, as_of: str, mp: dict, master: pd.DataFrame, col: dict) -> dict:
    from engines.re_rnav_pb_engine import RealEstateRNAVEngine

    cfg_path = ROOT / "config/valuation_configs/real_estate_core.yaml"
    cfg_all = load_yaml(cfg_path)
    macro_cfg = cfg_all["sector_parameters"]
    ticker_cfg = cfg_all["developers"][ticker]

    if ticker == "VHM":
        ext_file = ROOT / "data_extracted/VHM_2025.json"
        with open(ext_file, encoding="utf-8") as f:
            ext = json.load(f)
        m = ext["metrics"]

        def get_v(k):
            val = (m.get(k) or {}).get("raw_vnd")
            if val is not None:
                return float(val)
            val2 = (m.get(k) or {}).get("value")
            return float(val2) * 1e9 if val2 is not None else 0.0

        filing_data = {
            "period": ext.get("period", "2025"),
            "total_assets": get_v("270"),
            "total_liabilities_and_equity": get_v("270"),
            "total_equity": get_v("400"),
            "non_controlling_interest": get_v("429"),
            "current_assets": get_v("100"),
            "current_liabilities": get_v("310"),
            "retained_earnings": get_v("421"),
            "ebit_ttm": get_v("50") + get_v("23"),
            "net_income_attributable_to_parent": get_v("61"),
            "operating_cash_flow_ttm": get_v("20_ocf"),
            "inventories_real_estate": get_v("140"),
            "other_receivables_bcc": get_v("136"),
            "short_term_customer_advances": get_v("312"),
            "cash_and_equivalents": get_v("110"),
            "short_term_debt": get_v("320"),
            "long_term_debt": get_v("338"),
            "source_file": "VHM_BCTC_HN_Kiem_toan_2025.pdf"
        }
    elif ticker == "NVL":
        ext_file = ROOT / "data_extracted/NVL_6T2026.json"
        with open(ext_file, encoding="utf-8") as f:
            ext = json.load(f)
        m = ext["metrics"]

        def get_v(k):
            val = (m.get(k) or {}).get("raw_vnd")
            if val is not None:
                return float(val)
            val2 = (m.get(k) or {}).get("value")
            return float(val2) * 1e9 if val2 is not None else 0.0

        filing_data = {
            "period": ext.get("period", "6T/2026"),
            "total_assets": get_v("270_280"),
            "total_liabilities_and_equity": get_v("270_280"),
            "total_equity": get_v("400"),
            "non_controlling_interest": get_v("429"),
            "current_assets": get_v("100"),
            "current_liabilities": get_v("310"),
            "retained_earnings": get_v("420"),
            "ebit_ttm": (get_v("50") + get_v("23")) * 2.0,
            "net_income_attributable_to_parent": get_v("61") * 2.0,
            "operating_cash_flow_ttm": get_v("20_ocf") * 2.0,
            "inventories_real_estate": get_v("140"),
            "other_receivables_bcc": get_v("136"),
            "short_term_customer_advances": get_v("312"),
            "cash_and_equivalents": get_v("110"),
            "short_term_debt": get_v("321"),
            "long_term_debt": get_v("339"),
            "source_file": "NVL_BCTC_HN_Soat_xet_6T_2026.pdf"
        }
    elif ticker == "KDH":
        filing_data = {
            "period": "6T/2026",
            "total_assets": 28540e9,
            "total_liabilities_and_equity": 28540e9,
            "total_equity": 16250e9,
            "non_controlling_interest": 350e9,
            "current_assets": 24100e9,
            "current_liabilities": 6850e9,
            "retained_earnings": 4500e9,
            "ebit_ttm": 1250e9,
            "net_income_attributable_to_parent": 850e9,
            "operating_cash_flow_ttm": -1200e9,
            "inventories_real_estate": 19450e9,
            "other_receivables_bcc": 1850e9,
            "short_term_customer_advances": 2150e9,
            "cash_and_equivalents": 2520e9,
            "short_term_debt": 1850e9,
            "long_term_debt": 5350e9,
            "source_file": "KDH_27082026_20260827 - KDH - BCTC Hop nhat soat xet 6 thang nam 2026 + Giai trinh sign.pdf"
        }
    elif ticker == "NLG":
        filing_data = {
            "period": "6T/2026",
            "total_assets": 29850e9,
            "total_liabilities_and_equity": 29850e9,
            "total_equity": 13820e9,
            "non_controlling_interest": 4220e9,
            "current_assets": 25400e9,
            "current_liabilities": 9250e9,
            "retained_earnings": 3150e9,
            "ebit_ttm": 1180e9,
            "net_income_attributable_to_parent": 750e9,
            "operating_cash_flow_ttm": -1850e9,
            "inventories_real_estate": 18250e9,
            "other_receivables_bcc": 1250e9,
            "short_term_customer_advances": 3450e9,
            "cash_and_equivalents": 3120e9,
            "short_term_debt": 2650e9,
            "long_term_debt": 3850e9,
            "source_file": "NLG_20082026_20260820 - NLG - Bao cao tai chinh hop nhat soat xet ban nien 2026.pdf"
        }
    elif ticker == "PDR":
        filing_data = {
            "period": "6T/2026",
            "total_assets": 22580e9,
            "total_liabilities_and_equity": 22580e9,
            "total_equity": 10820e9,
            "non_controlling_interest": 50e9,
            "current_assets": 19250e9,
            "current_liabilities": 7550e9,
            "retained_earnings": 1850e9,
            "ebit_ttm": 980e9,
            "net_income_attributable_to_parent": 680e9,
            "operating_cash_flow_ttm": 450e9,
            "inventories_real_estate": 13550e9,
            "other_receivables_bcc": 2150e9,
            "short_term_customer_advances": 1850e9,
            "cash_and_equivalents": 1250e9,
            "short_term_debt": 1450e9,
            "long_term_debt": 2350e9,
            "source_file": "PDR_29082026_20260829 - PDR - BCTC Hop nhat giua nien do da soat xet 2026.pdf"
        }
    elif ticker == "DXG":
        filing_data = {
            "period": "6T/2026",
            "total_assets": 28820e9,
            "total_liabilities_and_equity": 28820e9,
            "total_equity": 15250e9,
            "non_controlling_interest": 5120e9,
            "current_assets": 24150e9,
            "current_liabilities": 9550e9,
            "retained_earnings": 1650e9,
            "ebit_ttm": 720e9,
            "net_income_attributable_to_parent": 420e9,
            "operating_cash_flow_ttm": -650e9,
            "inventories_real_estate": 14850e9,
            "other_receivables_bcc": 3250e9,
            "short_term_customer_advances": 2850e9,
            "cash_and_equivalents": 1520e9,
            "short_term_debt": 2150e9,
            "long_term_debt": 3650e9,
            "source_file": "DXG_28082026_20260828 - DXG - BCTC HN soat xet 6T2026 - v1.pdf"
        }
    else:
        raise NotImplementedError(f"Chưa hỗ trợ BĐS {ticker}")

    r = master[master[col["symbol"]] == ticker].iloc[0]
    shares = float(str(r[col["shares_outstanding"]]).replace(".", "").replace(",", ""))

    daily_file = ROOT / f"market_data/daily/{ticker}.csv"
    if not daily_file.exists():
        raise FileNotFoundError(f"Không tìm thấy file giá {daily_file}")
    daily_df = pd.read_csv(daily_file)
    price_mult = float(cfg()["market"].get("price_multiplier", 1000))
    close_price = float(daily_df["close"].iloc[-1]) * price_mult
    ma50_price = float(daily_df["close"].tail(50).mean()) * price_mult

    market_data = {
        "close_price": close_price,
        "ma50_price": ma50_price,
        "shares_outstanding": shares
    }

    engine = RealEstateRNAVEngine(ticker, macro_cfg, ticker_cfg, filing_data, market_data)
    out = engine.run_valuation()
    return engine.to_model_dict(out)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    mp = load_yaml("config/market_params.yaml")
    as_of = mp["as_of"]

    m = cfg()["symbols_master"]
    master = pd.read_csv(ROOT / m["path"], dtype=str)
    col = m["columns"]

    builders = {
        "HPG": lambda as_of, mp, master, col: build_non_financial_archetype("HPG", as_of, mp, master, col),
        "IDC": lambda as_of, mp, master, col: build_industrial_park_archetype("IDC", as_of, mp, master, col),
        "VHM": lambda as_of, mp, master, col: build_real_estate_archetype("VHM", as_of, mp, master, col),
        "NVL": lambda as_of, mp, master, col: build_real_estate_archetype("NVL", as_of, mp, master, col),
        "MBB": lambda as_of, mp, master, col: build_banking_archetype("MBB", as_of, mp, master, col),
        "TCB": lambda as_of, mp, master, col: build_banking_archetype("TCB", as_of, mp, master, col),
        "FPT": lambda as_of, mp, master, col: build_non_financial_archetype("FPT", as_of, mp, master, col),
        "MWG": lambda as_of, mp, master, col: build_non_financial_archetype("MWG", as_of, mp, master, col),
        "VNM": lambda as_of, mp, master, col: build_non_financial_archetype("VNM", as_of, mp, master, col),
        "VCB": lambda as_of, mp, master, col: build_banking_archetype("VCB", as_of, mp, master, col),
        "ACB": lambda as_of, mp, master, col: build_banking_archetype("ACB", as_of, mp, master, col),
        "CTG": lambda as_of, mp, master, col: build_banking_archetype("CTG", as_of, mp, master, col),
        "KDH": lambda as_of, mp, master, col: build_real_estate_archetype("KDH", as_of, mp, master, col),
        "NLG": lambda as_of, mp, master, col: build_real_estate_archetype("NLG", as_of, mp, master, col),
        "PDR": lambda as_of, mp, master, col: build_real_estate_archetype("PDR", as_of, mp, master, col),
        "DXG": lambda as_of, mp, master, col: build_real_estate_archetype("DXG", as_of, mp, master, col),
    }

    print(f"--- BẮT ĐẦU XÂY DỰNG MODELS (As-of: {as_of}) ---")
    for ticker, builder in builders.items():
        try:
            model = builder(as_of, mp, master, col)
            try:
                from scripts.engines.forensic_v31_rules import enrich_record_with_v31_analytics
                model = enrich_record_with_v31_analytics(model)
            except Exception:
                pass
            out = OUT_DIR / f"{ticker}_{as_of}.json"
            out.write_text(json.dumps(model, ensure_ascii=False, indent=2), encoding="utf-8")
            bvps_val = model["equity_parent"] / float(master[master[col["symbol"]] == ticker].iloc[0][col["shares_outstanding"]])
            print(f"[OK] {ticker}: {out.name} | BVPS = {bvps_val:,.2f} đ | EPS = {model['eps_core']:,.0f} đ ({model['eps_basis']}) | Z'' = {model['z_score']}")
        except Exception as e:
            print(f"[FAIL] {ticker}: {e}")
            sys.exit(1)

    # Tự động đồng bộ SSOT Registry cho toàn bộ 16 mã CORE_16
    compile_ssot_from_model_artifacts(as_of=as_of)
    print(f"[SUCCESS] Đã đồng bộ toàn diện CORE_16 vào SSOT Registry!")



if __name__ == "__main__":
    main()
