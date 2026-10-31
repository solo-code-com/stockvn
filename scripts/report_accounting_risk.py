"""In bảng rủi ro kế toán cho mọi mã có BCTC trích xuất.

Đọc `data_extracted/*.json`, tra `sector_code` từ `report/data/market_1522_summary.json`
(khóa `symbol`), gọi `accounting_risk.evaluate`, in bảng ra stdout và ghi
`output/accounting_risk.csv`.

Cột thành phần trong CSV xuất CẢ hai: `<tên>` là tỷ lệ gốc (6 chữ số thập phân,
rỗng nếu không tính được) và `<tên>_risk` là điểm rủi ro 0..100 của thành phần
đó, để kiểm toán lại được từng bước tính. Bảng stdout chỉ in phần điểm rủi ro.
Không tra được ngành thì để trống (rơi về archetype DEFAULT), không suy đoán ngành.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from accounting_risk import COMPONENTS, evaluate  # noqa: E402

EXTRACTED_DIR = ROOT / "data_extracted"
SUMMARY_PATH = ROOT / "report/data/market_1522_summary.json"
OUT_PATH = ROOT / "output/accounting_risk.csv"
COMPONENT_KEYS = tuple(COMPONENTS)
RISK_KEYS = tuple(f"{key}_risk" for key in COMPONENT_KEYS)
COLUMNS = (
    "ticker", "period", "audit_status", "sector", "archetype",
    "status", "reason", "score", "grade", "coverage", "missing",
) + tuple(name for key in COMPONENT_KEYS for name in (key, f"{key}_risk"))


def load_sectors():
    """Tra {symbol: sector_code}. Thiếu file thì trả {} — không bịa ngành."""
    if not SUMMARY_PATH.exists():
        return {}
    with open(SUMMARY_PATH, encoding="utf-8") as fh:
        rows = json.load(fh)
    return {r["symbol"]: r.get("sector_code") or "" for r in rows if r.get("symbol")}


def collect_rows(sectors):
    rows = []
    for file_path in sorted(EXTRACTED_DIR.glob("*.json")):
        with open(file_path, encoding="utf-8") as fh:
            payload = json.load(fh)
        ticker = payload.get("ticker") or file_path.stem.split("_")[0]
        sector = sectors.get(ticker, "")
        result = evaluate(payload, sector)
        parts = {p["component"]: p for p in result.get("parts") or []}
        row = {
            "ticker": ticker,
            "period": result.get("period") or payload.get("period") or "",
            "audit_status": result.get("audit_status") or payload.get("audit_status") or "",
            "sector": sector,
            "archetype": result.get("archetype") or "",
            "status": result["status"],
            "reason": result.get("reason") or "",
            "score": _blank_if_none(result.get("score")),
            "grade": result.get("grade") or "",
            "coverage": _blank_if_none(result.get("coverage")),
            "missing": "|".join(result.get("missing") or []),
        }
        for key in COMPONENT_KEYS:
            part = parts.get(key, {})
            row[key] = _blank_if_none(_six_decimals(part.get("value")))
            row[key + "_risk"] = _blank_if_none(part.get("risk"))
        rows.append(row)
    return rows


def _blank_if_none(value):
    return "" if value is None else value


def _six_decimals(value):
    return None if value is None else f"{value:.6f}"


def _print_table(header, body):
    widths = [max(len(str(line[i])) for line in [header, *body]) for i in range(len(header))]
    for line in [header, *body]:
        cells = [str(cell).ljust(widths[i]) for i, cell in enumerate(line)]
        print("  ".join(cells).rstrip())


def print_report(rows):
    body = [
        [
            r["ticker"], r["period"], r["audit_status"], r["sector"] or "-",
            r["archetype"] or "-", r["status"],
            "" if r["score"] == "" else f"{r['score']:.1f}",
            r["grade"] or "-",
            "" if r["coverage"] == "" else f"{r['coverage']:.2f}",
            r["reason"] or "-",
        ]
        for r in rows
    ]
    _print_table(
        ["TICKER", "KỲ", "KIỂM TOÁN", "NGÀNH", "ARCHETYPE", "TRẠNG THÁI", "ĐIỂM", "HẠNG", "COVER", "LÝ DO"],
        body,
    )
    print()
    print("Điểm rủi ro từng thành phần (0 = tốt, 100 = rủi ro cao):")
    components = [
        [r["ticker"]] + ["" if r[k] == "" else f"{r[k]:.1f}" for k in RISK_KEYS]
        for r in rows
    ]
    _print_table(["TICKER"] + list(RISK_KEYS), components)


def main():
    rows = collect_rows(load_sectors())
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(COLUMNS))
        writer.writeheader()
        writer.writerows(rows)
    print_report(rows)
    print()
    print(f"[OK] {OUT_PATH}: {len(rows)} dòng")


if __name__ == "__main__":
    main()
