#!/usr/bin/env python3
"""
StockVN Institutional Analytics v3.1 - Canonical FS Line Code Mapper (TT 200/2014/TT-BTC & TT 202/2014/TT-BTC).
Chuẩn hóa ánh xạ giữa Số hiệu Tài khoản kế toán (TK) và Mã chỉ tiêu trên Bảng cân đối kế toán (B01-DN / B01-DN/HN),
loại bỏ hoàn toàn nhầm lẫn giữa TK và Mã B01 (ví dụ: Mã 252 vs Mã 240/242, TK 337 vs Mã 134/317, TK 3387 vs Mã 336/318).
"""

from typing import Dict, Any, Optional

# Bảng ánh xạ chuẩn B01-DN / B01-DN/HN theo TT 200 & TT 202
CANONICAL_B01_LINE_CODES: Dict[str, Dict[str, Any]] = {
    # Tài sản ngắn hạn
    "cash_and_equivalents": {"b01_code": "110", "tk_ref": ["111", "112", "113"], "name_vi": "Tiền và các khoản tương đương tiền"},
    "short_term_investments": {"b01_code": "120", "tk_ref": ["121", "128"], "name_vi": "Đầu tư tài chính ngắn hạn"},
    "htm_short_term": {"b01_code": "123", "tk_ref": ["1281", "1288"], "name_vi": "Đầu tư nắm giữ đến ngày đáo hạn (NH)"},
    "short_term_receivables": {"b01_code": "130", "tk_ref": ["131", "136", "138"], "name_vi": "Các khoản phải thu ngắn hạn"},
    "trade_receivables_st": {"b01_code": "131", "tk_ref": ["131"], "name_vi": "Phải thu ngắn hạn của khách hàng"},
    "prepayments_to_suppliers_st": {"b01_code": "132", "tk_ref": ["331_du_no"], "name_vi": "Trả trước cho người bán ngắn hạn"},
    "construction_progress_receivable": {"b01_code": "134", "tk_ref": ["337_du_no"], "name_vi": "Phải thu theo tiến độ kế hoạch hợp đồng xây dựng"},
    "other_receivables_st": {"b01_code": "136", "tk_ref": ["1385", "1388", "244"], "name_vi": "Phải thu ngắn hạn khác"},
    "bad_debt_provision_st": {"b01_code": "137", "tk_ref": ["2293"], "name_vi": "Dự phòng phải thu ngắn hạn khó đòi"},
    "inventories": {"b01_code": "140", "tk_ref": ["151", "152", "153", "154", "155", "156", "157", "158"], "name_vi": "Hàng tồn kho"},
    # Tài sản dài hạn
    "long_term_receivables": {"b01_code": "210", "tk_ref": ["131", "136", "138"], "name_vi": "Các khoản phải thu dài hạn"},
    "prepayments_to_suppliers_lt": {"b01_code": "212", "tk_ref": ["331_du_no"], "name_vi": "Trả trước cho người bán dài hạn"},
    "other_receivables_lt": {"b01_code": "216", "tk_ref": ["1388", "244"], "name_vi": "Phải thu dài hạn khác"},
    "investment_property": {"b01_code": "230", "tk_ref": ["217", "2147"], "name_vi": "Bất động sản đầu tư"},
    "long_term_work_in_progress": {"b01_code": "240", "tk_ref": ["154", "241"], "name_vi": "Tài sản dở dang dài hạn"},
    "long_term_prod_wip": {"b01_code": "241", "tk_ref": ["154"], "name_vi": "Chi phí sản xuất, kinh doanh dở dang dài hạn"},
    "construction_in_progress": {"b01_code": "242", "tk_ref": ["241"], "name_vi": "Chi phí xây dựng cơ bản dở dang"},
    "jv_associates_investments": {"b01_code": "252", "tk_ref": ["222"], "name_vi": "Đầu tư vào công ty liên doanh, liên kết"},
    "goodwill": {"b01_code": "269", "tk_ref": ["242_goodwill"], "name_vi": "Lợi thế thương mại"},
    "total_assets": {"b01_code": "270", "tk_ref": [], "name_vi": "Tổng cộng tài sản"},
    # Nợ phải trả & Vốn chủ sở hữu
    "customer_advances_st": {"b01_code": "312", "tk_ref": ["131_du_co"], "name_vi": "Người mua trả tiền trước ngắn hạn"},
    "construction_progress_payable": {"b01_code": "317", "tk_ref": ["337_du_co"], "name_vi": "Phải trả theo tiến độ kế hoạch hợp đồng xây dựng"},
    "unearned_revenue_st": {"b01_code": "318", "tk_ref": ["3387"], "name_vi": "Doanh thu chưa thực hiện ngắn hạn"},
    "short_term_debt": {"b01_code": "320", "tk_ref": ["341"], "name_vi": "Vay và nợ thuê tài chính ngắn hạn"},
    "customer_advances_lt": {"b01_code": "332", "tk_ref": ["131_du_co"], "name_vi": "Người mua trả tiền trước dài hạn"},
    "unearned_revenue_lt": {"b01_code": "336", "tk_ref": ["3387"], "name_vi": "Doanh thu chưa thực hiện dài hạn"},
    "other_payables_lt": {"b01_code": "337", "tk_ref": ["3388", "344"], "name_vi": "Phải trả dài hạn khác"},
    "long_term_debt": {"b01_code": "338", "tk_ref": ["341", "343"], "name_vi": "Vay và nợ thuê tài chính dài hạn"},
    "total_equity": {"b01_code": "400", "tk_ref": ["411", "412", "414", "418", "421", "429"], "name_vi": "Vốn chủ sở hữu"},
    "non_controlling_interest": {"b01_code": "429", "tk_ref": ["429"], "name_vi": "Lợi ích cổ đông không kiểm soát (NCI)"},
    "total_liabilities_and_equity": {"b01_code": "440", "tk_ref": [], "name_vi": "Tổng cộng nguồn vốn"},
}

# Ánh xạ sửa lỗi các mã hay bị nhầm lẫn giữa TK và Mã B01
LEGACY_CODE_CORRECTIONS: Dict[str, str] = {
    "252_cip": "240",
    "tk_337_receivable": "134",
    "tk_337_payable": "317",
    "3387_lt": "336",
    "3387_st": "318",
}


def resolve_b01_code(field_or_legacy_code: str) -> Optional[str]:
    """Trả về mã chỉ tiêu B01 chuẩn hóa từ tên trường nghiệp vụ hoặc mã cũ bị nhầm."""
    if field_or_legacy_code in LEGACY_CODE_CORRECTIONS:
        return LEGACY_CODE_CORRECTIONS[field_or_legacy_code]
    entry = CANONICAL_B01_LINE_CODES.get(field_or_legacy_code)
    return entry["b01_code"] if entry else None
