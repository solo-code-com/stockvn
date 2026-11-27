#!/usr/bin/env python3
"""
StockVN Institutional Analytics v3.1 - Deterministic Multimodal PDF Scan Pipeline (TASK-03).
Kiến trúc 4 tầng tuân thủ Rule R-01 (Zero-Hallucination):
  1. Triage & Page Router: Kiểm tra mật độ text qua pypdf -> phân loại PDF text vs PDF scan ảnh.
  2. Structured Schema & Unit Multiplier normalization.
  3. Accounting Checksum Gate: Kiểm tra B01 (Mã 270 == Mã 440) và liên thông B03 <-> B01.
  4. Exception Queue: Đẩy các bản ghi lệch Checksum ra hàng đợi duyệt tay.
"""

from pathlib import Path
from typing import Any, Dict, List


def triage_pdf_document(pdf_path: Path, sample_pages: int = 10) -> Dict[str, Any]:
    """Tầng 1: Phân loại PDF có lớp text hay PDF scan ảnh."""
    import pypdf

    if not pdf_path.exists():
        raise FileNotFoundError(f"Không tìm thấy PDF: {pdf_path}")

    reader = pypdf.PdfReader(str(pdf_path))
    total_pages = len(reader.pages)
    text_pages: List[int] = []
    for i in range(min(sample_pages, total_pages)):
        txt = reader.pages[i].extract_text() or ""
        if len(txt.strip()) > 80:
            text_pages.append(i + 1)

    is_scanned = len(text_pages) == 0
    return {
        "file": pdf_path.name,
        "total_pages": total_pages,
        "is_scanned_image_pdf": is_scanned,
        "extraction_route": "VISION_LLM_300DPI_TARGETED" if is_scanned else "DIRECT_TEXT_PARSER",
    }


def verify_accounting_checksum_gate(extracted: Dict[str, Any], tolerance_pct: float = 0.001) -> Dict[str, Any]:
    """
    Tầng 3: Cổng kiểm toán toán học tự động (Accounting Checksum Gate):
      - Check 1: B01 Cân đối nội bảng (Mã 270 == Mã 440).
      - Check 2: Liên thông B03 Mã 70 (Tiền cuối kỳ) == B01 Mã 110 (Tiền & TĐT).
    """
    b01_270 = float(extracted.get("b01_270_total_assets") or 0.0)
    b01_440 = float(extracted.get("b01_440_total_liab_equity") or 0.0)
    b01_110 = extracted.get("b01_110_cash")
    b03_70 = extracted.get("b03_70_ending_cash")

    errors: List[str] = []
    if b01_270 <= 0 or abs(b01_270 - b01_440) > max(1.0, abs(b01_270) * tolerance_pct):
        errors.append(f"B01_IMBALANCE: 270={b01_270} vs 440={b01_440}")

    if b01_110 is not None and b03_70 is not None:
        if abs(float(b01_110) - float(b03_70)) > max(1.0, abs(float(b01_110)) * tolerance_pct):
            errors.append(f"CROSS_STATEMENT_CASH_MISMATCH: B01_110={b01_110} vs B03_70={b03_70}")

    return {
        "checksum_passed": len(errors) == 0,
        "route_next": "WRITE_DATA_EXTRACTED" if len(errors) == 0 else "SELF_HEALING_400DPI_OR_HUMAN_QUEUE",
        "errors": errors,
    }
