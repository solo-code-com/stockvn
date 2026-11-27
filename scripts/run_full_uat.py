#!/usr/bin/env python3
"""
StockVN Institutional Analytics v3.0.1 - End-to-End Automated UAT Suite.
Thực thi tự động toàn bộ 5 bước kiểm thử nghiệm thu (UAT-01 đến UAT-05) và xuất chứng chỉ JSON.
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict

import duckdb


@dataclass
class UATCheckResult:
    stage_id: str
    name: str
    status: str          # "PASSED" | "FAILED"
    duration_sec: float
    details: Dict[str, Any]
    error_message: str = ""


def run_uat_01_duckdb_audit(db_path: Path, as_of: str) -> UATCheckResult:
    t0 = time.perf_counter()
    try:
        if not db_path.exists():
            raise FileNotFoundError(f"Không tìm thấy DuckDB tại {db_path}")

        conn = duckdb.connect(str(db_path), read_only=True)
        total_symbols = conn.execute("SELECT COUNT(*) FROM symbols_master").fetchone()[0]
        tier_dist = dict(conn.execute(
            "SELECT coverage_tier, COUNT(*) FROM ssot_valuations WHERE as_of = CAST(? AS DATE) GROUP BY coverage_tier",
            [as_of]
        ).fetchall())
        invalid_prices = conn.execute(
            "SELECT COUNT(*) FROM ssot_valuations WHERE as_of = CAST(? AS DATE) AND (market_price IS NULL OR market_price <= 0)",
            [as_of]
        ).fetchone()[0]
        pending_actions = conn.execute(
            "SELECT COUNT(*) FROM corporate_actions WHERE applied = FALSE AND ex_date <= CAST(? AS DATE)",
            [as_of]
        ).fetchone()[0]
        conn.close()

        if total_symbols < 1500:
            raise AssertionError(f"Độ phủ symbols_master quá thấp: {total_symbols} < 1500 mã")
        if invalid_prices > 0:
            raise AssertionError(f"Phát hiện {invalid_prices} mã có market_price <= 0")
        if pending_actions > 0:
            raise AssertionError(f"Còn {pending_actions} sự kiện quyền chưa được áp dụng tính đến {as_of}")

        return UATCheckResult(
            stage_id="UAT-01",
            name="DuckDB Warehouse & Coverage Audit",
            status="PASSED",
            duration_sec=round(time.perf_counter() - t0, 3),
            details={
                "total_symbols": total_symbols,
                "tier_distribution": tier_dist,
                "invalid_prices_count": invalid_prices,
                "pending_corporate_actions": pending_actions
            }
        )
    except Exception as exc:
        return UATCheckResult(
            stage_id="UAT-01",
            name="DuckDB Warehouse & Coverage Audit",
            status="FAILED",
            duration_sec=round(time.perf_counter() - t0, 3),
            details={},
            error_message=str(exc)
        )


def run_uat_02_quality_gates(as_of: str) -> UATCheckResult:
    t0 = time.perf_counter()
    env = os.environ.copy()
    env["PYTHONPATH"] = ".local_packages:scripts:."

    gates = [
        ("QG-00_MarketAudit", [sys.executable, "scripts/audit_market_data.py", "--as-of", as_of]),
        ("QG-01_PytestSuite", [sys.executable, "-m", "pytest", "tests/", "-q"]),
        ("QG-02_Consistency", [sys.executable, "scripts/consistency_check.py"]),
        ("QG-03_Compliance", [sys.executable, "scripts/compliance_lint.py", "--paths", "templates", "report", "output"]),
        ("QG-04_SecurityScan", [sys.executable, ".github/scripts/security_scan.py", "."]),
    ]

    gate_logs: Dict[str, Any] = {}
    try:
        for gate_name, cmd in gates:
            if not Path(cmd[1] if cmd[1] != "-m" else "tests").exists():
                gate_logs[gate_name] = {"status": "SKIPPED_NOT_FOUND"}
                continue
            proc = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=120)
            gate_logs[gate_name] = {
                "exit_code": proc.returncode,
                "stdout_tail": proc.stdout.strip().splitlines()[-3:] if proc.stdout else []
            }
            if proc.returncode != 0:
                raise AssertionError(f"Cổng {gate_name} thất bại (exit={proc.returncode}): {proc.stderr or proc.stdout}")

        return UATCheckResult(
            stage_id="UAT-02",
            name="Automated Quality Gates (QG-00 to QG-04)",
            status="PASSED",
            duration_sec=round(time.perf_counter() - t0, 3),
            details=gate_logs
        )
    except Exception as exc:
        return UATCheckResult(
            stage_id="UAT-02",
            name="Automated Quality Gates (QG-00 to QG-04)",
            status="FAILED",
            duration_sec=round(time.perf_counter() - t0, 3),
            details=gate_logs,
            error_message=str(exc)
        )


def run_uat_03_json_bundles_and_archetypes(api_root: Path) -> UATCheckResult:
    t0 = time.perf_counter()
    try:
        idx_path = api_root / "market_index.json"
        bt_path = api_root / "quant" / "backtest_5y.json"
        stress_path = api_root / "quant" / "macro_stress.json"

        for p in (idx_path, bt_path, stress_path):
            if not p.exists():
                raise FileNotFoundError(f"Thiếu tệp JSON bắt buộc: {p}")

        idx_data = json.loads(idx_path.read_text(encoding="utf-8"))
        bt_data = json.loads(bt_path.read_text(encoding="utf-8"))
        stress_data = json.loads(stress_path.read_text(encoding="utf-8"))

        manifest = idx_data.get("integrity_manifest", {})
        verified_hashes = 0
        for rel_path, expected_hash in list(manifest.items())[:25]:
            target_file = api_root / rel_path
            if target_file.exists():
                actual_hash = hashlib.sha256(target_file.read_bytes()).hexdigest()[:16]
                if actual_hash != expected_hash:
                    raise AssertionError(f"Sai lệch mã băm SHA-256 tại {rel_path}: {actual_hash} != {expected_hash}")
                verified_hashes += 1

        perf = bt_data.get("performance_summary", {})
        if perf.get("quarters_evaluated", 0) <= 0:
            raise AssertionError("Backtest 5Y không có kỳ tái cân bằng nào được đánh giá")

        spot_summary: Dict[str, Any] = {}
        for ticker in ["FPT", "VCB", "NLG", "IDC", "SSI", "NVL"]:
            t_file = api_root / "tickers" / f"{ticker}.json"
            if not t_file.exists():
                continue
            tdata = json.loads(t_file.read_text(encoding="utf-8"))["data"]

            if ticker in ("VCB", "SSI") and tdata.get("z_double_prime") is not None:
                raise AssertionError(f"Vi phạm Rule R-05: {ticker} vẫn có z_double_prime != None")
            if ticker == "NVL" and tdata.get("mos_base_pct") is not None:
                raise AssertionError("Vi phạm Rule R-06: NVL chưa bị khóa mos_base_pct = None")

            spot_summary[ticker] = {
                "price": tdata.get("market_price"),
                "fv_base": tdata.get("fair_value_base"),
                "mos_pct": tdata.get("mos_base_pct"),
                "z_score": tdata.get("z_double_prime"),
                "camel": tdata.get("camel_score"),
                "stance": tdata.get("signal_stance")
            }

        return UATCheckResult(
            stage_id="UAT-03",
            name="JSON Bundle Integrity & Archetype Spot-Check",
            status="PASSED",
            duration_sec=round(time.perf_counter() - t0, 3),
            details={
                "sha256_samples_verified": verified_hashes,
                "backtest_summary": perf,
                "macro_scenarios_count": len(stress_data.get("scenarios", [])),
                "archetype_spot_checks": spot_summary
            }
        )
    except Exception as exc:
        return UATCheckResult(
            stage_id="UAT-03",
            name="JSON Bundle Integrity & Archetype Spot-Check",
            status="FAILED",
            duration_sec=round(time.perf_counter() - t0, 3),
            details={},
            error_message=str(exc)
        )


def run_uat_04_isolated_split_simulation() -> UATCheckResult:
    """Chạy kiểm thử chia tách cổ phiếu 20% trên DuckDB tạm (sandbox) để không ảnh hưởng dữ liệu thật."""
    t0 = time.perf_counter()
    try:
        from warehouse.duckdb_manager import StockVNDuckDBWarehouse
        from ingest_market_eod import apply_corporate_actions_on_ex_date

        with tempfile.TemporaryDirectory() as tmpdir:
            sandbox_db = Path(tmpdir) / "uat_sandbox.duckdb"
            wh = StockVNDuckDBWarehouse(str(sandbox_db))

            wh.conn.execute("""
                INSERT INTO symbols_master (ticker, company_name, exchange, icb_sector, archetype, shares_outstanding, market_cap_vnd)
                VALUES ('UAT_TEST', 'UAT Corp', 'HOSE', 'Technology', 'DEFAULT', 100000000, 6000000000000)
            """)
            wh.conn.execute("""
                INSERT INTO daily_ohlcv (ticker, trade_date, open, high, low, close, adj_close, volume)
                VALUES ('UAT_TEST', DATE '2026-11-16', 60000, 60000, 60000, 60000, 60000, 500000)
            """)
            wh.conn.execute("""
                INSERT INTO corporate_actions (event_id, ticker, ex_date, action_type, share_ratio, applied)
                VALUES ('EV-UAT-01', 'UAT_TEST', DATE '2026-11-17', 'STOCK_DIVIDEND', 0.20, FALSE)
            """)

            applied = apply_corporate_actions_on_ex_date(wh, "2026-11-17")
            new_shares = wh.conn.execute("SELECT shares_outstanding FROM symbols_master WHERE ticker = 'UAT_TEST'").fetchone()[0]
            adj_hist_px = wh.conn.execute("SELECT adj_close FROM daily_ohlcv WHERE ticker = 'UAT_TEST'").fetchone()[0]
            wh.close()

            assert applied == 1, "Sự kiện quyền chưa được thực thi"
            assert abs(new_shares - 120000000.0) < 1.0, f"Số CP sau chia 20% phải là 120M, nhận {new_shares}"
            assert abs(adj_hist_px - 50000.0) < 1.0, f"Giá hồi tố sau chia 20% phải là 50,000, nhận {adj_hist_px}"

        return UATCheckResult(
            stage_id="UAT-04",
            name="Isolated Corporate Action Split Simulation",
            status="PASSED",
            duration_sec=round(time.perf_counter() - t0, 3),
            details={"simulated_split_ratio": 0.20, "shares_after": 120000000, "retroactive_adj_price": 50000.0}
        )
    except Exception as exc:
        return UATCheckResult(
            stage_id="UAT-04",
            name="Isolated Corporate Action Split Simulation",
            status="FAILED",
            duration_sec=round(time.perf_counter() - t0, 3),
            details={},
            error_message=str(exc)
        )


def run_uat_05_frontend_app_shell_audit(index_html: Path) -> UATCheckResult:
    t0 = time.perf_counter()
    try:
        if not index_html.exists():
            raise FileNotFoundError(f"Không tìm thấy App Shell tại {index_html}")

        html_text = index_html.read_text(encoding="utf-8")
        required_endpoints = [
            "api/v1/market_index.json",
            "api/v1/screener_all.json",
            "api/v1/quant/macro_stress.json",
            "api/v1/quant/backtest_5y.json",
        ]
        missing = [ep for ep in required_endpoints if ep not in html_text]
        if missing:
            raise AssertionError(f"App Shell thiếu kết nối tới các endpoint JSON: {missing}")

        if "disclaimer" not in html_text.lower() and "miễn trừ trách nhiệm" not in html_text.lower():
            raise AssertionError("App Shell thiếu mục miễn trừ trách nhiệm công bố thông tin UBCKNN")

        return UATCheckResult(
            stage_id="UAT-05",
            name="Frontend App Shell Contract & Disclaimer Verification",
            status="PASSED",
            duration_sec=round(time.perf_counter() - t0, 3),
            details={"file_size_bytes": index_html.stat().st_size, "endpoints_verified": required_endpoints}
        )
    except Exception as exc:
        return UATCheckResult(
            stage_id="UAT-05",
            name="Frontend App Shell Contract & Disclaimer Verification",
            status="FAILED",
            duration_sec=round(time.perf_counter() - t0, 3),
            details={},
            error_message=str(exc)
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="StockVN v3.0.1 Automated UAT Runner")
    parser.add_argument("--as-of", default="2026-11-17", help="Ngày chốt kiểm định (YYYY-MM-DD)")
    parser.add_argument("--out", default="logs/uat_signoff_report_v301.json", help="Đường dẫn báo cáo nghiệm thu JSON")
    args = parser.parse_args()

    t_start = time.perf_counter()
    results = [
        run_uat_01_duckdb_audit(Path("data_warehouse/stockvn.duckdb"), args.as_of),
        run_uat_02_quality_gates(args.as_of),
        run_uat_03_json_bundles_and_archetypes(Path("report/api/v1")),
        run_uat_04_isolated_split_simulation(),
        run_uat_05_frontend_app_shell_audit(Path("report/index.html")),
    ]

    passed_count = sum(1 for r in results if r.status == "PASSED")
    failed_count = len(results) - passed_count
    overall_status = "ACCEPTED_PRODUCTION_READY" if failed_count == 0 else "REJECTED_FIX_REQUIRED"

    report = {
        "system": "StockVN Institutional Analytics",
        "version": "3.0.1",
        "as_of": args.as_of,
        "overall_status": overall_status,
        "summary": {
            "total_stages": len(results),
            "passed": passed_count,
            "failed": failed_count,
            "total_duration_sec": round(time.perf_counter() - t_start, 3)
        },
        "stages": [asdict(r) for r in results]
    }

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    for r in results:
        icon = "✅" if r.status == "PASSED" else "❌"
        print(f"{icon} [{r.stage_id}] {r.name}: {r.status} ({r.duration_sec}s)")
        if r.error_message:
            print(f"   -> Lý do lỗi: {r.error_message}")

    print(f"\n📄 Báo cáo nghiệm thu UAT đã lưu tại: {out_path} | Kết luận: {overall_status}")
    return 0 if failed_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
