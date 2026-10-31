"""Điểm rủi ro kế toán & cấu trúc — bản sơ bộ cho thị trường Việt Nam.

GIỚI HẠN PHẢI CÔNG BỐ (không được che):
- Chỉ tính cho mã có `data_extracted/*.json`; hiện là 9 mã.
- Chỉ có MỘT kỳ: không tính được DSRI/GMI/AQI/SGI của Beneish (cần kỳ trước).
- `audit_status` chỉ phân biệt kiem_toan / soat_xet; KHÔNG có loại ý kiến kiểm toán.
- Đây KHÔNG phải mô hình phát hiện gian lận. Đây là bảng điểm rủi ro minh bạch:
  mỗi thành phần có tên riêng để người đọc thấy nguyên nhân, không suy ra kết luận.
- Ngân hàng bị loại: Sloan không có ý nghĩa với bảng cân đối ngân hàng.
"""

# Tổ chức tài chính: OCF chạy theo huy động/giải ngân/dự phòng, không phải vòng quay
# kinh doanh. Sloan, dồn tích, tồn kho đều không có ý nghĩa -> loại khỏi scorecard.
EXCLUDED_SECTORS = ("BANK", "INSURANCE")
BANK_SECTORS = EXCLUDED_SECTORS  # giữ tên cũ cho tương thích

# Cùng một khái niệm "tổng tài sản" tồn tại dưới 3 khóa trong data_extracted/:
# 270_280 (TT43/2026), 280, và 270 (TT200). Thứ tự ưu tiên dưới đây là hợp đồng.
TOTAL_ASSETS_KEYS = ("270_280", "280", "270")

# Mã chỉ tiêu cần có cho từng thành phần. Thiếu mã nào thì thành phần đó bị bỏ
# và tên mã phải xuất hiện trong `missing` để người đọc biết cần bóc tách lại gì.
FEATURE_CODES = {
    "accrual": ("60", "20_ocf", "270_280/270"),
    "cash_conversion": ("60", "20_ocf"),
    "other_receivables": ("136",),
    "capitalized_wip": ("240",),
    "inventory": ("140",),
    "leverage": ("320", "338", "400"),
}

# Ba từ vựng mã ngành cùng tồn tại trong repo:
#   config/sectors.yaml          -> STEEL, BANK, REAL_ESTATE, INDUSTRIAL_PARK, PHARMA, BUILDING_MATERIALS
#   report/data/..._summary.json -> các mã trên + TECHNOLOGY, RETAIL, FOOD_BEVERAGE...
#   output/models/*.json         -> bí danh tiếng Việt: BDS, KCN, THEP, VLXD, DUOC
# Mọi mã dưới đây phải quy về cùng một bộ dải ngưỡng.
ARCHETYPE_BY_SECTOR = {
    # nhóm thâm dụng vốn/dự án: dải WIP và tồn kho rộng hơn
    "STEEL": "HEAVY_ASSET",
    "REAL_ESTATE": "HEAVY_ASSET",
    "INDUSTRIAL_PARK": "HEAVY_ASSET",
    "BUILDING_MATERIALS": "HEAVY_ASSET",
    "CONSTRUCTION": "HEAVY_ASSET",
    "OIL_GAS": "HEAVY_ASSET",
    "WATER_ENV": "HEAVY_ASSET",
    "POWER_ENERGY": "HEAVY_ASSET",
    "LOGISTICS": "HEAVY_ASSET",
    # bí danh tiếng Việt dùng trong output/models/*.json
    "THEP": "HEAVY_ASSET",
    "BDS": "HEAVY_ASSET",
    "KCN": "HEAVY_ASSET",
    "VLXD": "HEAVY_ASSET",
    # nhóm còn lại: dải chuẩn
    "PHARMA": "DEFAULT",
    "DUOC": "DEFAULT",
    "FOOD_BEVERAGE": "DEFAULT",
    "RETAIL": "DEFAULT",
    "TECHNOLOGY": "DEFAULT",
    "CHEMICALS": "DEFAULT",
    "TEXTILES": "DEFAULT",
    "FURNITURE": "DEFAULT",
    "AGRICULTURE": "DEFAULT",
    "OTHER": "DEFAULT",
}

# Mỗi thành phần: trọng số + các mốc (giá trị, điểm) + nhãn.
# Điểm 0 = tốt, 100 = rủi ro cao. Nội suy tuyến tính, ngoài biên lấy mốc cuối.
COMPONENTS = {
    "accrual": {
        "weight": 30,
        "label": "Dồn tích Sloan (NI-OCF)/TS",
        "bands": {"DEFAULT": [(-0.10, 0.0), (0.00, 20.0), (0.10, 60.0), (0.20, 100.0)]},
    },
    "cash_conversion": {
        "weight": 20,
        "label": "Chuyển hóa tiền mặt OCF/NI",
        "bands": {"DEFAULT": [(0.0, 100.0), (0.50, 60.0), (0.80, 20.0), (1.00, 0.0), (1.50, 0.0)]},
    },
    "other_receivables": {
        "weight": 10,
        "label": "Phải thu khác (Mã 136)/TS",
        "bands": {"DEFAULT": [(0.01, 0.0), (0.05, 50.0), (0.10, 100.0)]},
    },
    "capitalized_wip": {
        "weight": 15,
        "label": "TS dở dang dài hạn (Mã 240)/TS",
        "bands": {
            "DEFAULT": [(0.05, 0.0), (0.15, 50.0), (0.30, 100.0)],
            "HEAVY_ASSET": [(0.15, 0.0), (0.35, 50.0), (0.60, 100.0)],
        },
    },
    "inventory": {
        "weight": 10,
        "label": "Hàng tồn kho (Mã 140)/TS",
        "bands": {
            "DEFAULT": [(0.15, 0.0), (0.30, 50.0), (0.50, 100.0)],
            "HEAVY_ASSET": [(0.25, 0.0), (0.45, 50.0), (0.65, 100.0)],
        },
    },
    "leverage": {
        "weight": 15,
        "label": "Nợ vay (320+338)/VCSH",
        "bands": {"DEFAULT": [(0.50, 0.0), (1.00, 40.0), (2.00, 100.0)]},
    },
}

GRADE_BANDS = ((60.0, "CAO"), (40.0, "GIA_TANG"), (20.0, "TRUNG_BINH"), (0.0, "THAP"))


def band_score(value, points):
    """Nội suy tuyến tính giữa các mốc; ngoài biên lấy đúng mốc đầu/cuối."""
    if value is None:
        return None
    pts = sorted(points)
    if value <= pts[0][0]:
        return float(pts[0][1])
    if value >= pts[-1][0]:
        return float(pts[-1][1])
    for (x0, y0), (x1, y1) in zip(pts, pts[1:], strict=False):
        if x0 <= value <= x1:
            if x1 == x0:
                return float(y1)
            ratio = (value - x0) / (x1 - x0)
            return float(y0) + ratio * (y1 - y0)
    return float(pts[-1][1])


def _num(metrics, code):
    item = metrics.get(code)
    if not isinstance(item, dict):
        return None
    value = item.get("value")
    return float(value) if isinstance(value, (int, float)) else None


def _total_assets(metrics):
    for key in TOTAL_ASSETS_KEYS:
        value = _num(metrics, key)
        if value is not None:
            return value
    return None


def build_features(metrics):
    """Trả dict 6 tỷ lệ. Giá trị nào thiếu thì là None, không suy diễn."""
    ta = _total_assets(metrics)
    ni = _num(metrics, "60")
    ocf = _num(metrics, "20_ocf")
    equity = _num(metrics, "400")
    other_recv = _num(metrics, "136")
    wip = _num(metrics, "240")
    inventory = _num(metrics, "140")
    st_debt = _num(metrics, "320")
    lt_debt = _num(metrics, "338")
    if not ta or ta <= 0:
        return {}
    debt = None
    if st_debt is not None or lt_debt is not None:
        debt = (st_debt or 0.0) + (lt_debt or 0.0)
    return {
        "accrual": ((ni - ocf) / ta) if (ni is not None and ocf is not None) else None,
        "cash_conversion": (ocf / ni) if (ni is not None and ocf is not None and ni != 0) else None,
        "other_receivables": (other_recv / ta) if other_recv is not None else None,
        "capitalized_wip": (wip / ta) if wip is not None else None,
        "inventory": (inventory / ta) if inventory is not None else None,
        "leverage": (debt / equity) if (debt is not None and equity and equity > 0) else None,
    }


def score(features, archetype="DEFAULT"):
    """Trả (score, coverage, parts). score=None nếu không có thành phần nào."""
    accumulated = 0.0
    used_weight = 0.0
    total_weight = sum(spec["weight"] for spec in COMPONENTS.values())
    parts = []
    for key, spec in COMPONENTS.items():
        bands = spec["bands"].get(archetype) or spec["bands"]["DEFAULT"]
        point = band_score(features.get(key), bands)
        if point is None:
            parts.append({"component": key, "label": spec["label"], "value": None, "risk": None})
            continue
        used_weight += spec["weight"]
        accumulated += point * spec["weight"]
        parts.append({
            "component": key,
            "label": spec["label"],
            "value": features.get(key),
            "risk": round(point, 1),
        })
    if used_weight == 0:
        return None, 0.0, parts
    return round(accumulated / used_weight, 1), round(used_weight / total_weight, 2), parts


def grade(total):
    for threshold, name in GRADE_BANDS:
        if total >= threshold:
            return name
    return "THAP"


def evaluate(payload, sector):
    """payload = nội dung JSON trong data_extracted/. Trả dict kết quả hoặc lý do loại."""
    if sector in EXCLUDED_SECTORS:
        return {
            "status": "EXCLUDED",
            "reason": "TỔ CHỨC TÀI CHÍNH (ngân hàng/bảo hiểm): Sloan không áp dụng cho bảng cân đối loại này",
        }
    metrics = payload.get("metrics") or {}
    ni = _num(metrics, "60")
    if ni is None or ni <= 0:
        return {"status": "EXCLUDED", "reason": "LỢI NHUẬN <= 0: mọi tỷ lệ trên NI đều vô nghĩa"}
    features = build_features(metrics)
    if not features:
        return {"status": "EXCLUDED", "reason": "THIẾU TỔNG TÀI SẢN"}
    archetype = ARCHETYPE_BY_SECTOR.get(sector, "DEFAULT")
    total, coverage, parts = score(features, archetype)
    if total is None:
        return {"status": "EXCLUDED", "reason": "KHÔNG CÓ THÀNH PHẦN NÀO TÍNH ĐƯỢC"}
    missing = sorted(
        {
            code
            for part in parts
            if part["risk"] is None
            for code in FEATURE_CODES.get(part["component"], ())
        }
    )
    return {
        "status": "OK",
        "score": total,
        "grade": grade(total),
        "coverage": coverage,
        "missing": missing,
        "archetype": archetype,
        "parts": parts,
        "audit_status": payload.get("audit_status"),
        "period": payload.get("period"),
    }
