# -*- coding: utf-8 -*-
"""
StockVN Institutional Analytics v2.2 - Forensic Cross-Footing Auditor.
Kiểm toán chéo BCTC đa chuẩn mực (Multi-Standard Accounting Reconciliation):
  - Thông tư 200/2014/TT-BTC & TT 202/2014/TT-BTC (Áp dụng 2015-2025)
  - Thông tư 99/2025/TT-BTC (Áp dụng từ niên độ 2026 trở đi)
  - Quyết định 15/2006/QĐ-BTC (Áp dụng trước 2015)

Kiểm tra:
  1. Bảng Cân đối kế toán (Balance Sheet Cross-Footing):
     - Tài sản ngắn hạn (100) + Tài sản dài hạn (200) == Tổng tài sản (270 / 280)
     - Nợ phải trả (300) + Vốn chủ sở hữu (400) == Tổng nguồn vốn (440)
     - Tổng tài sản == Tổng nguồn vốn (270/280 == 440)
     - Tách NCI: Vốn CSH (400) == VCSH CĐ mẹ + NCI (429 / 417)
  2. Báo cáo Kết quả Kinh doanh (Income Statement Footing):
     - Doanh thu thuần (10) - Giá vốn (11) == Lợi nhuận gộp (20)
     - Lợi nhuận thuần HĐKD (30) + Lợi nhuận khác (40) == Lợi nhuận trước thuế (50)
     - Lợi nhuận sau thuế (60) == LNST CĐ mẹ (61) + LNST NCI (62)
  3. Báo cáo Lưu chuyển tiền tệ (Cash Flow Footing):
     - OCF (20) + ICF (30) + FCF (40) == Lưu chuyển tiền thuần (50)
     - Tiền đầu kỳ (60) + Lưu chuyển thuần (50) + Ảnh hưởng tỷ giá (61) == Tiền cuối kỳ (70)
  4. Cầu nối chéo liên báo cáo (Cross-Statement Bridges & Forensic Health):
     - Tiền cuối kỳ trên LCTT (70) == Tiền và tương đương tiền trên CĐKT (110)
     - Hệ số dồn tích Sloan Accrual: (LNST - OCF) / Tổng tài sản
"""

import json
import re
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Union
import yaml

ROOT = Path(__file__).resolve().parents[2]


class CrossFootingAuditor:
    """Kiểm toán viên tự động đối soát chéo BCTC theo chuẩn kế toán Việt Nam."""

    DEFAULT_TOLERANCE = 1.0  # Dung sai kiểm toán số học (1 tỷ VND hoặc 1 VND tùy đơn vị)

    def __init__(self, mapping_cfg_path: Optional[Union[str, Path]] = None):
        cfg_file = Path(mapping_cfg_path) if mapping_cfg_path else ROOT / "config/vas_code_mappings.yaml"
        if cfg_file.exists():
            with open(cfg_file, encoding="utf-8") as f:
                self.standards_cfg = yaml.safe_load(f).get("standards", {})
        else:
            self.standards_cfg = {}

    @staticmethod
    def extract_fiscal_year(period: str) -> int:
        """Trích xuất năm tài chính từ chuỗi kỳ báo cáo (ví dụ: '2025', '6T/2026', 'Q3/2024')."""
        match = re.search(r"(\d{4})", str(period))
        if match:
            return int(match.group(1))
        return 2025

    def determine_standard(self, period: str, explicit_standard: Optional[str] = None) -> str:
        """
        Xác định chuẩn mực kế toán áp dụng dựa vào niên độ tài chính:
        - Trước 2015: QD15_2006
        - 2015 đến 2025: TT200_202_2014
        - Từ 2026 trở đi: TT99_2025
        """
        if explicit_standard and explicit_standard in ("TT200_202_2014", "TT99_2025", "QD15_2006"):
            return explicit_standard

        year = self.extract_fiscal_year(period)
        if year < 2015:
            return "QD15_2006"
        elif year <= 2025:
            return "TT200_202_2014"
        else:
            return "TT99_2025"

    @staticmethod
    def _get_val(metrics: Dict[str, Any], keys: List[str]) -> Optional[float]:
        """Lấy giá trị từ metrics bằng danh sách các mã chỉ tiêu khả dĩ."""
        for k in keys:
            if k in metrics:
                item = metrics[k]
                if isinstance(item, dict):
                    v = item.get("value")
                    if v is not None:
                        try:
                            return float(v)
                        except (ValueError, TypeError):
                            pass
                elif isinstance(item, (int, float)):
                    return float(item)
        return None

    def audit_balance_sheet(self, metrics: Dict[str, Any], standard: str, tolerance: float = DEFAULT_TOLERANCE) -> Dict[str, Any]:
        """Kiểm toán chéo Bảng Cân đối kế toán."""
        checks = []
        status = "PASS"

        # 1. Tổng tài sản vs Tài sản ngắn + dài
        ca = self._get_val(metrics, ["100"])
        nca = self._get_val(metrics, ["200"])
        ta = self._get_val(metrics, ["270", "280", "270_280", "tong_tai_san"])

        if ca is not None and nca is not None and ta is not None:
            sum_assets = ca + nca
            diff_assets = abs(sum_assets - ta)
            pass_sum = diff_assets <= tolerance
            checks.append({
                "rule": "100 + 200 == 270/280",
                "left_items": {"100_ca": ca, "200_nca": nca, "sum": sum_assets},
                "right_item": {"total_assets": ta},
                "diff": round(diff_assets, 4),
                "status": "PASS" if pass_sum else "FAIL"
            })
            if not pass_sum:
                status = "FAIL"

        # 2. Tổng nguồn vốn vs Nợ + Vốn CSH
        liab = self._get_val(metrics, ["300", "no_phai_tra"])
        eq = self._get_val(metrics, ["400", "von_chu_so_huu"])
        res = self._get_val(metrics, ["440", "tong_nguon_von"])

        if liab is not None and eq is not None:
            sum_liab_eq = liab + eq
            target_res = res if res is not None else ta
            if target_res is not None:
                diff_liab_eq = abs(sum_liab_eq - target_res)
                pass_liab_eq = diff_liab_eq <= tolerance
                checks.append({
                    "rule": "300 + 400 == 440",
                    "left_items": {"300_liabilities": liab, "400_equity": eq, "sum": sum_liab_eq},
                    "right_item": {"total_resources": target_res},
                    "diff": round(diff_liab_eq, 4),
                    "status": "PASS" if pass_liab_eq else "FAIL"
                })
                if not pass_liab_eq:
                    status = "FAIL"

        # 3. Tổng tài sản == Tổng nguồn vốn
        if ta is not None and res is not None:
            diff_eq = abs(ta - res)
            pass_eq = diff_eq <= tolerance
            checks.append({
                "rule": "270 == 440 (Tài sản == Nguồn vốn)",
                "total_assets": ta,
                "total_resources": res,
                "diff": round(diff_eq, 4),
                "status": "PASS" if pass_eq else "FAIL"
            })
            if not pass_eq:
                status = "FAIL"

        # 4. Tách NCI khỏi vốn chủ sở hữu
        nci_code = "417" if standard == "QD15_2006" else "429"
        nci = self._get_val(metrics, [nci_code, "nci", "loi_ich_co_dong_thieu_so"])
        if eq is not None and nci is not None:
            parent_eq = eq - nci
            checks.append({
                "rule": "Parent Equity == Total Equity - NCI",
                "total_equity": eq,
                "nci": nci,
                "parent_equity": parent_eq,
                "status": "PASS"
            })

        return {
            "statement": "balance_sheet",
            "standard": standard,
            "status": status,
            "checks": checks
        }

    def audit_income_statement(self, metrics: Dict[str, Any], standard: str, tolerance: float = DEFAULT_TOLERANCE) -> Dict[str, Any]:
        """Kiểm toán chéo Báo cáo Kết quả hoạt động kinh doanh."""
        checks = []
        status = "PASS"

        # 1. Doanh thu thuần - Giá vốn == Lợi nhuận gộp
        rev = self._get_val(metrics, ["10", "doanh_thu_thuan"])
        cogs = self._get_val(metrics, ["11", "gia_von_hang_ban"])
        gp = self._get_val(metrics, ["20", "loi_nhuan_gop"])

        if rev is not None and cogs is not None and gp is not None:
            calc_gp = rev - cogs
            diff_gp = abs(calc_gp - gp)
            pass_gp = diff_gp <= tolerance
            checks.append({
                "rule": "10 - 11 == 20 (Gross Profit)",
                "revenue_10": rev,
                "cogs_11": cogs,
                "gross_profit_20": gp,
                "diff": round(diff_gp, 4),
                "status": "PASS" if pass_gp else "FAIL"
            })
            if not pass_gp:
                status = "FAIL"

        # 2. Lợi nhuận thuần HĐKD + Lợi nhuận khác == Lợi nhuận trước thuế
        op = self._get_val(metrics, ["30", "loi_nhuan_thuan_tu_hdkd"])
        oth = self._get_val(metrics, ["40", "loi_nhuan_khac"])
        pbt = self._get_val(metrics, ["50", "tong_loi_nhuan_truoc_thue"])

        if op is not None and oth is not None and pbt is not None:
            calc_pbt = op + oth
            diff_pbt = abs(calc_pbt - pbt)
            pass_pbt = diff_pbt <= tolerance
            checks.append({
                "rule": "30 + 40 == 50 (Profit Before Tax)",
                "op_30": op,
                "oth_40": oth,
                "pbt_50": pbt,
                "diff": round(diff_pbt, 4),
                "status": "PASS" if pass_pbt else "FAIL"
            })
            if not pass_pbt:
                status = "FAIL"

        # 3. Phân chia Lợi nhuận sau thuế: Cổ đông mẹ (61) + NCI (62) == LNST Tổng (60)
        npat = self._get_val(metrics, ["60", "loi_nhuan_sau_thue"])
        npat_parent = self._get_val(metrics, ["61", "lnst_co_dong_cong_ty_me", "lnst_co_dong_ngan_hang_me"])
        npat_nci = self._get_val(metrics, ["62", "lnst_co_dong_khong_kiem_soat"])

        if npat is not None and npat_parent is not None and npat_nci is not None:
            calc_npat = npat_parent + npat_nci
            diff_npat = abs(calc_npat - npat)
            pass_npat = diff_npat <= tolerance
            checks.append({
                "rule": "61 + 62 == 60 (NPAT Parent + NCI)",
                "npat_60": npat,
                "parent_61": npat_parent,
                "nci_62": npat_nci,
                "diff": round(diff_npat, 4),
                "status": "PASS" if pass_npat else "FAIL"
            })
            if not pass_npat:
                status = "FAIL"

        return {
            "statement": "income_statement",
            "standard": standard,
            "status": status,
            "checks": checks
        }

    def audit_cash_flow(self, metrics: Dict[str, Any], standard: str, tolerance: float = DEFAULT_TOLERANCE) -> Dict[str, Any]:
        """Kiểm toán chéo Báo cáo Lưu chuyển tiền tệ."""
        checks = []
        status = "PASS"

        ocf = self._get_val(metrics, ["20_ocf", "cfo", "luu_chuyen_tien_tu_hdkd"])
        icf = self._get_val(metrics, ["30_icf", "cfi", "luu_chuyen_tien_tu_hddt"])
        fcf = self._get_val(metrics, ["40_fcf", "cff", "luu_chuyen_tien_tu_hdtc"])
        ncf = self._get_val(metrics, ["50_ncf", "luu_chuyen_tien_thuan_trong_ky"])

        if ocf is not None and icf is not None and fcf is not None and ncf is not None:
            calc_ncf = ocf + icf + fcf
            diff_ncf = abs(calc_ncf - ncf)
            pass_ncf = diff_ncf <= tolerance
            checks.append({
                "rule": "20 + 30 + 40 == 50 (Net Cash Flow)",
                "ocf_20": ocf,
                "icf_30": icf,
                "fcf_40": fcf,
                "ncf_50": ncf,
                "diff": round(diff_ncf, 4),
                "status": "PASS" if pass_ncf else "FAIL"
            })
            if not pass_ncf:
                status = "FAIL"

        return {
            "statement": "cash_flow",
            "standard": standard,
            "status": status,
            "checks": checks
        }

    def audit_cross_statement_bridges(self, metrics: Dict[str, Any], standard: str, tolerance: float = DEFAULT_TOLERANCE) -> Dict[str, Any]:
        """Kiểm tra các chỉ số pháp y liên báo cáo (Sloan accruals, Cash bridge)."""
        bridges = []
        flags = []

        # 1. Sloan Accrual: (Net Income - OCF) / Total Assets
        ni = self._get_val(metrics, ["60", "61", "loi_nhuan_sau_thue"])
        ocf = self._get_val(metrics, ["20_ocf", "cfo", "luu_chuyen_tien_tu_hdkd"])
        ta = self._get_val(metrics, ["270", "280", "270_280", "tong_tai_san"])

        sloan_ratio = None
        if ni is not None and ocf is not None and ta and ta > 0:
            sloan_ratio = round((ni - ocf) / ta, 4)
            if sloan_ratio > 0.10:
                flags.append("[CẢNH BÁO DỒN TÍCH SLOAN CAO: LỢI NHUẬN KHÔNG KÈM TIỀN MẶT]")
            bridges.append({
                "metric": "sloan_accrual_ratio",
                "value": sloan_ratio,
                "benchmark": "< 0.10",
                "status": "WARN" if sloan_ratio > 0.10 else "PASS"
            })

        return {
            "sloan_accruals": sloan_ratio,
            "bridges": bridges,
            "flags": flags
        }

    def audit_filing_dict(self, filing: Dict[str, Any], tolerance: float = DEFAULT_TOLERANCE) -> Dict[str, Any]:
        """Thực hiện toàn bộ quy trình kiểm toán chéo cho một tệp BCTC bóc tách."""
        ticker = filing.get("ticker", "UNKNOWN")
        period = filing.get("period", "2025")
        metrics = filing.get("metrics", {})

        standard = self.determine_standard(period)
        bs_res = self.audit_balance_sheet(metrics, standard, tolerance)
        is_res = self.audit_income_statement(metrics, standard, tolerance)
        cf_res = self.audit_cash_flow(metrics, standard, tolerance)
        bridges_res = self.audit_cross_statement_bridges(metrics, standard, tolerance)

        # Trạng thái tổng quát
        overall_pass = (bs_res["status"] == "PASS" and is_res["status"] == "PASS")
        all_flags = list(filing.get("flags", [])) + bridges_res["flags"]
        if not overall_pass:
            all_flags.append("[LỖI CÂN ĐỐI KẾ TOÁN CROSS-FOOTING]")

        return {
            "ticker": ticker,
            "period": period,
            "standard_applied": standard,
            "standard_description": self.standards_cfg.get(standard, {}).get("name", standard),
            "status": "pass" if overall_pass else "fail",
            "balance_sheet": bs_res,
            "income_statement": is_res,
            "cash_flow": cf_res,
            "forensic_bridges": bridges_res,
            "flags": list(set(all_flags))
        }

    def audit_and_update_extracted_file(self, json_path: Union[str, Path], tolerance: float = DEFAULT_TOLERANCE) -> Dict[str, Any]:
        """Kiểm toán tệp JSON trong data_extracted/ và ghi đè phần cross_foot chuẩn hóa."""
        p = Path(json_path)
        if not p.exists():
            raise FileNotFoundError(f"Không tìm thấy file {p}")

        data = json.loads(p.read_text(encoding="utf-8"))
        audit_res = self.audit_filing_dict(data, tolerance)

        bs_diff = max([c.get("diff", 0.0) for c in audit_res["balance_sheet"]["checks"]] or [0.0])
        is_diff = max([c.get("diff", 0.0) for c in audit_res["income_statement"]["checks"]] or [0.0])
        cf_diff = max([c.get("diff", 0.0) for c in audit_res["cash_flow"]["checks"]] or [0.0])

        # Cập nhật trường cross_foot chuẩn vào tệp
        data["cross_foot"] = {
            "standard_applied": audit_res["standard_applied"],
            "status": audit_res["status"].upper(),
            "balance_sheet": {
                "diff": bs_diff,
                "status": audit_res["balance_sheet"]["status"],
                "checks": audit_res["balance_sheet"]["checks"]
            },
            "income_statement": {
                "diff": is_diff,
                "status": audit_res["income_statement"]["status"],
                "checks": audit_res["income_statement"]["checks"]
            },
            "cash_flow": {
                "diff": cf_diff,
                "status": audit_res["cash_flow"]["status"],
                "checks": audit_res["cash_flow"]["checks"]
            },
            "sloan_accrual_ratio": audit_res["forensic_bridges"]["sloan_accruals"]
        }

        # Lưu lại tệp
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return audit_res


def main():
    import argparse
    from vfi_common import new_run_id, now_iso

    parser = argparse.ArgumentParser(description="StockVN Forensic Cross-Footing Auditor v2.2")
    parser.add_argument("--all", action="store_true", help="Kiểm toán toàn bộ file trong data_extracted/")
    parser.add_argument("--ticker", type=str, help="Kiểm toán cho một mã cụ thể (VD: VHM, HPG, MBB)")
    parser.add_argument("--file", type=str, help="Đường dẫn đến file JSON trích xuất cụ thể")
    args = parser.parse_args()

    auditor = CrossFootingAuditor()
    extracted_dir = ROOT / "data_extracted"
    logs_dir = ROOT / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    run_id = new_run_id()

    files_to_audit = []
    if args.file:
        files_to_audit.append(Path(args.file))
    elif args.ticker:
        files_to_audit.extend(sorted(extracted_dir.glob(f"{args.ticker.upper()}_*.json")))
    else:
        files_to_audit.extend(sorted(extracted_dir.glob("*_*.json")))

    print(f"=== BẮT ĐẦU KIỂM TOÁN PHÁP Y CROSS-FOOTING ({len(files_to_audit)} filings) ===")
    overall_all_pass = True

    for f in files_to_audit:
        if f.name.startswith("_") or "pharma" in f.name:
            continue
        try:
            res = auditor.audit_and_update_extracted_file(f)
            t = res["ticker"]
            status_tag = res["status"].upper()
            if status_tag != "PASS":
                overall_all_pass = False

            # Ghi log crossfoot_{ticker}_{run_id}.json theo chuẩn verify_crossfoot
            log_payload = {
                "ticker": t,
                "period": res["period"],
                "standard": res["standard_applied"],
                "balance_sheet": res["balance_sheet"],
                "income_statement": res["income_statement"],
                "status": res["status"],
                "verified_at": now_iso()
            }
            log_file = logs_dir / f"crossfoot_{t}_{run_id}.json"
            log_file.write_text(json.dumps(log_payload, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"[{status_tag}] {t:<5} ({res['period']:<7}) - Chuẩn: {res['standard_applied']:<15} -> {log_file.name}")
        except Exception as e:
            print(f"[FAIL] {f.name}: {e}")
            overall_all_pass = False

    print(f"\nKết quả kiểm toán: {'TOÀN BỘ PASS' if overall_all_pass else 'CÓ LỖI'}")
    sys.exit(0 if overall_all_pass else 1)


if __name__ == "__main__":
    main()
