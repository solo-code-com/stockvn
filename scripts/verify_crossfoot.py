#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/verify_crossfoot.py
Kiểm tra cross-foot BCTC cho các file trong data_extracted/ và ghi log vào logs/crossfoot_{ticker}_{run_id}.json.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from vfi_common import ROOT as VFI_ROOT, cfg, new_run_id, now_iso, path, write_log


def verify_ticker(json_file: Path) -> dict:
    data = json.loads(json_file.read_text(encoding="utf-8"))
    ticker = data["ticker"]
    period = data["period"]
    cf = data.get("cross_foot", {})
    bs = cf.get("balance_sheet", {})
    is_stmt = cf.get("income_statement", {})

    bs_status = bs.get("status", "FAIL")
    is_status = is_stmt.get("status", "FAIL")

    passed = (bs_status == "PASS" and is_status == "PASS")
    return {
        "ticker": ticker,
        "period": period,
        "source_file": data.get("source", {}).get("file"),
        "balance_sheet": bs,
        "income_statement": is_stmt,
        "status": "pass" if passed else "fail",
        "verified_at": now_iso()
    }


def main():
    run_id = new_run_id()
    extracted_dir = VFI_ROOT / "data_extracted"
    logs_dir = VFI_ROOT / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)

    json_files = sorted(extracted_dir.glob("*_*.json"))
    results = {}

    for jf in json_files:
        if jf.name.startswith("_") or "pharma" in jf.name:
            continue
        res = verify_ticker(jf)
        t = res["ticker"]
        results[t] = res
        
        # Ghi log theo pattern crossfoot_{ticker}_*.json
        log_file = logs_dir / f"crossfoot_{t}_{run_id}.json"
        log_file.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[{res['status'].upper()}] {t} ({res['period']}) -> {log_file.name}")

    all_pass = all(r["status"] == "pass" for r in results.values())
    print(f"\nCompleted verification for {len(results)} tickers. Overall: {'PASS' if all_pass else 'FAIL'}")


if __name__ == "__main__":
    main()
