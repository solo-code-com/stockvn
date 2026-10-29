#!/usr/bin/env python3
"""scripts/query_stock.py — Công cụ truy vấn dữ liệu SSOT & hỗ trợ AI phân tích cổ phiếu/ngành.

Cách dùng:
  python scripts/query_stock.py --ticker HPG
  python scripts/query_stock.py --sector BANK
  python scripts/query_stock.py --sector STEEL --format table
  python scripts/query_stock.py --list-sectors
  python scripts/query_stock.py --audit-status
"""

import argparse
import json
import os
import sys
from pathlib import Path
import pandas as pd
import yaml

if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "config"
OUTPUT_DIR = ROOT / "output"
DATA_EXTRACTED_DIR = ROOT / "data_extracted"
MARKET_DATA_DIR = ROOT / "market_data"


def load_sectors():
    sectors_path = CONFIG_DIR / "sectors.yaml"
    if not sectors_path.exists():
        return {}
    with open(sectors_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f).get("sectors", {})


def get_sector_for_ticker(ticker: str, sectors_dict: dict):
    for sec_code, sec_info in sectors_dict.items():
        if ticker.upper() in [t.upper() for t in sec_info.get("tickers", [])]:
            return sec_code, sec_info
    return "UNKNOWN", {}


def load_valuation_registry():
    path = OUTPUT_DIR / "valuation_registry.csv"
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def load_pharma_registry():
    path = OUTPUT_DIR / "pharma_registry.csv"
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def query_ticker(ticker: str):
    ticker = ticker.upper()
    sectors_dict = load_sectors()
    sec_code, sec_info = get_sector_for_ticker(ticker, sectors_dict)

    result = {
        "ticker": ticker,
        "sector_code": sec_code,
        "sector_name": sec_info.get("name", "Chưa phân loại"),
        "archetype": sec_info.get("archetype", "N/A"),
        "key_metrics_guide": sec_info.get("key_metrics", []),
        "special_rules": sec_info.get("special_rules", []),
        "ssot_valuation": None,
        "model_assumptions": None,
        "extracted_bctc_summary": None,
        "data_availability": {
            "has_bctc_extracted": False,
            "has_model_json": False,
            "has_registry_row": False,
            "has_market_history": False,
        }
    }

    # 1. Check SSOT Valuation Registry
    reg_df = load_valuation_registry()
    if not reg_df.empty:
        match = reg_df[reg_df["ticker"] == ticker]
        if not match.empty:
            result["ssot_valuation"] = match.sort_values("as_of_date").iloc[-1].dropna().to_dict()
            result["data_availability"]["has_registry_row"] = True

    # Check pharma registry if not in main registry
    if not result["ssot_valuation"]:
        pharma_df = load_pharma_registry()
        if not pharma_df.empty and "symbol" in pharma_df.columns:
            match_ph = pharma_df[pharma_df["symbol"] == ticker]
            if not match_ph.empty:
                result["ssot_valuation"] = match_ph.iloc[0].dropna().to_dict()
                result["ssot_valuation"]["registry_source"] = "pharma_registry.csv"
                result["data_availability"]["has_registry_row"] = True

    # 2. Check models/
    models_dir = OUTPUT_DIR / "models"
    if models_dir.exists():
        model_files = sorted(models_dir.glob(f"{ticker}_*.json"), reverse=True)
        if model_files:
            result["data_availability"]["has_model_json"] = True
            with open(model_files[0], "r", encoding="utf-8") as f:
                result["model_assumptions"] = json.load(f)

    # 3. Check data_extracted/
    if DATA_EXTRACTED_DIR.exists():
        extracted_files = sorted(DATA_EXTRACTED_DIR.glob(f"{ticker}_*.json"), reverse=True)
        if extracted_files:
            result["data_availability"]["has_bctc_extracted"] = True
            with open(extracted_files[0], "r", encoding="utf-8") as f:
                ext_data = json.load(f)
                result["extracted_bctc_summary"] = {
                    "source_period": ext_data.get("period", ext_data.get("fs_period")),
                    "pdf_source": ext_data.get("source_pdf", ext_data.get("pdf_file")),
                    "unit": ext_data.get("unit"),
                    "key_items": {k: v for k, v in ext_data.items() if k not in ["metadata", "notes"] and not isinstance(v, (dict, list))}
                }

    # 4. Check market history
    history_file = MARKET_DATA_DIR / f"{ticker}_history.csv"
    if history_file.exists():
        result["data_availability"]["has_market_history"] = True

    return result


def query_sector(sector_code: str, output_format: str = "json"):
    sector_code = sector_code.upper()
    sectors_dict = load_sectors()
    if sector_code not in sectors_dict:
        print(f"Lỗi: Không tìm thấy ngành '{sector_code}'. Các ngành có sẵn: {', '.join(sectors_dict.keys())}")
        return

    sec_info = sectors_dict[sector_code]
    tickers = sec_info.get("tickers", [])
    reg_df = load_valuation_registry()
    pharma_df = load_pharma_registry()

    peer_data = []
    for t in tickers:
        t_data = {
            "ticker": t,
            "status": "CHƯA BÓC TÁCH",
            "price_close": None,
            "pe": None,
            "pb": None,
            "bvps": None,
            "eps_core": None,
            "signal_label": "CHƯA CÓ DỮ LIỆU",
            "flags": "",
            "report_status": ""
        }
        # Check main registry
        if not reg_df.empty:
            m = reg_df[reg_df["ticker"] == t]
            if not m.empty:
                row = m.sort_values("as_of_date").iloc[-1]
                t_data.update({
                    "status": "ĐÃ CÓ MODEL",
                    "price_close": row.get("price_close"),
                    "pe": row.get("pe"),
                    "pb": row.get("pb"),
                    "bvps": row.get("bvps"),
                    "eps_core": row.get("eps_core"),
                    "signal_label": row.get("signal_label"),
                    "flags": row.get("flags"),
                    "report_status": row.get("report_status")
                })
        if t_data["status"] == "CHƯA BÓC TÁCH" and not pharma_df.empty and "symbol" in pharma_df.columns:
            m_ph = pharma_df[pharma_df["symbol"] == t]
            if not m_ph.empty:
                row = m_ph.iloc[0]
                t_data.update({
                    "status": "SƠ BỘ PHARMA",
                    "price_close": row.get("price"),
                    "pe": row.get("pe"),
                    "pb": row.get("pb"),
                    "bvps": row.get("bvps_implied"),
                    "eps_core": row.get("eps_implied"),
                    "signal_label": row.get("signal_label"),
                    "flags": row.get("flags"),
                    "report_status": row.get("report_status")
                })
        peer_data.append(t_data)

    if output_format == "table":
        df = pd.DataFrame(peer_data)
        print(f"\n=== TỔNG HỢP NGÀNH: {sec_info.get('name')} ({sector_code}) ===")
        print(f"Mô hình chủ đạo: {sec_info.get('primary_valuation')} | Khung rủi ro: {sec_info.get('risk_framework')}\n")
        print(df[["ticker", "status", "price_close", "pe", "pb", "bvps", "signal_label", "report_status"]].to_string(index=False))
    else:
        out = {
            "sector_code": sector_code,
            "sector_name": sec_info.get("name"),
            "archetype": sec_info.get("archetype"),
            "valuation_framework": sec_info.get("primary_valuation"),
            "key_metrics": sec_info.get("key_metrics"),
            "special_rules": sec_info.get("special_rules", []),
            "peers": peer_data
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))


def list_sectors():
    sectors_dict = load_sectors()
    print("\n=== DANH SÁCH CÁC NGÀNH ĐƯỢC CHUẨN HÓA (sectors.yaml) ===")
    for code, info in sectors_dict.items():
        print(f"[{code}] {info.get('name')}")
        print(f"  - Archetype: {info.get('archetype')}")
        print(f"  - Định giá chuẩn: {info.get('primary_valuation')}")
        print(f"  - Mã cổ phiếu: {', '.join(info.get('tickers', []))}\n")


def audit_status():
    sectors_dict = load_sectors()
    reg_df = load_valuation_registry()
    pharma_df = load_pharma_registry()
    
    total_tickers = 0
    with_model = 0
    missing = []
    
    for code, info in sectors_dict.items():
        for t in info.get("tickers", []):
            total_tickers += 1
            has_val = False
            if not reg_df.empty and t in reg_df["ticker"].values:
                has_val = True
            elif not pharma_df.empty and "symbol" in pharma_df.columns and t in pharma_df["symbol"].values:
                has_val = True
            
            if has_val:
                with_model += 1
            else:
                missing.append(f"{t} ({code})")
                
    print(f"\n=== BÁO CÁO MỨC ĐỘ BAO PHỦ DỮ LIỆU ĐỊNH GIÁ ===")
    print(f"Tổng số mã trong cấu hình ngành: {total_tickers}")
    print(f"Đã có định giá trong SSOT Registry: {with_model} ({(with_model/total_tickers)*100:.1f}%)")
    print(f"Còn thiếu định giá: {len(missing)} mã")
    if missing:
        print(f"Danh sách cần bổ sung BCTC/Model: {', '.join(missing)}")


def main():
    parser = argparse.ArgumentParser(description="StockVN Query Tool — Hỗ trợ AI tra cứu SSOT & Phân tích")
    parser.add_argument("--ticker", "-t", type=str, help="Mã cổ phiếu cần tra cứu (VD: HPG, MBB, VHM)")
    parser.add_argument("--sector", "-s", type=str, help="Mã ngành cần tra cứu (VD: BANK, STEEL, REAL_ESTATE, PHARMA)")
    parser.add_argument("--format", choices=["json", "table"], default="json", help="Định dạng xuất dữ liệu (json hoặc table)")
    parser.add_argument("--list-sectors", action="store_true", help="Liệt kê toàn bộ ngành và mã trong hệ thống")
    parser.add_argument("--audit-status", action="store_true", help="Kiểm tra mức độ bao phủ dữ liệu BCTC/định giá")

    args = parser.parse_args()

    if args.list_sectors:
        list_sectors()
    elif args.audit_status:
        audit_status()
    elif args.ticker:
        res = query_ticker(args.ticker)
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif args.sector:
        query_sector(args.sector, output_format=args.format)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
