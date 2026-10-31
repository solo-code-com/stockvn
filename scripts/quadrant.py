"""Ma trận 4 góc ROE vs P/B — định nghĩa duy nhất dùng chung cho portal.

Ngưỡng là TRUNG VỊ NỘI NGÀNH, không phải ngưỡng tuyệt đối: ngưỡng tuyệt đối để
lại vùng trống (ROE 12% & P/B 1.4x không thuộc góc nào) và không so sánh được
giữa các ngành có cấu trúc vốn khác nhau.
"""

import statistics

MIN_SECTOR_SAMPLE = 4
FALLBACK_KEY = "__ALL__"
QUADRANTS = ("STAR", "GROWTH", "TURNAROUND", "TRAP")


def implied_roe_pct(pe, pb):
    """ROE hàm ý = (P/B)/(P/E) x 100. Chỉ hợp lệ khi cùng giá, cùng số CP, cùng kỳ."""
    if not pe or not pb or pe <= 0 or pb <= 0:
        return None
    return (pb / pe) * 100.0


def _medians(pairs):
    roes = [roe for roe, _ in pairs]
    if not roes:
        return None
    return {
        "roe": statistics.median(roes),
        "pb": statistics.median([pb for _, pb in pairs]),
        "n": len(roes),
    }


def compute_median_map(rows, sector_key="sector_code"):
    """Trả {sector: {"roe","pb","n"}, "__ALL__": {...}} từ các dòng có pe>0 và pb>0."""
    buckets = {}
    all_pairs = []
    for row in rows:
        roe = implied_roe_pct(row.get("pe"), row.get("pb"))
        if roe is None:
            continue
        pair = (roe, float(row["pb"]))
        all_pairs.append(pair)
        buckets.setdefault(row.get(sector_key) or FALLBACK_KEY, []).append(pair)

    result = {}
    for key, pairs in buckets.items():
        med = _medians(pairs)
        if med and med["n"] >= MIN_SECTOR_SAMPLE:
            result[key] = med
    overall = _medians(all_pairs)
    if overall:
        result[FALLBACK_KEY] = overall
    return result


def classify_quadrant(roe, pb, med):
    """Trả STAR/GROWTH/TURNAROUND/TRAP, hoặc None nếu thiếu dữ liệu.

    Kín và rời nhau: mọi cặp (roe, pb) hợp lệ nhận đúng một nhãn.
    """
    if roe is None or pb is None or not med:
        return None
    high_roe = roe >= med["roe"]
    high_pb = pb > med["pb"]
    if high_roe:
        return "GROWTH" if high_pb else "STAR"
    return "TRAP" if high_pb else "TURNAROUND"
